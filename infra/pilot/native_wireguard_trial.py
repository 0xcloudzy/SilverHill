"""Two real encrypted peers in temporary namespaces; no public UDP or Docker actions."""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import secrets
import select
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path('/opt/silverhill-pilots/arm-network-20261108')
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
SNAPSHOT_SHA='df571ce191edc26bb5526c904f0e31fe9de151c517edf8e6e1aab590c8e874a6'
FILES={'native_wireguard_trial.py','participant_gateway.py','network_guard.py','run_network_pilot.py','native_network_preflight.py'}
SERVER='''import json,os,resource,signal,socketserver,sys,threading,time
resource.setrlimit(resource.RLIMIT_AS,(96*1024**2,96*1024**2))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
os.setgroups([]);os.setgid(1000);os.setuid(1000);signal.alarm(240)
class Handler(socketserver.BaseRequestHandler):
 def handle(self):
  self.request.settimeout(2)
  if self.request.recv(1)!=b'x':return
  self.request.sendall(json.dumps({'source':self.client_address[0]}).encode())
class Server(socketserver.ThreadingTCPServer):
 allow_reuse_address=True
 daemon_threads=True
for address,port in json.loads(sys.argv[1]):
 service=Server((address,port),Handler)
 threading.Thread(target=service.serve_forever,daemon=True).start()
print('ready',flush=True)
while True:time.sleep(1)
'''
PROBE='''import json,os,socket,sys
os.setgroups([]);os.setgid(1000);os.setuid(1000)
s=socket.socket();s.settimeout(1)
if sys.argv[3]:s.bind((sys.argv[3],0))
try:
 s.connect((sys.argv[1],int(sys.argv[2])));s.sendall(b'x');raw=s.recv(512)
except (TimeoutError,ConnectionError,OSError) as error:
 print(json.dumps({'reachable':False,'socket_error':type(error).__name__,'errno':error.errno}))
else:
 data=json.loads(raw);assert set(data)=={'source'};print(json.dumps({'reachable':True,**data}))
finally:s.close()
'''


def call(args,check=True,**kw):
    return subprocess.run(list(map(str,args)),check=check,capture_output=True,text=True,env=ENV,timeout=15,**kw)


def ns(name,*args,**kw):return call(['/usr/sbin/ip','netns','exec',name,*args],**kw)


def inventory():return sorted(call(DOCKER+['ps','-a','--no-trunc','--format','{{.ID}} {{.State}}']).stdout.splitlines())


