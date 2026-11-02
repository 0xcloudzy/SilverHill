#!/usr/bin/python3
"""Bounded real-gVisor egress guard test on a fresh internal Docker bridge."""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREFIX='silverhill-network-pilot-20261102-2'
ROOT=Path('/opt')/PREFIX
STATE=Path('/var/lib')/PREFIX
NETWORK='silverhill-net-pilot2-game'
BRIDGE='sh-netp2'
IMAGE='sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
NAMES=['silverhill-netp2-team1','silverhill-netp2-team2','silverhill-netp2-tripwire']
DOCKER=['/usr/bin/docker']

SERVER='''import select,socket,sys
sockets=[]
for value in sys.argv[1:]:
 udp=value.endswith('u');port=int(value[:-1] if udp else value)
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM if udp else socket.SOCK_STREAM)
 s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',port))
 if not udp:s.listen(8)
 sockets.append(s)
while True:
 for listener in select.select(sockets,[],[],1)[0]:
  if listener.type==socket.SOCK_DGRAM:
   data,address=listener.recvfrom(128);listener.sendto(b'reachable',address)
  else:
   connection,address=listener.accept()
   try:connection.sendall(b'reachable')
   except OSError:pass
   finally:connection.close()
'''


def run(args,check=True,timeout=15):
    return subprocess.run([str(x) for x in args],capture_output=True,text=True,check=check,timeout=timeout)


def firewall_snapshot():
    # An unused IPv6 filter table may be lazily initialized by the first command.
    # Empty builtin ACCEPT chains are equivalent to absence; retain every rule,
    # non-default policy and custom chain while ignoring packet counters/timestamps.
    return {tool:hashlib.sha256('\n'.join(re.sub(r'\[\d+:\d+\]','[counters]',line)
        for line in run(['/usr/sbin/'+tool,'-t','filter']).stdout.splitlines()
        if line and not line.startswith('#') and line not in ['*filter','COMMIT']
        and not re.fullmatch(r':(?:INPUT|FORWARD|OUTPUT) ACCEPT \[\d+:\d+\]',line)).encode()).hexdigest()
            for tool in ['iptables-save','ip6tables-save']}


def module_state():
    paths=list(Path('/proc/sys/net/bridge').glob('bridge-nf-*'))
    return {'loaded':Path('/sys/module/br_netfilter').exists(),
            'settings':{path.name:path.read_text().strip() for path in paths},
            'bridge_settings':{str(path.relative_to('/sys/class/net')):path.read_text().strip()
                for path in Path('/sys/class/net').glob('*/bridge/nf_call_*')}}


def probe(name,ip,port,ipv6=False,udp=False):
    code=f'''import socket,json
connected=False
try:
 s=socket.socket({socket.AF_INET6 if ipv6 else socket.AF_INET},{socket.SOCK_DGRAM if udp else socket.SOCK_STREAM})
 s.settimeout(.7);s.connect(({ip!r},{port}))
 if {udp!r}:
  s.send(b'x');connected=s.recv(16)==b'reachable'
 else:connected=True
 s.close()
except OSError:pass
print(json.dumps({{'connected':connected}}))
'''
    result=run(DOCKER+['exec','--user','1000:1000',name,'python','-c',code],timeout=5)
    return json.loads(result.stdout)['connected']


