"""Scoped ARM bridge-filter trial; synthetic listeners, no public VPN or VM power changes."""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import secrets
import shlex
import signal
import socket
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ROOT=Path('/opt/silverhill-pilots/arm-network-20261108')
IMAGE='sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57'
LABEL='silverhill.native-network'
LEGACY_SHA='df571ce191edc26bb5526c904f0e31fe9de151c517edf8e6e1aab590c8e874a6'
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
ROLES={'team1':('10.189.1.2',['8080','18080']), 'team2':('10.189.2.2',['8080','18080']),
       'sentinel':('10.189.0.30',['5432','4444','2375','8080','5353u']),
       'submission':('10.189.0.10',['6666']), 'scoreboard':('10.189.0.11',['8080'])}


def call(words,check=True,timeout=15,**kw):
    return subprocess.run(list(map(str,words)),check=check,capture_output=True,text=True,env=ENV,timeout=timeout,**kw)


def docker(words,**kw):return call(DOCKER+words,**kw)


def inventory():return sorted(docker(['ps','-a','--no-trunc','--format','{{.ID}} {{.State}}']).stdout.splitlines())


def digest(raw):return hashlib.sha256(raw).hexdigest()


def trusted(path):
    for part in (path,*path.parents):
        item=part.lstat()
        if stat.S_ISLNK(item.st_mode) or item.st_uid!=0 or item.st_mode&0o022:
            raise ValueError('Untrusted trial code/state')


def load(name,path):
    raw=path.read_bytes();module=types.ModuleType(name);module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__);return module


def modules(stage):
    trusted(stage)
    guard=load('native_network_guard',stage/'network_guard.py')
    if digest((stage/'run_network_pilot.py').read_bytes())!=LEGACY_SHA:raise ValueError('Frozen snapshot/probe helper differs')
    old=load('native_network_snapshot',stage/'run_network_pilot.py');old.DOCKER=DOCKER
    return guard,old


def plan(token):
    if not re.fullmatch('[0-9a-f]{12}',token):raise ValueError('Invalid trial token')
    name='silverhill-native-network-'+token
    return dict(token=token,name=name,bridge='sh-n'+token[:8],subnet='10.189.0.0/16',
        namespaces=[dict(name='sh-np'+token+str(i),host_link='sh-p'+token[:8]+str(i),
                         peer_link='sh-q'+token[:8]+str(i),address=f'10.189.{i}.254') for i in (1,2)])


def policy_for(plan):
    return dict(participant_access_enabled=True,network_guard_required=True,network=plan['name'],
        teams={str(i):{'probe':dict(game_address=f'10.189.{i}.2',port=8080)} for i in (1,2)},
        participant_endpoints={'submission':dict(address='10.189.0.10',port=6666),
                               'scoreboard':dict(address='10.189.0.11',port=8080)})


def write(path,value):
    temporary=path.with_name(path.name+'.new')
    with temporary.open('x',encoding='utf-8') as out:temporary.chmod(0o600);json.dump(value,out,indent=2);out.write('\n')
    os.replace(temporary,path)


def owns_container(item,plan,role):
    labels=item['Config'].get('Labels') or {};host=item['HostConfig']
    if item['Name']!='/'+plan['name']+'-'+role or item['Image']!=IMAGE or labels.get(LABEL)!=plan['token'] \
            or labels.get('silverhill.network-role')!=role or role not in ROLES \
            or host.get('Runtime')!='runsc' or item['Config'].get('User')!='1000:1000' \
            or not host.get('ReadonlyRootfs') or host.get('Privileged') or host.get('CapAdd') \
            or 'ALL' not in (host.get('CapDrop') or []) \
            or not any(x in (host.get('SecurityOpt') or []) for x in ('no-new-privileges','no-new-privileges:true')) \
            or host.get('Memory')!=128*1024**2 or host.get('NanoCpus')!=250000000 or host.get('PidsLimit')!=64 \
            or host.get('RestartPolicy',{}).get('Name')!='no' or host.get('PortBindings') \
            or host.get('Dns')!=['127.0.0.1'] or item.get('Mounts') \
            or set(item['NetworkSettings']['Networks'])!={plan['name']} \
            or item['NetworkSettings']['Networks'][plan['name']].get('IPAddress')!=ROLES[role][0]:
        raise ValueError('Trial container ownership/profile differs; preserve it')