def images():return sorted(call(DOCKER+['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())


def digest(raw):return hashlib.sha256(raw).hexdigest()


def write(path,value):
    temp=path.with_name(path.name+'.new')
    fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as out:json.dump(value,out,indent=2);out.write('\n')
    os.replace(temp,path)


def trusted(path):
    for part in (path,*path.parents):
        item=part.lstat()
        if stat.S_ISLNK(item.st_mode) or item.st_uid!=0 or item.st_mode&0o022:raise ValueError('Untrusted trial path')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def helpers(stage):
    if digest((stage/'run_network_pilot.py').read_bytes())!=SNAPSHOT_SHA:raise ValueError('Snapshot helper differs')
    guard=load('network_guard',stage/'network_guard.py');sys.modules['network_guard']=guard
    return load('wg_gateway',stage/'participant_gateway.py'),load('wg_snapshot',stage/'run_network_pilot.py')


def plan(token):
    if not re.fullmatch('[0-9a-f]{12}',token):raise ValueError('Unexpected trial token')
    return {role:'sh-wg-'+token+'-'+role for role in ('gw','c1','c2','svc')}


def policy():
    return dict(teams={str(t):{'probe':dict(game_address=f'10.189.{t}.2',port=8080)} for t in (1,2)},
        participant_endpoints={'scoreboard':dict(address='10.189.0.11',port=8080),
                               'submission':dict(address='10.189.0.10',port=6666)})


def kernel_modules():return {line.split()[0] for line in Path('/proc/modules').read_text().splitlines()}


def module_plan():
    # Resolve the installed kernel's own dependency closure. Never install or
    # download modules and never remove anything already loaded before the test.
    records=[];root=Path('/lib/modules',platform.release()).resolve()
    for line in call(['/usr/sbin/modprobe','--show-depends','wireguard']).stdout.splitlines():
        words=line.split()
        if words and words[0]=='builtin':continue
        if len(words)!=2 or words[0]!='insmod':raise ValueError('Unexpected installed module plan')
        path=Path(words[1]);resolved=path.resolve(strict=True)
        if not resolved.is_relative_to(root) or not re.search(r'\.ko(?:\.(?:zst|xz|gz))?$',path.name):
            raise ValueError('Module outside the running kernel tree')
        trusted(resolved)
        name=call(['/usr/sbin/modinfo','-F','name',path]).stdout.strip()
        if not re.fullmatch('[a-zA-Z0-9_]+',name):raise ValueError('Unexpected module name')
        records.append(name)
    if len(records)>16 or len(set(records))!=len(records) or not records or records[-1]!='wireguard':
        raise ValueError('Require the reviewed loadable WireGuard dependency plan')
    return records


def start_ticks(pid):return Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[19]


def stop_owned(record,wait=True):
    fd=None
    try:
        fd=os.pidfd_open(record['pid'])
        if start_ticks(record['pid'])!=record['start_ticks']:return
        signal.pidfd_send_signal(fd,signal.SIGTERM)
        if not wait:return
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            try:
                if Path(f'/proc/{record["pid"]}/stat').read_text().rsplit(')',1)[1].split()[0]=='Z':break
            except FileNotFoundError:break
            time.sleep(.05)
        else:raise ValueError('Owned process did not exit after TERM')
        try:os.waitpid(record['pid'],os.WNOHANG)
        except ChildProcessError:pass
    except (FileNotFoundError,ProcessLookupError):pass
    finally:
        if fd is not None:os.close(fd)


def read_state(stage):
    trusted(stage);trusted(stage/'state.json')
    info=(stage/'state.json').lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Linked cleanup state')
    if stage.parent!=ROOT or not re.fullmatch('crypto-[0-9a-f]{12}',stage.name):raise ValueError('Unexpected crypto stage')
    state=json.loads((stage/'state.json').read_text());token=stage.name.removeprefix('crypto-')
    if state['names']!=plan(token) or len(state['originals'])!=46 \
            or not all(re.fullmatch('[0-9a-f]{64} (exited|created)',row) for row in state['originals']) \
            or type(state['owner']['pid'])!=int or state['owner']['pid']<=1 \
            or not str(state['owner']['start_ticks']).isdigit():raise ValueError('Unexpected cleanup ownership')
    if not 1<=len(state['module_plan'])<=16 or state['module_plan'][-1]!='wireguard' \
            or len(set(state['module_plan']))!=len(state['module_plan']) \
            or any(not re.fullmatch('[a-zA-Z0-9_]+',name) for name in state['module_plan']):
        raise ValueError('Unexpected recorded module plan')
    for record in state['namespaces']:
        if record['name'] not in state['names'].values() or type(record['inode'])!=int or record['inode']<=0:
            raise ValueError('Unexpected recorded namespace')
    if len({r['name'] for r in state['namespaces']})!=len(state['namespaces']):
        raise ValueError('Duplicate namespace records')
    for record in state['processes']:
        if type(record['pid'])!=int or record['pid']<=1 or not str(record['start_ticks']).isdigit():
            raise ValueError('Unexpected recorded listener process')
    for record in state['keyfiles']:
        if record['file'] not in ('gw.wg.conf','c1.wg.conf','c2.wg.conf') or not re.fullmatch('[0-9a-f]{64}',record['sha256']):
            raise ValueError('Unexpected recorded key file')
    return state


def retire_modules(state):
    for name in reversed(state['module_plan']):
        if name in state['before_modules'] or not Path('/sys/module',name).exists():continue
        # Namespace destruction can leave a brief kernel reference. Wait for
        # zero references, boundedly; never force removal or conceal in-use state.
        refcount=Path('/sys/module',name,'refcnt');deadline=time.monotonic()+2
        while refcount.is_file() and int(refcount.read_text().strip())!=0:
            if time.monotonic()>=deadline:raise ValueError('New module is still in use; retain '+name)
            time.sleep(.05)
        call(['/usr/sbin/rmmod',name])


def cleanup(stage):
    import fcntl
    state=read_state(stage);_,old=helpers(stage);errors=[]
    with (stage/'cleanup.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return ['Owner cleanup is already active']
        for record in reversed(state['processes']):
            try:stop_owned(record)
            except Exception as error:errors.append('Process: '+str(error))
        for record in reversed(state['namespaces']):
            try:
                path=Path('/var/run/netns',record['name'])
                if not path.exists():continue
                if path.stat().st_ino!=record['inode'] or call(['/usr/sbin/ip','netns','pids',record['name']]).stdout.strip():
                    raise ValueError('Namespace identity/consumers changed')
                if record.get('public_key') and ns(record['name'],'wg','show','wg0','public-key').stdout.strip()!=record['public_key']:
                    raise ValueError('Namespace WireGuard identity differs')
                call(['/usr/sbin/ip','netns','delete',record['name']])
            except Exception as error:errors.append('Namespace: '+str(error))
        if not errors and state.get('module_requested'):
            try:retire_modules(state)
            except Exception as error:errors.append('Kernel module retirement: '+str(error))
        if not errors:
            for record in state['keyfiles']:
                try:
                    path=stage/record['file'];info=path.lstat()
                    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 \
                            or digest(path.read_bytes())!=record['sha256']:raise ValueError('Private key file differs; retain it')
                    path.unlink()
                except FileNotFoundError:continue
                except Exception as error:errors.append('Private key retirement: '+str(error))
        try:
            if inventory()!=state['originals'] or call(DOCKER+['ps','-q']).stdout.strip():raise ValueError('Original stopped inventory differs')
            if images()!=state['images']:raise ValueError('Original image inventory differs')
            if old.module_state()!=state['before_bridge_module'] or old.firewall_snapshot()!=state['before_firewall']:
                raise ValueError('Host filter/bridge state differs')
            expected=set(state['before_modules'])&set(state['module_plan'])
            if kernel_modules()&set(state['module_plan'])!=expected:raise ValueError('Planned kernel module state differs')
        except Exception as error:errors.append(str(error))
    return errors


def private_config(stage,state,role,text):
    if role not in ('gw','c1','c2'):raise ValueError('Unexpected key role')
    name=role+'.wg.conf';path=stage/name
    state['keyfiles'].append(dict(file=name,sha256=digest(text.encode())));write(stage/'state.json',state)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as out:out.write(text)
    return path


def connect(client,address,port,source=''):
    result=json.loads(ns(client,'/usr/bin/python3','-I','-B','-c',PROBE,address,str(port),source).stdout)
    if not isinstance(result,dict) or type(result.get('reachable')) is not bool:raise ValueError('Unexpected probe response')
    return result


def positive(client,address,port,expected_source=None):
    for attempt in range(3):
        answer=connect(client,address,port)
        if answer['reachable']:
            if expected_source is not None and answer.get('source')!=expected_source:
                raise ValueError(f'Authenticated source differs for {address}:{port}')
            return
        if attempt<2:time.sleep(.2)
    raise ValueError(f'Encrypted positive control failed: {client} -> {address}:{port}; '
                     f'{answer.get("socket_error","unreachable")} errno={answer.get("errno")}')


def positive_controls(names,endpoints):
    # A server with roaming peers learns each endpoint from authenticated client
    # traffic. A silent second client is not yet a reachable laptop witness.
    # Establish both real tunnels before attempting any cross-peer baseline.
    for team in (1,2):
        positive(names['c'+str(team)],f'10.189.{team}.2',8080,f'10.79.{team}.1')
    for address,port in endpoints['svc']+endpoints['gw']+endpoints['c2']:
        positive(names['c1'],address,port)


def diagnostics(state):
    """Bounded, credential-free peer and route evidence before namespace cleanup."""
    result={'peers':{},'routes':{},'errors':[]};deadline=time.monotonic()+4
    def inspect(args):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('Diagnostic budget exhausted')
        answer=subprocess.run(args,capture_output=True,text=True,env=ENV,timeout=min(.75,remaining))
        if answer.returncode:raise ValueError('Diagnostic command refused: '+(answer.stderr or '')[:160])
        return answer.stdout
    for role in ('gw','c1','c2'):
        try:
            rows={}
            for field in ('latest-handshakes','transfer'):
                raw=inspect(['/usr/sbin/ip','netns','exec',state['names'][role],'wg','show','wg0',field])
                values=[]
                for line in raw.splitlines():
                    words=line.split()
                    if len(words)!=(2 if field=='latest-handshakes' else 3):raise ValueError('Unexpected peer diagnostic format')
                    values.append(dict(peer_id=digest(words[0].encode())[:12],values=[int(value) for value in words[1:]]))
                rows[field]=values
            result['peers'][role]=rows
        except Exception as error:result['errors'].append(role+': '+type(error).__name__+': '+str(error))
    for role,name in state['names'].items():
        try:
            result['routes'][role]=json.loads(inspect(['/usr/sbin/ip','-n',name,'-j','-4','route','show','table','all']))
        except Exception as error:result['errors'].append(role+' routes: '+type(error).__name__+': '+str(error))
    return result


def filter_for_lab(gateway,config):
    text=gateway.filter_text(config)
    # Production sockets are born outside the gateway namespace. This isolated
    # lab births them inside it, so allow only the local underlay's encrypted UDP.
    needle='-A INPUT -i lo -j ACCEPT\n'
    if text.count(needle)!=1:raise ValueError('Gateway filter layout changed')
    return text.replace(needle,needle+'-A INPUT -i underbr -s 192.0.2.0/24 -d 192.0.2.1/32 -p udp --dport 51820 -j ACCEPT\n')


def run_trial(stage,state,gateway,report):
    names=state['names'];children=[]
    def passed(message):report['checks'].append(message);print('PASS: '+message,flush=True)
    if inventory()!=state['originals'] or images()!=state['images'] or kernel_modules()!=set(state['before_modules']):
        raise ValueError('Original inventory/modules changed before setup')
    state['module_requested']=True;write(stage/'state.json',state);call(['/usr/sbin/modprobe','wireguard'])
    for role,name in names.items():
        call(['/usr/sbin/ip','netns','add',name]);record=dict(name=name,inode=Path('/var/run/netns',name).stat().st_ino)
        state['namespaces'].append(record);write(stage/'state.json',state)
        call(['/usr/sbin/ip','-n',name,'link','set','lo','up'])
    def ip(role,*args):return call(['/usr/sbin/ip','-n',names[role],*args])
    def address(role,interface,value):ip(role,'addr','add',value,'dev',interface)
    def link(left,leftif,right,rightif):
        ns(names[left],'/usr/sbin/ip','link','add',leftif,'type','veth','peer','name',rightif,'netns',names[right])
        for role,interface in ((left,leftif),(right,rightif)):ip(role,'link','set',interface,'up')
    ip('gw','link','add','underbr','type','bridge');address('gw','underbr','192.0.2.1/24');ip('gw','link','set','underbr','up')
    for team in (1,2):
        link('gw','u'+str(team),'c'+str(team),'under');ip('gw','link','set','u'+str(team),'master','underbr')
        address('c'+str(team),'under',f'192.0.2.{team+10}/24')
    link('gw','game','svc','game')
    for value in ('10.189.0.254/16','10.189.1.254/16','10.189.2.254/16'):address('gw','game',value)
    for value in ('10.189.1.2/16','10.189.2.2/16','10.189.0.10/16','10.189.0.11/16','10.189.0.30/16'):address('svc','game',value)
    ip('svc','route','add','10.79.0.0/16','via','10.189.0.254')
    ns(names['gw'],'sysctl','-qw','net.ipv4.ip_forward=1')
    private={role:call(['wg','genkey']).stdout.strip() for role in ('gw','c1','c2')}
    public={role:call(['wg','pubkey'],input=key+'\n').stdout.strip() for role,key in private.items()}
    for role in private:
        text='[Interface]\nPrivateKey = '+private[role]+'\n'
        if role=='gw':
            text+='ListenPort = 51820\n'
            for team in (1,2):text+=f'\n[Peer]\nPublicKey = {public["c"+str(team)]}\nAllowedIPs = 10.79.{team}.1/32\n'
        else:text+='\n[Peer]\nPublicKey = '+public['gw']+'\nEndpoint = 192.0.2.1:51820\nAllowedIPs = 10.189.0.0/16, 10.79.0.0/16\n'
        config=private_config(stage,state,role,text)
        ip(role,'link','add','wg0','type','wireguard');ns(names[role],'wg','setconf','wg0',config)
        record=next(r for r in state['namespaces'] if r['name']==names[role]);record['public_key']=public[role];write(stage/'state.json',state)
        address(role,'wg0','10.79.0.1/16' if role=='gw' else f'10.79.{int(role[1])}.1/32')
        ip(role,'link','set','wg0','mtu','1380');ip(role,'link','set','wg0','up')
        if role!='gw':
            for subnet in ('10.189.0.0/16','10.79.0.0/16'):ip(role,'route','add',subnet,'dev','wg0')
    private.clear()
    endpoints={'svc':[['10.189.1.2',8080],['10.189.2.2',8080],['10.189.0.10',6666],['10.189.0.11',8080],
                      ['10.189.0.30',5432],['10.189.2.2',18080]],
               'gw':[['10.189.0.254',2222]],'c2':[['10.79.2.1',4444]]}
    for role,targets in endpoints.items():
        child=subprocess.Popen(['/usr/sbin/ip','netns','exec',names[role],'/usr/bin/python3','-I','-B','-c',SERVER,json.dumps(targets)],
            stdout=subprocess.PIPE,stderr=(stage/(role+'-server.stderr')).open('w'),text=True,env=ENV)
        children.append(child);state['processes'].append(dict(pid=child.pid,start_ticks=start_ticks(child.pid)));write(stage/'state.json',state)
        if not select.select([child.stdout],[],[],4)[0] or child.stdout.readline()!='ready\n':raise ValueError('Synthetic listener startup failed')
    positive_controls(names,endpoints)
    passed('both peers establish real encrypted tunnels before all live permitted and forbidden positive controls')
    config=gateway.layout(policy(),'10.189.0.0/16',names['gw'])
    ns(names['gw'],'iptables-restore',input=filter_for_lab(gateway,config))
    for team in (1,2):
        for address_,port in [('10.189.1.2',8080),('10.189.2.2',8080),('10.189.0.10',6666),('10.189.0.11',8080)]:
            if connect(names['c'+str(team)],address_,port)!={'reachable':True,'source':f'10.189.{team}.254'}:
                raise ValueError('Encrypted peer role/source translation differs')
        if connect(names['c'+str(team)],'10.189.0.254',2222)!={'reachable':True,'source':f'10.79.{team}.1'}:
            raise ValueError('Private SSH-port route blocked or peer identity changed')
    passed('both encrypted peers reach declared challenge/control roles with distinct team NAT and private SSH-port identity')
    for address_,port in [('10.189.0.30',5432),('10.189.2.2',18080),('10.79.2.1',4444)]:
        if connect(names['c1'],address_,port)['reachable']:raise ValueError('Encrypted peer reached a forbidden live sentinel')
    if any(child.poll() is not None for child in children):raise ValueError('Listener exited; no denial acceptance claimed')
    passed('live backend, undeclared challenge port and other participant device stay blocked through the VPN')
    address('c1','wg0','10.79.2.1/32')
    try:
        if connect(names['c1'],'10.189.0.10',6666,'10.79.2.1')['reachable']:raise ValueError('Peer forged another team source')
    finally:ip('c1','addr','del','10.79.2.1/32','dev','wg0')
    if not connect(names['c2'],'10.189.0.10',6666)['reachable']:raise ValueError('Legitimate source unavailable after spoof test')
    passed('WireGuard rejects another team source from the wrong authenticated key while its rightful peer remains usable')
    handshakes=ns(names['gw'],'wg','show','wg0','latest-handshakes').stdout.splitlines()
    if {r.split()[0] for r in handshakes}!=set(public.values())-{public['gw']} or not all(int(r.split()[1])>0 for r in handshakes):
        raise ValueError('Two authenticated handshakes were not observed')
    passed('kernel reports handshakes for exactly the two configured client public keys')
    ns(names['gw'],'wg','set','wg0','peer',public['c1'],'remove')
    if connect(names['c1'],'10.189.0.10',6666)['reachable'] or not connect(names['c2'],'10.189.0.10',6666)['reachable']:
        raise ValueError('Live revocation did not isolate exactly the selected peer')
    passed('live peer revocation blocks only the revoked team device; the other encrypted peer still works')
    report.update(status='passed-native-private-wireguard',vpn_tested=True,authenticated_peers=2,
        production_filter_renderer_tested=True,production_gateway_lifecycle_tested=False,
        live_revocation_tested=True,persistent_revocation_tested=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-host',required=True)
    parser.add_argument('--bundle',type=Path);parser.add_argument('--manifest-sha');parser.add_argument('--apply',action='store_true')
    parser.add_argument('--cleanup-stage',type=Path);args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or args.expected_host!='hack0n2025-vm' \
            or socket.gethostname()!=args.expected_host or platform.machine() not in ('aarch64','arm64'):
        raise ValueError('Require root on the reviewed ARM host')
    if args.cleanup_stage:
        state=read_state(args.cleanup_stage);stop_owned(state['owner'],wait=False);time.sleep(3)
        errors=cleanup(args.cleanup_stage);write(args.cleanup_stage/'watchdog-report.json',dict(cleanup_errors=errors));return bool(errors)
    if args.bundle is None or args.manifest_sha is None:raise ValueError('Supply the reviewed bundle')
    raw=(args.bundle/'manifest.json').read_bytes()
    if digest(raw)!=args.manifest_sha:raise ValueError('Manifest differs')
    manifest=json.loads(raw);files={}
    if set(manifest)!=FILES:raise ValueError('Unexpected payload files')
    for name,checksum in manifest.items():
        path=args.bundle/name;item=path.lstat()
        if not stat.S_ISREG(item.st_mode) or item.st_nlink!=1 or item.st_size>128*1024:raise ValueError('Unsafe payload')
        files[name]=path.read_bytes()
        if digest(files[name])!=checksum:raise ValueError('Payload checksum differs')
    pre=load('wg_preflight',args.bundle/'native_network_preflight.py');inspection={};pre.collect(inspection)
    if inspection['existing_namespace_count']!=0:raise ValueError('Existing named namespaces; review before trial')
    modules=module_plan()
    print('Preflight passed: 46 stopped originals, tools, reserve, no named namespaces; installed WireGuard dependency plan verified.',flush=True)
    if not args.apply:return 0
    trusted(ROOT);token=secrets.token_hex(6);stage=ROOT/('crypto-'+token);stage.mkdir(mode=0o700)
    for name,value in files.items():(stage/name).write_bytes(value)
    gateway,old=helpers(stage)
    state=dict(names=plan(token),owner=dict(pid=os.getpid(),start_ticks=start_ticks(os.getpid())),
        originals=inventory(),images=images(),before_firewall=old.firewall_snapshot(),before_bridge_module=old.module_state(),
        before_modules=sorted(kernel_modules()),module_plan=modules,module_requested=False,namespaces=[],processes=[],keyfiles=[])
    write(stage/'state.json',state)
    report=dict(status='failed',checks=[],failures=[],cleanup_errors=[],vpn_tested=False,
        scope='isolated native WireGuard peers and gateway rule renderer; synthetic endpoint roles only',
        external_participant_device_tested=False,actual_ssh_tested=False,actual_platform_tested=False,
        public_ports_opened=False,host_routes_changed=False,containers_started=False,
        traffic_limits_tested=False,packet_ipv6_tested=False,source_data_mounts_used=False)
    unit='silverhill-wireguard-'+token;timer=False
    def interrupted(signum,frame):
        for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT,signal.SIGALRM):signal.signal(sig,signal.SIG_IGN)
        raise InterruptedError('Bounded encrypted trial interrupted')
    for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT,signal.SIGALRM):signal.signal(sig,interrupted)
    print('Private report: '+str(stage/'report.json'),flush=True)
    try:
        call(['/usr/bin/systemd-run','--unit='+unit,'--on-active=240s','--timer-property=AccuracySec=1s',
              '/usr/bin/python3','-I','-B',stage/'native_wireguard_trial.py','--expected-host',args.expected_host,'--cleanup-stage',stage])
        timer=True;call(['/usr/bin/systemctl','is-active',unit+'.timer']);signal.alarm(180)
        run_trial(stage,state,gateway,report)
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        try:
            snapshot=diagnostics(state);write(stage/'network-before-cleanup.json',snapshot)
            report['diagnostics_file']=str(stage/'network-before-cleanup.json')
            report['peer_diagnostics']=snapshot['peers']
        except Exception as diagnostic_error:report['diagnostic_error']=type(diagnostic_error).__name__+': '+str(diagnostic_error)
    finally:
        signal.alarm(0)
        try:report['cleanup_errors']=cleanup(stage)
        except Exception as error:report['cleanup_errors']=[type(error).__name__+': '+str(error)]
        if not report['cleanup_errors']:
            try:
                if timer:call(['/usr/bin/systemctl','stop',unit+'.timer'])
            except Exception as error:report['cleanup_errors'].append('Timer retirement: '+str(error))
            if not report['cleanup_errors']:report.update(original_inventory_preserved=True,original_images_preserved=True,
                zero_running_containers=True,original_filter_and_bridge_state_restored=True,
                planned_kernel_module_state_restored=True,private_keys_retired=True)
        if report['cleanup_errors']:report['status']='failed-cleanup'
        write(stage/'report.json',report)
    print(json.dumps(report,indent=2));print('Report: '+str(stage/'report.json'))
    return report['status']!='passed-native-private-wireguard'


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except Exception as error:
        print('STOPPED: '+type(error).__name__+': '+str(error),file=sys.stderr);raise SystemExit(1)
