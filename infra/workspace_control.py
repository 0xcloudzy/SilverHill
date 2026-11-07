#!/usr/bin/python3 -I
"""Root-run, bounded service-control RPC through one private Unix socket per team.

No TCP listener, Docker API forwarding, credentials or participant-chosen team.
The trusted listener binding supplies identity; workers recheck the existing broker.
"""
import argparse
import importlib.util
import json
import os
import re
import selectors
import signal
import socket
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path('/run/silverhill-control')
POLICY = Path('/opt/silverhill/access-policy.json')
ACTIONS = {'start','stop','restart','reset-source','status','logs'}
MAX_REQUEST = 128
MAX_OUTPUT = 8192
MAX_CONNECTIONS = 4


def parse(payload, policy, team):
    if not isinstance(payload, bytes) or len(payload)>MAX_REQUEST or payload.count(b'\n')!=1 \
            or not payload.endswith(b'\n'):
        raise ValueError('Expected one bounded service-control request')
    words=payload.decode('ascii').rstrip('\n').split(' ')
    if len(words)!=2 or words[0] not in ACTIONS or not re.fullmatch(r'[a-z][a-z0-9-]{0,29}',words[1]) \
            or team not in policy.get('workspaces', {}) or words[1] not in policy.get('teams', {}).get(team, {}):
        raise ValueError('Operation or service is not assigned to this team')
    if policy.get('participant_access_enabled') is not True or policy.get('workspace_access_enabled') is not True:
        raise ValueError('Workspace control is disabled')
    if words[0] in {'start','stop'} and policy.get('service_control_enabled') is not True:
        raise ValueError('Service start/stop is disabled')
    return words


def response(ok, output):
    # Bound encoded JSON even when application logs contain arbitrary Unicode.
    return (json.dumps({'ok':bool(ok),'output':str(output)[:MAX_OUTPUT]},ensure_ascii=True)+'\n').encode('ascii')


def bounded_worker(team, words):
    process=subprocess.Popen(['/usr/bin/python3','-I','-B',str(Path(__file__).resolve()),'--worker',team,*words],
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        start_new_session=True,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'})
    output=bytearray(); failure=None; deadline=time.monotonic()+95
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout,selectors.EVENT_READ)
            while selector.get_map():
                remaining=deadline-time.monotonic()
                if remaining<=0: raise TimeoutError('Service operation deadline reached')
                for key,_ in selector.select(min(1,remaining)):
                    data=os.read(key.fileobj.fileno(),min(4096,MAX_OUTPUT+1-len(output)))
                    if not data: selector.unregister(key.fileobj); break
                    output.extend(data)
                    if len(output)>MAX_OUTPUT: raise ValueError('Output limit reached; operation stopped')
        process.wait(timeout=max(.1,deadline-time.monotonic()))
    except (TimeoutError,ValueError,subprocess.TimeoutExpired) as error:
        failure=str(error)
    finally:
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGTERM)
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL); process.wait(timeout=5)
        process.stdout.close()
    if failure:
        return False,failure
    message=output.decode('utf-8',errors='replace')
    if process.returncode!=0 and (process.returncode<0 or not message.strip()):
        detail=message if message.strip() else ''
        message=f'Service worker exited with status {process.returncode}; organizer review required'
        if detail:message+='\n'+detail
    return process.returncode==0,message


def handle(connection, team, policy, worker=bounded_worker):
    try:
        connection.settimeout(2); payload=bytearray()
        while True:
            chunk=connection.recv(MAX_REQUEST+1-len(payload))
            if not chunk: break
            payload.extend(chunk)
            if len(payload)>MAX_REQUEST: raise ValueError('Request exceeds limit')
        words=parse(bytes(payload),policy,team)
        ok,output=worker(team,words)
        connection.sendall(response(ok,output))
    except (OSError,ValueError,UnicodeError) as error:
        try: connection.sendall(response(False,str(error)))
        except OSError: pass
    except Exception:
        try: connection.sendall(response(False,'Internal control error; organizer review required'))
        except OSError: pass
    finally: connection.close()