def main():
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root session required')
    fields=dict(line.split('=',1) for line in Path('/run/systemd/shutdown/scheduled').read_text().splitlines() if '=' in line)
    if fields.get('MODE')!='poweroff' or not 300<=int(fields['USEC'])/1e6-time.time()<=900:
        raise ValueError('Require independent poweroff 5..15 minutes away')
    for path in [ROOT,STATE,Path('/run/silverhill-access')]:
        if path.exists() or path.is_symlink():raise ValueError('Refusing existing fixture paths')
    manifest=json.loads((HERE/'manifest.json').read_text())
    if set(manifest)!={'network_guard.py','team_access.py','run_network_pilot.py'}:raise ValueError('Unexpected bundle')
    for name,digest in manifest.items():
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=digest:raise ValueError('Bundle checksum failed')
    for tool in ['ip','iptables','ip6tables','iptables-save','ip6tables-save','runsc','modprobe','rmmod']:
        if not shutil.which(tool):raise ValueError('Missing prerequisite '+tool)
    if 'runsc' not in json.loads(run(DOCKER+['info','--format','{{json .Runtimes}}']).stdout):
        raise ValueError('No registered gVisor; refusing changes or ordinary runtime fallback')
    if run(DOCKER+['network','inspect',NETWORK],check=False).returncode==0 \
            or run(['ip','link','show',BRIDGE],check=False).returncode==0:
        raise ValueError('Fixture network/bridge exists')
    for name in NAMES:
        if run(DOCKER+['inspect',name],check=False).returncode==0:raise ValueError('Fixture container exists')
    run(DOCKER+['image','inspect',IMAGE])
    original=set(run(DOCKER+['ps','-q','--no-trunc']).stdout.split())
    before=firewall_snapshot();before_module=module_state();owned=[];network_id=None;guard=None;host_server=None
    module_loaded_by_pilot=False
    ROOT.mkdir(mode=0o755);STATE.mkdir(mode=0o700)
    for name in ['network_guard.py','team_access.py']:
        shutil.copyfile(HERE/name,ROOT/name);(ROOT/name).chmod(0o755)
    sys.path.insert(0,str(ROOT))
    import network_guard as net
    import team_access as broker
    policy={'participant_access_enabled':True,'network_guard_required':True,'network_state':str(ROOT/'network-state.json'),
        'network':NETWORK,'teams':{str(team):{'probe':{'game_address':f'10.182.{team}.2','port':8080}}
        for team in (1,2)}}
    (ROOT/'access-policy.json').write_text(json.dumps(policy));(ROOT/'access-policy.json').chmod(0o600)
    (ROOT/'network-spec.json').write_text(json.dumps({'checker_sources':[]}));(ROOT/'network-spec.json').chmod(0o600)
    report=dict(status='running',mode='network-isolation',checks=[],failures=[],cleanup_errors=[],
        started_unix=time.time(),original_running_containers=len(original),scope='single-host neutral gVisor fixtures; no WAN or final multi-host proof')
    def passed(text):report['checks'].append(text);print('PASS: '+text,flush=True)
    def create():
        for index,name in enumerate(NAMES):
            ip=f'10.182.{index+1}.2' if index<2 else '10.182.0.30'
            ports=['8080','18080'] if index<2 else ['5432','4444','2375','8080','5353u']
            # Track before creation so a partially failed start is also scoped for cleanup.
            owned.append(name)
            run(DOCKER+['run','-d','--name',name,'--pull','never','--runtime','runsc','--user','1000:1000',
                '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--network',NETWORK,
                '--ip',ip,'--dns','127.0.0.1','--memory','64m','--cpus','.25','--pids-limit','64',
                '--label','silverhill.kind=network-pilot',IMAGE,'python','-B','-c',SERVER,*ports],timeout=20)
        time.sleep(.5)
        deadline=time.monotonic()+5
        for name,ip in zip(NAMES,['10.182.1.2','10.182.2.2','10.182.0.30']):
            # Host-origin readiness is intentionally permitted for the checker.
            while True:
                try:
                    with socket.create_connection((ip,8080),timeout=.5):break
                except OSError:
                    if time.monotonic()>deadline:raise ValueError('Fixture listener not ready')
                    time.sleep(.1)
    def remove_apps():
        for name in list(owned):
            run(DOCKER+['rm','-f',name]);owned.remove(name)
    targets=[('host management','10.182.0.1',23875),('backend','10.182.0.30',5432),
             ('participant laptop sentinel','10.182.0.30',4444),('Docker API sentinel','10.182.0.30',2375),
             ('undeclared peer port','10.182.2.2',18080),('undeclared destination','10.182.0.30',8080)]
    try:
        if not before_module['loaded']:
            if any(value!='0' for value in before_module['bridge_settings'].values()):
                raise ValueError('Preexisting bridge requests filtering; refusing temporary module activation')
            run(['/usr/sbin/modprobe','br_netfilter']);module_loaded_by_pilot=True
            # Preserve the prior effective no-filtering behavior of all other
            # bridges. Enable only the new private bridge below. No persistent
            # module/sysctl configuration is written.
            for protocol in ['iptables','ip6tables','arptables']:
                Path('/proc/sys/net/bridge',f'bridge-nf-call-{protocol}').write_text('0\n')
        network_id=run(DOCKER+['network','create','--internal','--subnet','10.182.0.0/16','--gateway','10.182.0.1',
            '--opt','com.docker.network.bridge.name='+BRIDGE,'--label','silverhill.kind=guarded-game',NETWORK]).stdout.strip()
        run(['ip','link','set','dev',BRIDGE,'type','bridge','nf_call_iptables','1','nf_call_ip6tables','1'])
        net.bridge_filtering(BRIDGE)
        report['bridge_filtering']={'module_loaded_by_pilot':module_loaded_by_pilot,'per_bridge_ipv4_ipv6':True,
                                   'global_settings_during_test':module_state()['settings']}
        passed('bridge filtering enabled for owned bridge; preexisting global settings preserved or prior no-filtering behavior retained')
        # This host-only sentinel binds the disposable bridge, never a public interface.
        host_code=SERVER.replace("'0.0.0.0'","'10.182.0.1'")
        host_server=subprocess.Popen(['/usr/bin/python3','-c',host_code,'23875'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        create()
        for label,ip,port in targets:
            if not probe(NAMES[0],ip,port):raise ValueError('Baseline sentinel not reachable: '+label)
        if not probe(NAMES[0],'10.182.0.30',5353,udp=True):raise ValueError('Baseline UDP sentinel not reachable')
        passed('all six TCP and one UDP forbidden sentinels reachable before guard; no closed-port false passes')
        remove_apps()
        run(['/usr/bin/python3','-I',ROOT/'network_guard.py','install','--project',ROOT],timeout=45)
        guard=net.Guard.load(ROOT/'network-state.json');guard.verify(policy)
        passed('owned bridge-scoped IPv4/IPv6 guard installed before fixture apps start')
        create()
        for name in NAMES[:2]:
            info=json.loads(run(DOCKER+['inspect',name]).stdout)[0]
            if info['HostConfig']['Runtime']!='runsc' or info['HostConfig']['Dns']!=['127.0.0.1']:
                raise ValueError('Runtime/DNS configuration changed')
        for source,dest in [(0,'10.182.2.2'),(1,'10.182.1.2')]:
            if not probe(NAMES[source],dest,8080):raise ValueError('Intended opponent challenge TCP blocked')
        passed('both gVisor teams can initiate attacks on the declared opponent TCP service')
        for ip in ['10.182.1.2','10.182.2.2']:
            with socket.create_connection((ip,8080),timeout=2) as connection:
                if connection.recv(16)!=b'reachable':raise ValueError('Host checker response blocked')
        passed('host checker connections and service response traffic remain usable')
        for label,ip,port in targets:
            if probe(NAMES[0],ip,port):raise ValueError('Forbidden connection succeeded: '+label)
            passed('compromised-service TCP blocked to '+label+' with live sentinel')
        if probe(NAMES[0],'10.182.0.30',5353,udp=True):raise ValueError('Undeclared UDP connected')
        passed('compromised-service UDP blocked to an independently live sentinel')
        if probe(NAMES[0],'169.254.169.254',80) or probe(NAMES[0],'fd00:ec2::254',80,True):
            raise ValueError('Cloud metadata TCP connected; no HTTP request was sent')
        passed('IPv4/IPv6 metadata TCP attempts fail; no metadata data requested')
        passed('actual service DNS upstream restricted to container loopback; embedded DNS forwarding not dynamically instrumented')
        report['guard_counters']={suffix:net.firewall('iptables','-L',guard.state['prefix']+suffix,'-v','-x','-n').stdout
                                  for suffix in ['F','G','H']}
        rule=net.rules(guard.state)['iptables',guard.state['prefix']+'G'][0]
        net.firewall('iptables','-D',guard.state['prefix']+'G',*rule)
        try:
            try:broker.execute(policy,{},'1','probe','status')
            except ValueError as error:
                if 'rules changed' not in str(error):raise
            else:raise ValueError('Broker accepted incomplete guard')
            passed('actual isolated broker module refuses incomplete firewall before container access')
            remove_apps()
            try:guard.ensure(policy)
            except ValueError as error:
                if 'exists' not in str(error):raise
            else:raise ValueError('Partial firewall state silently overwritten')
            passed('partial guard state refuses automatic repair even on empty network')
        finally:net.firewall('iptables','-I',guard.state['prefix']+'G','1',*rule)
        guard.verify(policy)
        # Simulate loss of volatile chains, without rebooting or touching global policies.
        guard.remove(policy);guard.ensure(policy);guard.verify(policy)
        passed('fully absent owned chains restored before apps; unrelated host policies untouched')
        create()
        if not probe(NAMES[0],'10.182.2.2',8080) or probe(NAMES[0],'10.182.0.30',5432):
            raise ValueError('Recreated fixtures lost allow/deny behavior')
        passed('container recreation and full-chain restoration retain intended allow/deny behavior')
        report['status']='passed'
    except BaseException as error:
        report['status']='failed';report['failures'].append(f'{type(error).__name__}: {error}')
        if isinstance(error,subprocess.CalledProcessError):
            report['operation_error']={'command':list(map(str,error.cmd)),'stdout':error.stdout,'stderr':error.stderr}
        print('PILOT FAILED: '+report['failures'][-1],flush=True)
    finally:
        for name in list(owned):
            try:run(DOCKER+['rm','-f',name]);owned.remove(name)
            except Exception as error:report['cleanup_errors'].append(str(error))
        if host_server:
            host_server.terminate()
            try:host_server.wait(timeout=3)
            except subprocess.TimeoutExpired:host_server.kill();host_server.wait(timeout=3)
        if (ROOT/'network-state.json').exists():
            try:
                if guard is None:guard=net.Guard.load(ROOT/'network-state.json')
                guard.remove(policy)
                state=dict(guard.state,phase='removed');(ROOT/'network-state.json').write_text(json.dumps(state))
            except Exception as error:report['cleanup_errors'].append('Guard retained for review: '+str(error))
        if network_id and not report['cleanup_errors']:
            try:
                current=json.loads(run(DOCKER+['network','inspect',NETWORK]).stdout)[0]
                if current['Id']!=network_id or current.get('Containers'):raise ValueError('Network ownership/consumers changed')
                run(DOCKER+['network','rm',network_id])
            except Exception as error:report['cleanup_errors'].append(str(error))
        if module_loaded_by_pilot:
            try:run(['/usr/sbin/rmmod','br_netfilter'])
            except Exception as error:report['cleanup_errors'].append('Owned temporary module: '+str(error))
        try:
            if module_state()!=before_module:raise ValueError('Bridge filtering module/settings differ from original state')
            if firewall_snapshot()!=before:raise ValueError('Host filter rules differ from original snapshot')
            if not original<=set(run(DOCKER+['ps','-q','--no-trunc']).stdout.split()):raise ValueError('Original container stopped')
            report['host_filter_rules_restored']=True;report['bridge_module_state_restored']=True
            report['original_running_containers_preserved']=True
            passed('cleanup restores original IPv4/IPv6 filter rules and preserves all original running containers')
        except Exception as error:report['cleanup_errors'].append(str(error))
        lockdir=Path('/run/silverhill-access')
        if lockdir.exists():
            try:(lockdir/'operations.lock').unlink();lockdir.rmdir()
            except OSError as error:report['cleanup_errors'].append('Owned operation lock: '+str(error))
        if report['cleanup_errors']:report['status']='failed-cleanup'
        report['finished_unix']=time.time()
        payload=json.dumps(report,indent=2)+'\n';(STATE/'report.json').write_text(payload)
        print('SILVERHILL_REPORT_BEGIN\n'+payload+'SILVERHILL_REPORT_END\nSILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    def interrupted(signum,frame):
        signal.signal(signal.SIGTERM,signal.SIG_IGN);raise InterruptedError('Pilot deadline reached')
    signal.signal(signal.SIGTERM,interrupted)
    try:raise SystemExit(main())
    except Exception as error:print('Pilot refused: '+str(error),file=sys.stderr);raise SystemExit(1)