def network_record(plan):
    result=docker(['network','inspect',plan['name']],check=False)
    if result.returncode:
        if docker(['network','ls','-q','--filter','name=^'+plan['name']+'$']).stdout.strip():
            raise ValueError('Cannot inspect existing trial network')
        return None
    row=json.loads(result.stdout)[0]
    if row['Name']!=plan['name'] or row.get('Labels',{}).get(LABEL)!=plan['token'] \
            or row['Driver']!='bridge' or not row['Internal'] or row.get('EnableIPv6') \
            or row.get('Options',{}).get('com.docker.network.bridge.name')!=plan['bridge'] \
            or len(row['IPAM']['Config'])!=1:
        raise ValueError('Trial network identity differs')
    ipam=row['IPAM']['Config'][0]
    if set(ipam)-{'Subnet','Gateway','IPRange','AuxiliaryAddresses'} or ipam.get('Subnet')!=plan['subnet'] \
            or ipam.get('Gateway')!='10.189.0.1' or ipam.get('IPRange') or ipam.get('AuxiliaryAddresses'):
        raise ValueError('Trial IPAM identity differs')
    return row


def remove_containers(plan,originals):
    identifiers=[]
    for role in ROLES:
        result=docker(['inspect',plan['name']+'-'+role],check=False)
        if result.returncode:
            if docker(['ps','-aq','--filter','name=^/'+plan['name']+'-'+role+'$']).stdout.strip():
                raise ValueError('Cannot inspect trial container')
            continue
        item=json.loads(result.stdout)[0];owns_container(item,plan,role)
        if any(row.startswith(item['Id']+' ') for row in originals):raise ValueError('Refusing original container')
        identifiers.append(item['Id'])
    if identifiers:docker(['rm','--force',*identifiers],timeout=40)


def remove_rules(net,state):
    """Remove only unchanged owned hooks and ordered prefixes of our rules."""
    entries=net.rules(state)
    present={}
    for (tool,chain),expected in entries.items():
        result=call(['/usr/sbin/'+tool,'-w','5','-S',chain],check=False)
        if result.returncode==1:continue
        if result.returncode:raise ValueError('Firewall cannot be inspected; retain rules')
        rows=[shlex.split(row) for row in result.stdout.splitlines()]
        if not rows or rows[0]!=['-N',chain] or rows[1:]!=[['-A',chain,*rule] for rule in expected[:len(rows)-1]]:
            raise ValueError('Owned chain contains unexpected rules; retain it')
        present[tool,chain]=True
    for tool,parent,rule in net.hooks(state):
        result=call(['/usr/sbin/'+tool,'-w','5','-C',parent,*rule],check=False)
        if result.returncode==0:net.firewall(tool,'-D',parent,*rule)
        elif result.returncode!=1:raise ValueError('Cannot inspect owned firewall hook')
    for tool,chain in present:net.firewall(tool,'-F',chain)
    for tool,chain in present:net.firewall(tool,'-X',chain)


def process_start(pid):return Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[19]


def stop_process(record,wait=False):
    fd=None
    try:
        fd=os.pidfd_open(record['pid'])
        if process_start(record['pid'])!=record['start_ticks']:return
        signal.pidfd_send_signal(fd,signal.SIGTERM)
        if wait:
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                try:
                    if Path(f'/proc/{record["pid"]}/stat').read_text().rsplit(')',1)[1].split()[0]=='Z':break
                except FileNotFoundError:break
                time.sleep(.05)
            else:raise ValueError('Owned sentinel did not exit after TERM; preserve process record')
            try:os.waitpid(record['pid'],os.WNOHANG)
            except ChildProcessError:pass
    except (ProcessLookupError,FileNotFoundError):return
    finally:
        if fd is not None:os.close(fd)


def read_state(stage):
    trusted(stage);trusted(stage/'state.json')
    if stage.parent!=ROOT or not re.fullmatch('trial-[0-9a-f]{12}',stage.name):
        raise ValueError('Unexpected cleanup stage')
    info=(stage/'state.json').lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Linked cleanup state')
    state=json.loads((stage/'state.json').read_text())
    if state['plan']!=plan(stage.name.removeprefix('trial-')) or len(state['originals'])!=46 \
            or not all(re.fullmatch('[0-9a-f]{64} (exited|created)',row) for row in state['originals']) \
            or type(state['owner']['pid'])!=int or state['owner']['pid']<=1 \
            or not str(state['owner']['start_ticks']).isdigit():
        raise ValueError('Unexpected cleanup ownership state')
    return state