def load_broker():
    # -I deliberately ignores cwd/PYTHONPATH. Load only the root-controlled sibling.
    helper=Path(__file__).resolve().with_name('team_access.py')
    for path in (helper,*helper.parents):
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Control code must be root-owned and not participant-writable')
    spec=importlib.util.spec_from_file_location('silverhill_control_broker',helper)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.trusted(Path(__file__).resolve())
    module.trusted(POLICY)
    return module,json.loads(POLICY.read_text(encoding='utf-8'))


def serve(policy, broker, stop=None):
    if stop is None:stop=lambda:False
    workspace=broker.load_workspace_module()
    if ROOT.exists() or ROOT.is_symlink():
        raise ValueError('Preserve existing control state; review before restarting')
    broker.trusted(ROOT.parent,directory=True)
    ROOT.mkdir(mode=0o700)
    listeners=[]; inodes={}; active=set(); mutex=threading.Lock()
    slots=threading.BoundedSemaphore(MAX_CONNECTIONS); per_team={}; last={}
    try:
        with selectors.DefaultSelector() as selector:
            for team in policy.get('workspaces', {}):
                workspace.selection(policy,team)
                directory=ROOT/f'team{int(team):03}'; directory.mkdir(mode=0o700)
                # mkdir's mode is filtered by the process umask. Establish the
                # intended search-only access explicitly, without writable dirs.
                directory.chmod(0o711)
                listener=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); listeners.append(listener)
                path=directory/'control.sock'; listener.bind(str(path)); path.chmod(0o600); os.chown(path,1000,1000)
                inodes[path]=path.lstat().st_ino; listener.listen(2); listener.setblocking(False)
                selector.register(listener,selectors.EVENT_READ,team); per_team[team]=threading.BoundedSemaphore(1)
            if not listeners: raise ValueError('No common workspace assignments')
            def dispatch(connection,team):
                try: handle(connection,team,policy)
                finally:
                    per_team[team].release(); slots.release()
                    with mutex: active.discard(threading.current_thread())
            while not stop():
                for key,_ in selector.select(1):
                    if stop():break
                    connection,_=key.fileobj.accept(); team=key.data
                    if time.monotonic()-last.get(team,0)<1 or not slots.acquire(blocking=False):
                        connection.close(); continue
                    if not per_team[team].acquire(blocking=False):
                        slots.release(); connection.close(); continue
                    last[team]=time.monotonic()
                    thread=threading.Thread(target=dispatch,args=(connection,team),daemon=False)
                    with mutex: active.add(thread)
                    thread.start()
    finally:
        for listener in listeners: listener.close()
        with mutex: pending=list(active)
        deadline=time.monotonic()+115
        for thread in pending: thread.join(max(0,deadline-time.monotonic()))
        for path,inode in inodes.items():
            if path.exists() and path.lstat().st_ino==inode:
                path.unlink(); path.parent.rmdir()
        ROOT.rmdir()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker',nargs=3,metavar=('TEAM','ACTION','SERVICE'))
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0: raise ValueError('Reviewed Linux root session required')
    broker,policy=load_broker()
    if args.worker:
        signal.signal(signal.SIGTERM,broker.interrupted)
        signal.signal(signal.SIGINT,broker.interrupted)
        team,action,service=args.worker
        words=parse((action+' '+service+'\n').encode('ascii'),policy,team)
        broker.execute(policy,broker.target(policy,team,service),team,service,words[0])
    else:
        # selectors consumes InterruptedError. A signal must set explicit state
        # instead of throwing that exception through selector.select().
        stop_requested=False
        def request_stop(signum,frame):
            nonlocal stop_requested
            # Signal handlers must not acquire locks (including Event.set()).
            stop_requested=True
        signal.signal(signal.SIGTERM,request_stop)
        signal.signal(signal.SIGINT,request_stop)
        serve(policy,broker,lambda:stop_requested)


if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,OSError,InterruptedError,subprocess.SubprocessError) as error:
        print('Workspace control refused: '+str(error),file=sys.stderr); raise SystemExit(1)
