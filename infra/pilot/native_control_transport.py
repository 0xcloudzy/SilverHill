"""Bounded native workspace socket test, with synthetic replies and no service actions.

No source/data volumes, TCP listeners, production control daemon or SSH/VPN.
Only token-labelled containers and this run's private socket directories are removed.
"""
import argparse
import hashlib
import json
import os
import platform
import secrets
import selectors
import signal
import socket
import stat
import subprocess
import sys
import threading
import types
from pathlib import Path

DEPLOY=Path('/opt/silverhill-pilots/arm-workspace-20261107')
IMAGE='sha256:f0a15faa275ad9aa4110fe89820f8f17abf8235b80042ee8cd97bc8504ac1953'
HASHES={'workspace_runtime.py':'c3e2202d2a49463c6020b882d1570397d1bc5208e822e113cb3aea02dead8089',
        'workspace_control.py':'5af1128a9d10dfe8a7095070bc30a485d537ffb4426a86b7e068a282c4d6d6bb'}
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
POLICY={'participant_access_enabled':True,'workspace_access_enabled':True,
        'service_control_enabled':False,'workspaces':{'1':{},'2':{}},
        'teams':{'1':{'secretbin':{}},'2':{'secretbin':{}}}}

CLIENT=r'''
import json,os,socket,sys
from pathlib import Path
assert os.getuid()==1000
assert not Path('/var/run/docker.sock').exists()
assert not Path('/data').exists()
root=Path('/run/silverhill-control')
try:foreign_visible=(root/'team002'/'control.sock').exists()
except PermissionError:foreign_visible=False
assert not foreign_visible
payload=json.load(sys.stdin)
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
    client.settimeout(4)
    try:client.connect(str(root/'control.sock'))
    except OSError:
        if payload.get('expect_denied'):print('host-socket-refused');sys.exit(0)
        for path in (root,root/'control.sock'):
            try:
                info=path.stat()
                print('socket diagnostic '+json.dumps({'path':str(path),'mode':oct(info.st_mode&0o777),
                    'uid':info.st_uid,'gid':info.st_gid}),file=sys.stderr)
            except OSError as error:print('socket diagnostic '+str(error),file=sys.stderr)
        raise
    if payload.get('expect_denied'):raise RuntimeError('Application unexpectedly reached host socket')
    client.sendall(bytes.fromhex(payload['hex']));client.shutdown(socket.SHUT_WR)
    data=bytearray()
    while True:
        chunk=client.recv(4096)
        if not chunk:break
        data.extend(chunk)
        if len(data)>65536:raise RuntimeError('Response exceeded limit')
    result=json.loads(data)
    assert set(result)=={'ok','output'} and type(result['ok']) is bool
    print(json.dumps(result))
'''


def trusted(path):
    for part in (path,*path.parents):
        info=part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned non-writable pilot directory')