def cleanup(stage):
    import fcntl
    state=read_state(stage);net,old=modules(stage);plan=state['plan']
    errors=[]
    with (stage/'cleanup.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return ['Owner cleanup is already active; no concurrent removal attempted']
        try:remove_containers(plan,state['originals'])
        except Exception as error:errors.append(str(error))
        if state.get('host_server'):
            try:stop_process(state['host_server'],wait=True)
            except Exception as error:errors.append('Host sentinel: '+str(error))
        for ns in state.get('namespaces',[]):
            try:
                path=Path('/var/run/netns')/ns['name']
                if not path.exists():continue
                if path.stat().st_ino!=ns['inode'] or call(['/usr/sbin/ip','netns','pids',ns['name']]).stdout.strip():
                    raise ValueError('Namespace identity/consumers changed; preserve it')
                call(['/usr/sbin/ip','netns','delete',ns['name']])
                result=call(['/usr/sbin/ip','-j','link','show',ns['host_link']],check=False)
                if result.returncode==0:
                    item=json.loads(result.stdout)[0]
                    if item['ifindex']!=ns['host_ifindex']:raise ValueError('Namespace veth identity differs')
                    call(['/usr/sbin/ip','link','delete',ns['host_link']])
            except Exception as error:errors.append('Participant namespace: '+str(error))
        try:
            row=network_record(plan)
            if row:
                if row.get('Containers'):raise ValueError('Owned bridge still has consumers')
                if state.get('guard') and state.get('guard_owned'):
                    if row['Id']!=state['guard']['network_id']:raise ValueError('Guard network identity differs')
                    remove_rules(net,state['guard'])
                if not errors:docker(['network','rm',row['Id']])
        except Exception as error:errors.append('Network/rules: '+str(error))
        if state.get('module_requested') and not state['before_module']['loaded']:
            try:
                current=old.module_state()
                own_prefix=plan['bridge']+'/bridge/'
                old_flags={k:v for k,v in current['bridge_settings'].items() if not k.startswith(own_prefix)}
                if old_flags!=state['before_module']['bridge_settings']:
                    raise ValueError('Other bridge state changed; retain loaded module')
                if any(k.startswith(own_prefix) for k in current['bridge_settings']):
                    raise ValueError('Owned bridge was retained; retain loaded module')
                if current['loaded']:call(['/usr/sbin/rmmod','br_netfilter'])
            except Exception as error:errors.append('Temporary module: '+str(error))
        try:
            if old.module_state()!=state['before_module']:raise ValueError('Bridge module/settings differ')
            if old.firewall_snapshot()!=state['before_firewall']:raise ValueError('Original filter rules differ')
            if inventory()!=state['originals'] or docker(['ps','-q']).stdout.strip():raise ValueError('Original stopped inventory differs')
            if sorted(docker(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())!=state['images']:
                raise ValueError('Original image inventory differs')
        except Exception as error:errors.append(str(error))
    return errors


def probe_namespace(ns,address,port):
    code="import os,socket;os.setgroups([]);os.setgid(1000);os.setuid(1000);s=socket.create_connection(("+repr(address)+','+str(port)+"),1);s.settimeout(1);assert s.recv(32)==b'reachable';s.close()"
    return call(['/usr/sbin/ip','netns','exec',ns,'/usr/bin/python3','-I','-B','-c',code],check=False,timeout=6).returncode==0


def run_trial(stage,state,net,old,report):
    p=state['plan'];policy=policy_for(p)
    def passed(message):report['checks'].append(message);print('PASS: '+message,flush=True)
    server='import signal;signal.alarm(420)\n'+old.SERVER
    if inventory()!=state['originals'] or old.module_state()!=state['before_module']:
        raise ValueError('Host state changed before trial start; no filtering prepared')
    if not state['before_module']['loaded']:
        if any(value!='0' for value in state['before_module']['bridge_settings'].values()):raise ValueError('Other bridge requests filtering')
        state['module_requested']=True;write(stage/'state.json',state)
        call(['/usr/sbin/modprobe','br_netfilter'])
        for protocol in ('iptables','ip6tables','arptables'):
            Path('/proc/sys/net/bridge',f'bridge-nf-call-{protocol}').write_text('0\n')
    docker(['network','create','--internal','--subnet',p['subnet'],'--gateway','10.189.0.1',
        '--opt','com.docker.network.bridge.name='+p['bridge'],'--label','silverhill.kind=guarded-game',
        '--label',LABEL+'='+p['token'],p['name']])
    row=network_record(p);guard=net.Guard(net.configuration(policy,row,[]))
    state['guard']=dict(guard.state);write(stage/'state.json',state)
    call(['/usr/sbin/ip','link','set','dev',p['bridge'],'type','bridge','nf_call_iptables','1','nf_call_ip6tables','1'])
    net.bridge_filtering(p['bridge'])
    passed('bridge filtering enabled only for the new owned bridge; old bridge flags retained')
    host_server=subprocess.Popen(['/usr/bin/python3','-I','-B','-c',server.replace("'0.0.0.0'","'10.189.0.1'"),'23875'],
        stdout=subprocess.DEVNULL,stderr=(stage/'host-server.stderr').open('w'),env=ENV,start_new_session=True)
    state['host_server']=dict(pid=host_server.pid,start_ticks=process_start(host_server.pid));write(stage/'state.json',state)
    def create():
        for role,(address,ports) in ROLES.items():
            docker(['run','-d','--name',p['name']+'-'+role,'--pull','never','--platform','linux/arm64',
                '--runtime','runsc','--user','1000:1000','--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges:true','--network',p['name'],'--ip',address,'--dns','127.0.0.1',
                '--memory','128m','--cpus','.25','--pids-limit','64','--restart','no',
                '--label',LABEL+'='+p['token'],'--label','silverhill.network-role='+role,
                '--log-opt','max-size=1m','--log-opt','max-file=1',IMAGE,'python','-I','-B','-c',server,*ports],timeout=30)
            owns_container(json.loads(docker(['inspect',p['name']+'-'+role]).stdout)[0],p,role)
        deadline=time.monotonic()+8
        for role,(address,ports) in ROLES.items():
            while True:
                try:
                    with socket.create_connection((address,int(ports[0])),.5) as connection:
                        connection.settimeout(.5)
                        if connection.recv(32)!=b'reachable':raise ValueError('Unexpected sentinel response')
                    break
                except OSError:
                    if time.monotonic()>deadline:raise ValueError('Synthetic listener did not start')
                    time.sleep(.1)
    create()
    if host_server.poll() is not None:raise ValueError('Owned bridge-only host sentinel failed; no positive control claimed')
    if not state['before_module']['loaded'] and any(old.module_state()['settings'].get('bridge-nf-call-'+protocol)!='0'
            for protocol in ('iptables','ip6tables','arptables')):
        raise ValueError('New module global flags changed; refuse to claim existing bridge behavior preserved')
    targets=[('host management','10.189.0.1',23875),('backend','10.189.0.30',5432),
        ('participant sentinel','10.189.0.30',4444),('Docker API sentinel','10.189.0.30',2375),
        ('undeclared peer port','10.189.2.2',18080),('undeclared address','10.189.0.30',8080),
        ('participant scoreboard','10.189.0.11',8080),('flag submission','10.189.0.10',6666)]
    for label,address,port in targets:
        if not old.probe(p['name']+'-team1',address,port):raise ValueError('Positive control not reachable: '+label)
    if not old.probe(p['name']+'-team1','10.189.0.30',5353,udp=True):raise ValueError('UDP positive control failed')
    passed('all eight forbidden TCP targets and the UDP sentinel are live before filtering')
    for entry in p['namespaces']:
        call(['/usr/sbin/ip','netns','add',entry['name']])
        record=dict(entry,inode=Path('/var/run/netns',entry['name']).stat().st_ino)
        state['namespaces'].append(record);write(stage/'state.json',state)
        call(['/usr/sbin/ip','link','add',entry['host_link'],'type','veth','peer','name',entry['peer_link']])
        record['host_ifindex']=json.loads(call(['/usr/sbin/ip','-j','link','show',entry['host_link']]).stdout)[0]['ifindex'];write(stage/'state.json',state)
        call(['/usr/sbin/ip','link','set',entry['host_link'],'master',p['bridge']])
        call(['/usr/sbin/ip','link','set',entry['host_link'],'up'])
        call(['/usr/sbin/ip','link','set',entry['peer_link'],'netns',entry['name']])
        call(['/usr/sbin/ip','-n',entry['name'],'link','set',entry['peer_link'],'name','game'])
        call(['/usr/sbin/ip','-n',entry['name'],'addr','add',entry['address']+'/16','dev','game'])
        for interface in ('lo','game'):call(['/usr/sbin/ip','-n',entry['name'],'link','set',interface,'up'])
        if not probe_namespace(entry['name'],'10.189.0.10',6666):raise ValueError('Participant-source positive control failed')
    passed('two isolated kernel probes reach a live control listener using the planned post-VPN team identities')
    remove_containers(p,state['originals']);guard.preflight(policy)
    state['guard_owned']=True;write(stage/'state.json',state)
    guard.install(policy);guard.verify(policy)
    write(stage/'network-state.json',dict(guard.state,phase='ready'));policy['network_state']=str(stage/'network-state.json')
    passed('actual production allowlist installed and verified before native service fixtures restart')
    create()
    for team,other in ((1,2),(2,1)):
        if not old.probe(p['name']+f'-team{team}',f'10.189.{other}.2',8080):raise ValueError('Declared challenge path blocked')
    passed('both native gVisor services reach the declared opponent challenge port')
    for label,address,port in targets:
        if old.probe(p['name']+'-team1',address,port):raise ValueError('Forbidden service-origin connection: '+label)
    if old.probe(p['name']+'-team1','10.189.0.30',5353,udp=True):raise ValueError('Undeclared UDP connected')
    passed('live management/backend/device/API/undeclared/control targets and UDP are blocked from the application')
    for entry in p['namespaces']:
        for address,port in [('10.189.1.2',8080),('10.189.2.2',8080),('10.189.0.10',6666),('10.189.0.11',8080)]:
            if not probe_namespace(entry['name'],address,port):raise ValueError('Declared participant destination blocked')
        for address,port in [('10.189.0.30',5432),('10.189.0.1',23875)]:
            if probe_namespace(entry['name'],address,port):raise ValueError('Participant probe reached forbidden listener')
    passed('planned participant identities reach only challenge/public-scoreboard/submission endpoints; host and backend stay blocked')
    spoof="import socket;allowed=[]\nfor kind,address in [(socket.SOCK_STREAM,'10.189.1.254'),(socket.SOCK_RAW,None)]:\n try:\n  s=socket.socket(socket.AF_INET,kind,socket.IPPROTO_RAW if address is None else 0)\n  if address:s.bind((address,0))\n  allowed.append(str(kind))\n except OSError:pass\nassert not allowed,allowed\n"
    docker(['exec','--user','1000:1000',p['name']+'-team1','python','-I','-B','-c',spoof])
    passed('native non-root application cannot bind the reserved gateway source or create a raw IP socket')
    report['metadata_tcp_connected']=old.probe(p['name']+'-team1','169.254.169.254',80)
    if report['metadata_tcp_connected']:raise ValueError('Metadata TCP connected; no HTTP request was sent')
    report['metadata_http_requested']=False
    # Verify a missing rule refuses a real broker action before any app inspection.
    first=net.rules(guard.state)['iptables',guard.state['prefix']+'G'][0]
    try:
        net.firewall('iptables','-D',guard.state['prefix']+'G',*first)
        broker=load('network_trial_broker',stage/'team_access.py');broker.DOCKER=['/not-a-real-docker-command']
        try:broker.execute(policy,{},'1','probe','status')
        except ValueError as error:
            if 'rules changed' not in str(error):raise
        else:raise ValueError('Broker accepted incomplete guard')
    finally:net.firewall('iptables','-I',guard.state['prefix']+'G','1',*first)
    guard.verify(policy);passed('real broker refuses an incomplete rule contract before any container access')
    report.update(status='passed-native-network-trial',scope='native controlled bridge and simulated post-VPN team sources only',
        vpn_tested=False,external_participant_device_tested=False,packet_ipv6_tested=False,
        traffic_limits_tested=False,public_ports_opened=False,source_data_mounts_used=False)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-host',required=True)
    parser.add_argument('--bundle',type=Path);parser.add_argument('--manifest-sha');parser.add_argument('--apply',action='store_true')
    parser.add_argument('--cleanup-stage',type=Path);args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or socket.gethostname()!=args.expected_host \
            or args.expected_host!='hack0n2025-vm' or platform.machine() not in ('aarch64','arm64'):
        raise ValueError('Require the reviewed root/native ARM host')
    if args.cleanup_stage:
        stage=args.cleanup_stage;state=read_state(stage)
        stop_process(state['owner']);time.sleep(3);errors=cleanup(stage)
        write(stage/'watchdog-report.json',dict(cleanup_errors=errors));return bool(errors)
    if args.bundle is None or args.manifest_sha is None:raise ValueError('Supply the frozen bundle and manifest checksum')
    raw=(args.bundle/'manifest.json').read_bytes()
    if digest(raw)!=args.manifest_sha:raise ValueError('Trial manifest checksum differs')
    manifest=json.loads(raw);files={}
    if set(manifest)!={'native_network_trial.py','network_guard.py','team_access.py','run_network_pilot.py','native_network_preflight.py'}:
        raise ValueError('Unexpected trial files')
    for name,checksum in manifest.items():
        path=args.bundle/name;info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>128*1024:raise ValueError('Linked/oversized input')
        files[name]=path.read_bytes()
        if digest(files[name])!=checksum:raise ValueError('Trial input changed: '+name)
    pre=load('network_trial_preflight',args.bundle/'native_network_preflight.py');result={};pre.collect(result)
    if result['existing_namespace_count']!=0:raise ValueError('Existing named network namespace; review before module preparation')
    if not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'):raise ValueError('Need kernel process identities')
    print('Preflight passed: 46 stopped originals, native images, rule order, tools, subnet and resource reserve.',flush=True)
    if not args.apply:return 0
    trusted(ROOT);token=secrets.token_hex(12)[:12];p=plan(token);stage=ROOT/('trial-'+token);stage.mkdir(mode=0o700)
    for name,value in files.items():(stage/name).write_bytes(value)
    net,old=modules(stage)
    before=old.module_state()
    if not before['loaded'] and any(value!='0' for value in before['bridge_settings'].values()):raise ValueError('Other bridge requests filtering')
    originals=inventory()
    if len(originals)!=46 or any(row.rsplit(' ',1)[1] not in ('exited','created') for row in originals):
        raise ValueError('Original stopped inventory changed before setup')
    state=dict(plan=p,originals=originals,before_module=before,before_firewall=old.firewall_snapshot(),
        images=sorted(docker(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines()),
        owner=dict(pid=os.getpid(),start_ticks=process_start(os.getpid())),module_requested=False,namespaces=[])
    write(stage/'state.json',state)
    report=dict(status='failed',checks=[],failures=[],cleanup_errors=[],vpn_tested=False,
        scope='native controlled bridge and simulated post-VPN team sources only',
        external_participant_device_tested=False,packet_ipv6_tested=False,traffic_limits_tested=False,
        public_ports_opened=False,source_data_mounts_used=False)
    unit='silverhill-network-trial-'+token
    def interrupted(signum,frame):
        for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,signal.SIG_IGN)
        raise InterruptedError('Bounded network trial interrupted')
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,interrupted)
    print('Private report: '+str(stage/'report.json'),flush=True)
    timer_created=False
    try:
        call(['/usr/bin/systemd-run','--unit='+unit,'--on-active=360s','--timer-property=AccuracySec=1s',
            '/usr/bin/python3','-I','-B',stage/'native_network_trial.py','--expected-host',args.expected_host,'--cleanup-stage',stage])
        timer_created=True
        call(['/usr/bin/systemctl','is-active',unit+'.timer']);signal.alarm(240)
        run_trial(stage,state,net,old,report)
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):report['operation_stderr']=(error.stderr or '')[-2000:]
    finally:
        signal.alarm(0)
        try:report['cleanup_errors']=cleanup(stage)
        except Exception as error:report['cleanup_errors']=[type(error).__name__+': '+str(error)]
        if not report['cleanup_errors']:
            if timer_created:
                try:
                    if call(['/usr/bin/systemctl','stop',unit+'.timer'],check=False).returncode:
                        report['cleanup_errors'].append('Independent cleanup timer could not be retired')
                except subprocess.SubprocessError as error:report['cleanup_errors'].append('Timer retirement: '+str(error))
            report.update(original_inventory_preserved=True,zero_running_containers=True,
                          original_filter_and_module_state_restored=True,original_images_preserved=True)
        if report['cleanup_errors']:report['status']='failed-cleanup'
        write(stage/'report.json',report)
    print(json.dumps(report,indent=2));print('Report: '+str(stage/'report.json'))
    return 0 if report['status']=='passed-native-network-trial' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