def helper(name):
    raw=Path(__file__).resolve().with_name(name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASHES[name]:raise ValueError('Frozen helper changed: '+name)
    module=types.ModuleType('silverhill_transport_'+name.removesuffix('.py'))
    module.__file__=str(Path(__file__).resolve().with_name(name))
    exec(compile(raw,module.__file__,'exec'),module.__dict__)
    return module,raw


def ownership(info,name,token):
    if info['Name']!='/'+name or info['Image']!=IMAGE \
            or (info['Config'].get('Labels') or {}).get('silverhill.native-transport')!=token:
        raise ValueError('Fixture ownership differs; preserve container for review')


def create_args(name,token,team,runtime,root):
    if team not in (1,2) or runtime not in ('runsc-workspace','runsc'):
        raise ValueError('Unexpected fixture team/runtime')
    root=Path(root).as_posix()
    return ['create','--name',name,'--label','silverhill.native-transport='+token,
        '--pull','never','--platform','linux/arm64','--runtime',runtime,'--network','none',
        '--read-only','--user','1000:1000','--cap-drop','ALL','--security-opt','no-new-privileges:true',
        '--memory','128m','--cpus','.25','--pids-limit','64','--restart','no','--init',
        '--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=8m,uid=1000,gid=1000,mode=0700',
        '--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1',
        '--mount',f'type=bind,src={root}/team{team:03},dst=/run/silverhill-control,readonly',
        IMAGE,'python','-I','-B','-c','import time;time.sleep(240)']


def validate(info,name,token,team,runtime,root):
    ownership(info,name,token);host=info['HostConfig'];root=Path(root).as_posix()
    if host.get('Runtime')!=runtime or host.get('NetworkMode')!='none' or not host.get('ReadonlyRootfs') \
            or host.get('Privileged') or host.get('CapAdd') or host.get('PortBindings') \
            or host.get('Devices') or host.get('DeviceRequests') or host.get('PidMode') \
            or host.get('IpcMode')=='host' or info['Config'].get('User')!='1000:1000' \
            or host.get('RestartPolicy',{}).get('Name')!='no' \
            or host.get('Memory')!=128*1024**2 or host.get('NanoCpus')!=250000000 \
            or host.get('PidsLimit')!=64 or 'ALL' not in (host.get('CapDrop') or []) \
            or not any(flag in (host.get('SecurityOpt') or []) for flag in ('no-new-privileges','no-new-privileges:true')):
        raise ValueError('Container restrictions differ')
    mounts=info.get('Mounts',[])
    binds=[row for row in mounts if row['Type']=='bind']
    if len(binds)!=1 or binds[0]['Source']!=f'{root}/team{team:03}' \
            or binds[0]['Destination']!='/run/silverhill-control' or binds[0].get('RW') is not False \
            or any(row['Type']!='bind' and not (row['Type']=='tmpfs' and row['Destination']=='/tmp') for row in mounts):
        raise ValueError('Only the assigned read-only endpoint may be mounted')


class Endpoint:
    """Test listener uses production request handling, with a synthetic-only worker."""
    def __init__(self,control,root):
        self.control,self.root=control,root
        self.stop=threading.Event();self.thread=None;self.sockets=[];self.inodes={};self.errors=[]
        self.root_inode=None;self.directories={}

    @staticmethod
    def worker(team,words):
        if words!=['status','secretbin']:return False,'Transport probe permits status only'
        return True,'transport-team'+team

    def start(self):
        self.root.mkdir(mode=0o700)
        self.root_inode=self.root.lstat().st_ino
        for team in (1,2):
            directory=self.root/f'team{team:03}';directory.mkdir(mode=0o700)
            self.directories[directory]=directory.lstat().st_ino
            directory.chmod(0o711)
            if stat.S_IMODE(directory.lstat().st_mode)!=0o711:
                raise ValueError('Team socket directory search permissions differ')
            listener=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sockets.append(listener)
            path=directory/'control.sock';listener.bind(str(path));os.chown(path,1000,1000);path.chmod(0o600)
            self.inodes[path]=path.lstat().st_ino;listener.listen(2);listener.setblocking(False)
        def serve():
            try:
                with selectors.DefaultSelector() as selector:
                    for team,listener in enumerate(self.sockets,1):selector.register(listener,selectors.EVENT_READ,str(team))
                    while not self.stop.is_set():
                        for key,_ in selector.select(.2):
                            connection,_=key.fileobj.accept()
                            self.control.handle(connection,key.data,POLICY,worker=self.worker)
            except Exception as error:self.errors.append(type(error).__name__+': '+str(error))
        self.thread=threading.Thread(target=serve,daemon=True);self.thread.start()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(4)
            if self.thread.is_alive():raise ValueError('Test listener did not terminate')
        for listener in self.sockets:listener.close()
        if self.root_inode is None:return
        if self.root.is_symlink() or self.root.lstat().st_ino!=self.root_inode:
            raise ValueError('Socket root identity changed; preserve for review')
        for directory,inode in self.directories.items():
            if directory.is_symlink() or directory.lstat().st_ino!=inode:
                raise ValueError('Socket directory identity changed; preserve for review')
        for path,inode in self.inodes.items():
            if path.lstat().st_ino!=inode or not stat.S_ISSOCK(path.lstat().st_mode):
                raise ValueError('Endpoint identity changed; preserve for review')
            path.unlink()
        for directory in self.directories:directory.rmdir()
        self.root.rmdir()


class Pilot:
    def __init__(self,token,root):
        self.token,self.root=token,root;self.expected={}
        self.report={'status':'running','checks':[],'failures':[],'cleanup_errors':[],
            'scope':'native host-socket transport and production request parser; synthetic status replies only',
            'service_actions_tested':False,'ssh_vpn_game_tested':False,'storage_modified':False}

    def command(self,words,timeout=30,input=None):
        return subprocess.run(DOCKER+list(map(str,words)),check=True,capture_output=True,text=True,
            timeout=timeout,input=input,env=ENV).stdout

    def info(self,name):return json.loads(self.command(['inspect',name]))[0]

    def create(self,team,runtime):
        name=f'silverhill-native-transport-{self.token}-{team}-{runtime}'
        if name in self.expected:raise ValueError('Fixture name reused')
        self.expected[name]=(team,runtime)
        self.command(create_args(name,self.token,team,runtime,self.root),timeout=40)
        validate(self.info(name),name,self.token,team,runtime,self.root)
        self.command(['start',name]);return name

    def exchange(self,name,payload):
        return self.command(['exec','-i','--user','1000:1000',name,'python','-I','-B','-c',CLIENT],
            timeout=15,input=json.dumps(payload))

    def request(self,name,raw):return json.loads(self.exchange(name,{'hex':raw.hex()}))

    def passed(self,message):self.report['checks'].append(message);print('PASS: '+message,flush=True)

    def run(self):
        for team in (1,2):
            name=self.create(team,'runsc-workspace')
            result=self.request(name,b'status secretbin\n')
            if result!={'ok':True,'output':'transport-team'+str(team)}:raise ValueError('Endpoint team identity differs')
            # Exercise the installed image's actual participant client as well.
            output=self.command(['exec','--user','1000:1000',name,'silverhill','status','secretbin'],timeout=15)
            if output.strip()!='transport-team'+str(team):raise ValueError('Packaged client result differs')
            for invalid in (b'status secretbin 2\n',b'status other\n',b'status secretbin;id\n',
                            b'status secretbin\nstatus secretbin\n',b'x'*129):
                if self.request(name,invalid)['ok'] is not False:raise ValueError('Malformed/unassigned request accepted')
            if self.request(name,b'status secretbin\n')['ok'] is not True:raise ValueError('Listener did not recover')
        self.passed('both native workspaces and packaged clients reach only the mounted endpoint with listener-assigned team identity')
        self.passed('production parser rejects team override, unassigned service, injection-shaped, multiple and oversized requests; listener recovers')
        name=self.create(1,'runsc')
        if self.exchange(name,{'expect_denied':True}).strip()!='host-socket-refused':
            raise ValueError('Application runtime socket refusal missing')
        self.passed('ordinary application runsc cannot connect to the same mounted host socket')
        for name in self.expected:
            info=self.info(name);team,runtime=self.expected[name]
            validate(info,name,self.token,team,runtime,self.root)
            if not info['State']['Running'] or info['State']['OOMKilled'] or info['RestartCount']:
                raise ValueError('Unexpected fixture exit/OOM/restart')
        self.passed('network-none non-root read-only resource/mount restrictions retained without source/data access')

    def cleanup(self,original):
        try:
            for identity in self.command(['ps','-aq','--filter','label=silverhill.native-transport='+self.token]).split():
                try:
                    info=self.info(identity);name=info['Name'].lstrip('/')
                    if name not in self.expected:raise ValueError('Unregistered labelled fixture')
                    ownership(info,name,self.token);self.command(['rm','-f',identity])
                except Exception as error:self.report['cleanup_errors'].append(str(error))
            after=set(self.command(['ps','-aq','--no-trunc']).split())
            self.report['original_inventory_preserved']=after==original
            self.report['zero_running_containers']=not self.command(['ps','-q']).strip()
            if after!=original or not self.report['zero_running_containers']:raise ValueError('Original inventory not restored')
        except Exception as error:self.report['cleanup_errors'].append(type(error).__name__+': '+str(error))


def interrupted(signum,frame):raise InterruptedError('Pilot deadline/session interruption')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64') \
            or socket.gethostname()!=args.expected_host:raise ValueError('Reviewed ARM64 Linux sudo host required')
    runtime,runtime_raw=helper('workspace_runtime.py');control,control_raw=helper('workspace_control.py')
    runtime.verify()
    probe=Pilot('preflight',Path('/run/unused'))
    original=set(probe.command(['ps','-aq','--no-trunc']).split())
    if probe.command(['ps','-q']).strip():raise ValueError('Running containers found; nothing started')
    image=json.loads(probe.command(['image','inspect',IMAGE]))[0]
    if image.get('Id')!=IMAGE or image.get('Architecture')!='arm64' or image.get('Os')!='linux' \
            or image['Config'].get('User')!='1000:1000' or image['Config'].get('Volumes'):
        raise ValueError('Native workspace image differs')
    trusted(DEPLOY);parent=DEPLOY/'reports';trusted(parent);trusted(Path('/run'))
    print('Preflight passed: separate runtime registered, native image verified, no running containers.',flush=True)
    if not args.apply:print('Read-only check. --apply starts disposable transport fixtures.');return 0
    token=secrets.token_hex(8);work=parent/('native-transport-'+token);work.mkdir(mode=0o700)
    for name,raw in [('workspace_runtime.py',runtime_raw),('workspace_control.py',control_raw),
                     ('runner.py',Path(__file__).resolve().read_bytes())]:(work/name).write_bytes(raw)
    pilot=Pilot(token,Path('/run')/('silverhill-transport-'+token));endpoint=Endpoint(control,pilot.root)
    report=work/'report.json';print('Private report: '+str(report),flush=True)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,interrupted)
    signal.alarm(180)
    try:
        endpoint.start();pilot.run()
        if endpoint.errors:raise ValueError('Test listener error: '+str(endpoint.errors))
        pilot.report['status']='passed-transport-only'
    except BaseException as error:
        pilot.report['status']='failed';pilot.report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):pilot.report['operation_stderr']=(error.stderr or '')[-1600:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        try:endpoint.close()
        except Exception as error:pilot.report['cleanup_errors'].append(type(error).__name__+': '+str(error))
        if pilot.report['cleanup_errors']:pilot.report['status']='failed-cleanup'
        report.write_text(json.dumps(pilot.report,indent=2)+'\n')
    print(json.dumps(pilot.report,indent=2),flush=True);print('Report: '+str(report))
    return 0 if pilot.report['status']=='passed-transport-only' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
