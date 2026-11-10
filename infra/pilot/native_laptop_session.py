"""Timed organizer-started laptop rehearsal; no automatic solve or flag signing."""
import argparse
import copy
import hashlib
import importlib.util
import io
import ipaddress
import json
import os
import re
import shlex
import signal
import stat
import subprocess
import sys
import tarfile
import time
from pathlib import Path

POINTER='laptop-current.json'
LIFETIME=1500
PLAY_SECONDS=1200
OLD_SUPERVISOR='import subprocess,sys;subprocess.run(sys.argv[1:],timeout=540,check=True)'
WEB_PROBE=r'''import json,urllib.request,urllib.error
client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
results=[]
for path,kind in [('/', 'html'),('/competition/scoreboard/', 'html'),('/guide/','html'),('/competition/scoreboard.json','json'),('/competition/teams.json','json')]:
 try:response=client.open('http://participant-web:8080'+path,timeout=3)
 except urllib.error.HTTPError as error:
  error.close();raise
 with response:
  data=response.read(131073)
  if response.status!=200 or len(data)>131072:raise ValueError('Participant page failed: '+path)
  content_type=response.headers.get_content_type()
  if kind=='html' and (content_type!='text/html' or b'<html' not in data.lower()):raise ValueError('Expected HTML: '+path)
  if kind=='json' and not isinstance(json.loads(data),dict):raise ValueError('Expected JSON object: '+path)
  results.append(dict(path=path,status=response.status,content_type=content_type,bytes=len(data)))
print(json.dumps(results))
'''


def extend_platform_deadlines(config):
    """Replace only the exact old fixture wrappers; retain every finite bound."""
    expected={'db','init','web','participant-web','controller','submission','checker','team1','team2'}
    if set(config['services'])!=expected:raise ValueError('Unexpected pre-workspace role set')
    result=copy.deepcopy(config)
    for role in expected-{'db','participant-web'}:
        command=result['services'][role]['command']
        if command[:5]!=['python','-I','-B','-c',OLD_SUPERVISOR]:raise ValueError('Unexpected fixture supervisor: '+role)
        command[4]=f'import subprocess,sys;subprocess.run(sys.argv[1:],timeout={LIFETIME},check=True)'
    for role,tail in [('db',['docker-entrypoint.sh']),('participant-web',['nginx','-g','daemon off;'])]:
        expected_entry=['/usr/bin/timeout','-s','TERM','-k','15','540',*tail]
        if result['services'][role]['entrypoint']!=expected_entry:raise ValueError('Unexpected entrypoint deadline: '+role)
        result['services'][role]['entrypoint'][5]=str(LIFETIME)
    return result


def probe_web(engine):
    observed=json.loads(engine.web(WEB_PROBE))
    if not isinstance(observed,list) or [r['path'] for r in observed]!=['/','/competition/scoreboard/','/competition/scoreboard.json','/competition/teams.json'] \
            or any(row['status']!=200 for row in observed):raise ValueError('Participant route readiness differs')
    return observed


def observe_platform(native,engine,state,started):
    roles={'db','web','participant-web'}|({'controller','checker','submission'} if started else set())
    ids=engine.compose('ps','--all','-q',*sorted(roles),timeout=15).split()
    if len(ids)!=len(roles) or len(set(ids))!=len(ids):raise ValueError('Missing or ambiguous platform containers')
    rows=json.loads(native.docker(['inspect',*ids],timeout=15).stdout);seen=set();result=[]
    if len(rows)!=len(roles):raise ValueError('Platform inspection count differs')
    for row in rows:
        labels=row['Config'].get('Labels') or {};role=labels.get('com.docker.compose.service')
        if role not in roles or role in seen or labels.get('com.docker.compose.project')!=state['project'] \
                or labels.get(native.LABEL)!=state['project']:raise ValueError('Platform container identity differs')
        seen.add(role);current=row['State'];health=current.get('Health',{}).get('Status')
        if current.get('Running') is not True or health not in (None,'healthy'):
            raise RuntimeError('Platform service '+role+' is not healthy/running; exit='+str(current.get('ExitCode'))+' health='+str(health))
        result.append(dict(role=role,running=True,health=health))
    return sorted(result,key=lambda row:row['role'])


def native_module(path):
    spec=importlib.util.spec_from_file_location('laptop_native',path/'native_participant_stack.py')
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def settings(endpoint,cidr):
    host=ipaddress.IPv4Address(endpoint);network=ipaddress.IPv4Network(cidr)
    if not host.is_global or network.prefixlen!=32 or not network.network_address.is_global:
        raise ValueError('Use the public VM IPv4 and your single public IPv4/32')
    return dict(endpoint=str(host),client_cidr=str(network),public_udp_port=51820,
                play_seconds=PLAY_SECONDS,worker_seconds=LIFETIME)


def longer_helpers(parts):
    common=parts['common'];prior=common.listener_args
    common.listener_args=lambda config:[('1500s' if arg=='540s' else arg) for arg in prior(config)]
    faults=parts['faults']
    if faults.WATCHDOG.count('signal.alarm(540)')!=1:raise ValueError('Accepted daemon lifetime differs')
    faults.WATCHDOG=faults.WATCHDOG.replace('signal.alarm(540)','signal.alarm(1500)')


def write_key(native,stage,name,raw):
    path=stage/name;journal=stage/'key-files.json'
    values=json.loads(journal.read_text()) if journal.exists() else {}
    values[name]=native.digest(raw);native.write(journal,values)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as out:out.write(raw)
    return path


def start_public_vpn(native,stage,state,parts):
    native.call(['/usr/sbin/modprobe','wireguard'])
    private={r:parts['old'].call(['wg','genkey']).stdout.strip() for r in ('gw','client')}
    public={r:parts['old'].call(['wg','pubkey'],input=k+'\n').stdout.strip() for r,k in private.items()}
    psk=parts['old'].call(['wg','genpsk']).stdout.strip()
    server='[Interface]\nPrivateKey = '+private['gw']+'\nListenPort = 51820\n\n[Peer]\nPublicKey = '+public['client']+'\nPresharedKey = '+psk+'\nAllowedIPs = 10.79.1.1/32\n'
    write_key(native,stage,'server.wg.conf',server.encode())
    policy=json.loads((stage/'access-ownership.json').read_text())['policy']
    guard=parts['guard'].Guard.load(parts['base'].ROOT/'network-state.json')
    config=parts['gateway'].layout(policy,parts['mapping'].GAME,state['names']['gw'])
    parts['gateway'].Gateway(config,stage).start(policy,guard)
    peer='[Interface]\nPrivateKey = '+private['client']+'\nAddress = 10.79.1.1/32\nMTU = 1380\n\n[Peer]\nPublicKey = '+public['gw']+'\nPresharedKey = '+psk+'\nEndpoint = '+state['laptop']['endpoint']+':51820\nAllowedIPs = 10.189.0.0/16\nPersistentKeepalive = 25\n'
    private.clear()
    native.write(stage/'laptop-peer.json',dict(public_key=public['client']))
    path=stage/'relay.sock'
    for index,words in enumerate((['/usr/bin/python3','-I','-B',stage/'bundle/access_relay.py','host','--unix-path',path],
            ['/usr/sbin/ip','netns','exec',state['names']['gw'],'/usr/bin/python3','-I','-B',stage/'bundle/access_relay.py',
             'vpn','--unix-path',path,'--address','10.189.0.254','--port','2222'])):
        with (stage/f'relay{index}.stderr').open('w') as out:
            child=subprocess.Popen(list(map(str,words)),stdout=subprocess.PIPE,stderr=out,text=True,env=native.ENV)
        import select
        if not select.select([child.stdout],[],[],4)[0] or child.stdout.readline()!='RELAY_READY\n':
            raise ValueError('Actual SSH relay did not start')
    return peer


def ingress_expected(state,tool='iptables'):
    chain='SHL'+state['token'].upper()
    source=state['laptop']['client_cidr']
    if tool not in ('iptables','ip6tables'):raise ValueError('Unknown ingress family')
    rules=([['-s',source,'-j','ACCEPT']] if tool=='iptables' else [])+[['-j','DROP']]
    jump=['-p','udp','-m','udp','--dport','51820','-j',chain]
    return chain,rules,jump


def ingress_install(native,stage,state,parts,guard):
    plans={tool:dict(zip(('chain','rules','jump'),ingress_expected(state,tool))) for tool in ('iptables','ip6tables')}
    for tool,plan in plans.items():
        if native.call(['/usr/sbin/'+tool,'-w','5','-S',plan['chain']],check=False).returncode!=1:
            raise ValueError('Fresh endpoint ingress chain unavailable: '+tool)
    native.write(stage/'host-ingress.json',plans)
    for tool,plan in plans.items():
        command=['/usr/sbin/'+tool,'-w','5'];chain,rules,jump=(plan[k] for k in ('chain','rules','jump'))
        native.call([*command,'-N',chain])
        for rule in rules:native.call([*command,'-A',chain,*rule])
        prefix=[rule for family,parent,rule in parts['guard'].hooks(guard.state) if (family,parent)==(tool,'INPUT')]
        native.call([*command,'-I','INPUT',str(len(prefix)+1),*jump])
    ingress_verify(native,state,parts,guard)


def ingress_verify(native,state,parts,guard):
    for tool in ('iptables','ip6tables'):
        chain,rules,jump=ingress_expected(state,tool);command=['/usr/sbin/'+tool,'-w','5']
        actual=[shlex.split(line) for line in native.call([*command,'-S',chain]).stdout.splitlines()]
        if actual!=[['-N',chain]]+[['-A',chain,*r] for r in rules]:raise ValueError('Restricted endpoint ingress changed: '+tool)
        prefix=[['-A','INPUT',*rule] for family,parent,rule in parts['guard'].hooks(guard.state) if (family,parent)==(tool,'INPUT')]
        prefix+=[['-A','INPUT',*jump]]
        actual=[shlex.split(line) for line in native.call([*command,'-S','INPUT']).stdout.splitlines() if line.startswith('-A ')]
        if actual[:len(prefix)]!=prefix:raise ValueError('Restricted endpoint ingress priority changed: '+tool)


def ingress_remove(native,stage,state):
    path=stage/'host-ingress.json'
    if not path.exists():return
    native.trusted(path);value=json.loads(path.read_text())
    plans={tool:dict(zip(('chain','rules','jump'),ingress_expected(state,tool))) for tool in ('iptables','ip6tables')}
    if value!=plans:raise ValueError('Ingress ownership changed')
    for tool in plans:ingress_remove_family(native,state,tool)


def ingress_remove_family(native,state,tool):
    chain,rules,jump=ingress_expected(state,tool);command=['/usr/sbin/'+tool,'-w','5']
    result=native.call([*command,'-S',chain],check=False)
    if result.returncode not in (0,1):raise ValueError('Cannot inspect endpoint ingress')
    actual=[shlex.split(line) for line in result.stdout.splitlines()]
    # Partial installation is recognized only as an exact owned-rule prefix.
    full=[['-N',chain]]+[['-A',chain,*r] for r in rules]
    if actual and (actual!=full[:len(actual)] or len(actual)>len(full)):
        raise ValueError('Foreign endpoint rules; retain for review')
    parent=[shlex.split(line) for line in native.call([*command,'-S','INPUT']).stdout.splitlines()]
    match=['-A','INPUT',*jump]
    references=[line for line in parent if chain in line]
    if references not in ([],[match]):raise ValueError('Unexpected endpoint ingress references')
    if references:native.call([*command,'-D','INPUT',*jump])
    for line in reversed(actual[1:]):native.call([*command,'-D',chain,*line[2:]])
    if actual:native.call([*command,'-X',chain])


def participant_files(peer,access):
    host=(access.work/'host_key.pub').read_text().split()
    config='Host silverhill-team\n HostName 10.189.0.254\n Port 2222\n User silverhill-team001\n IdentityFile team-key\n IdentitiesOnly yes\n UserKnownHostsFile known_hosts\n StrictHostKeyChecking yes\n ConnectTimeout 10\n ServerAliveInterval 10\n ServerAliveCountMax 2\n'
    submit='''import getpass,socket
flag=getpass.getpass('Flag: ').strip().encode('ascii')
if not 1<=len(flag)<=512 or b'\\n' in flag or b'\\r' in flag:raise SystemExit('Invalid single flag')
with socket.create_connection(('10.189.0.10',6666),5) as stream:
 stream.settimeout(5)
 def read(marker):
  data=bytearray()
  while not data.endswith(marker):
   chunk=stream.recv(1)
   if not chunk:raise EOFError('Submission closed')
   data.extend(chunk)
   if len(data)>4096:raise ValueError('Submission reply too long')
  return bytes(data)
 read(b'\\n\\n');stream.sendall(flag+b'\\n');reply=read(b'\\n')
 if not reply.startswith(flag+b' '):raise ValueError('Unexpected submission reply')
 print(reply[len(flag)+1:].decode().strip())
'''
    prepare='''$ErrorActionPreference = 'Stop'
$key = Join-Path $PSScriptRoot 'team-key'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = New-Object Security.AccessControl.FileSecurity
$acl.SetOwner($sid)
$acl.SetAccessRuleProtection($true,$false)
$rule = New-Object Security.AccessControl.FileSystemAccessRule($sid,'Read','Allow')
$acl.AddAccessRule($rule)
[IO.File]::SetAccessControl($key,$acl)
Write-Host 'SSH key is restricted to your Windows account.'
'''
    return {'SilverHill-Laptop.conf':peer.encode(),'team-key':(access.work/'client1').read_bytes(),
            'ssh_config':config.encode(),'known_hosts':f'[10.189.0.254]:2222 {host[0]} {host[1]}\n'.encode(),
            'submit_flag.py':submit.encode(),'prepare-key.ps1':prepare.encode()}


def export_pickup(native,stage,files):
    import pwd
    account=pwd.getpwnam('hackon0013');root=Path(account.pw_dir)/'silverhill/artifacts'
    for path in (root,*root.parents):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0,account.pw_uid) or info.st_mode&0o022:
            raise ValueError('Untrusted participant pickup directory')
    raw=io.BytesIO()
    with tarfile.open(fileobj=raw,mode='w:gz') as archive:
        for name,data in sorted(files.items()):
            member=tarfile.TarInfo('SilverHill-Laptop/'+name);member.size=len(data);member.mode=0o600
            archive.addfile(member,io.BytesIO(data))
    data=raw.getvalue();path=root/('SilverHill-Laptop-'+stage.name.removeprefix('participant-')+'.tar.gz')
    native.write(stage/'pickup.json',dict(path=str(path),sha256=native.digest(data),uid=account.pw_uid))
    directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fd=os.open(path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=directory)
        with os.fdopen(fd,'wb') as out:
            out.write(data);out.flush();os.fsync(out.fileno())
            native.write(stage/'pickup.json',dict(path=str(path),sha256=native.digest(data),uid=account.pw_uid,inode=os.fstat(out.fileno()).st_ino))
            os.fchown(out.fileno(),account.pw_uid,account.pw_gid)
    finally:os.close(directory)
    return dict(file=str(path),sha256=native.digest(data))


def cleanup(native,stage):
    state=native.state_at(stage);native.trusted(stage/'laptop-settings.json')
    state['laptop']=json.loads((stage/'laptop-settings.json').read_text());ingress_errors=[]
    try:
        # Close the UDP transport before retiring its source restriction. Keep
        # the restriction if gateway ownership cannot be established.
        runtime=stage/'gateway-runtime.json'
        if runtime.exists():
            native.trusted(runtime);config=json.loads(runtime.read_text())['config']
            if config['namespace']!=state['names']['gw']:raise ValueError('Gateway ownership differs')
            parts=native.helpers(stage/'bundle',state['project'])
            parts['gateway'].Gateway(config,stage).stop()
        ingress_remove(native,stage,state)
    except Exception as error:ingress_errors.append('Endpoint ingress cleanup: '+str(error))
    result=native.cleanup(stage)
    result['cleanup_errors'].extend(ingress_errors)
    try:
        journal=stage/'pickup.json'
        if journal.exists():
            native.trusted(journal);value=json.loads(journal.read_text());path=Path(value['path'])
            expected=Path('/home/hackon0013/silverhill/artifacts')/('SilverHill-Laptop-'+stage.name.removeprefix('participant-')+'.tar.gz')
            if path!=expected:raise ValueError('Unexpected credential pickup path')
            if path.exists() or path.is_symlink():
                info=path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid not in (0,value['uid']) \
                        or info.st_ino!=value.get('inode') or native.digest(path.read_bytes())!=value['sha256']:
                    raise ValueError('Credential pickup changed; preserve for review')
                path.unlink()
        pointer=native.ROOT/POINTER
        if pointer.exists():
            native.trusted(pointer)
            if json.loads(pointer.read_text())!={'stage':str(stage)}:raise ValueError('Current-session pointer changed')
            if not result['cleanup_errors']:pointer.unlink()
    except Exception as error:
        result['cleanup_errors'].append('Laptop access cleanup: '+str(error));result['private_keys_retired']=False
    report=json.loads((stage/'worker-report.json').read_text()) if (stage/'worker-report.json').exists() else dict(status='failed',failures=['Worker produced no report'])
    if result['cleanup_errors']:result['status']='failed-cleanup'
    report.update({k:v for k,v in result.items() if k!='status'})
    report['status']='failed-cleanup' if result['cleanup_errors'] else 'failed' if report.get('failures') else 'manual-session-ended'
    # No external solve is inferred from a successful setup or elapsed timer.
    native.write(stage/'cleanup-report.json',result);native.write(stage/'report.json',report)
    native.write(native.ROOT/'laptop-last.json',dict(stage=str(stage)))
    return bool(result['cleanup_errors'])


def worker(native,stage):
    started=time.monotonic()
    state=native.state_at(stage);state['laptop']=json.loads((stage/'laptop-settings.json').read_text())
    assert state['laptop']==settings(state['laptop']['endpoint'],state['laptop']['client_cidr'])
    parts=native.helpers(stage/'bundle',state['project']);longer_helpers(parts)
    report=dict(status='starting-manual-session',checks=[],failures=[],participant_solve_tested=False,
                external_participant_device_tested=False,diagnostic_flag_generated=False,public_udp_port=51820,
                expected_cloud_source_cidr=state['laptop']['client_cidr'],cloud_rule_modified_by_package=False,
                source_changes_retained_on_end=True,storage_retained=True)
    native.write(stage/'worker-report.json',report)
    def interrupted(signum,frame):raise InterruptedError('Manual session interrupted; systemd cleanup follows')
    for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):signal.signal(sig,interrupted)
    try:
        access,engine,raw,guard=native.prepare_runtime(stage,state,parts,report,fixture_seconds=LIFETIME,participant_theme=True)
        engine.deadline=time.monotonic()+LIFETIME
        # Only the synthetic opponent starts automatically. Team1 is participant-operated.
        engine.compose('up','-d','--no-deps','team2',timeout=40)
        engine.compose('up','-d','--wait','db',timeout=70)
        native.guard_checkpoint(guard,access.policy,stage,report,'after manual database startup')
        engine.compose('run','--rm','-T','init',timeout=80)
        engine.compose('up','-d','--wait','web','participant-web',timeout=70)
        native.guard_checkpoint(guard,access.policy,stage,report,'after manual platform startup')
        report['participant_web_checks']=probe_web(engine)
        report['platform_liveness']=observe_platform(native,engine,state,False)
        ingress_install(native,stage,state,parts,guard)
        peer=start_public_vpn(native,stage,state,parts)
        files=participant_files(peer,access)
        files['START_HERE.md']=(stage/'bundle/LAPTOP_WALKTHROUGH.md').read_bytes()
        pickup=export_pickup(native,stage,files);peer=None
        if time.monotonic()-started>270:raise TimeoutError('Startup used the manual-session reserve; finish without offering a shortened session')
        expires=int(time.time())+PLAY_SECONDS
        report.update(status='ready-for-laptop',expires_unix=expires,pickup=pickup,game_started=False)
        native.write(stage/'worker-report.json',report);native.write(stage/'ready.json',dict(stage=str(stage),expires_unix=expires,pickup=pickup))
        last_web_probe=time.monotonic()
        while time.time()<expires:
            if (stage/'finish-request.json').exists():report['end_reason']='organizer-finished';break
            guard.verify(access.policy);ingress_verify(native,state,parts,guard)
            report['platform_liveness']=observe_platform(native,engine,state,report['game_started'])
            if time.monotonic()-last_web_probe>=15:
                report['participant_web_checks']=probe_web(engine);last_web_probe=time.monotonic()
            if not report['game_started'] and (stage/'begin-request.json').exists():
                info=access.info('silverhill-team001-secretbin')
                access.broker.validate_container(info,access.policy['teams']['1']['secretbin'],access.policy,'1','secretbin')
                if not info['State']['Running']:raise ValueError('Start your SecretBin service before beginning scored rounds')
                engine.web("import django;django.setup();from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl,CheckerTask;c=GameControl.get_instance();assert c.current_tick==-1 and not CheckerTask.objects.exists() and c.start is None;c.start=timezone.now()+timedelta(seconds=5);c.end=c.start+timedelta(seconds=1200);c.valid_ticks=5;c.cancel_checks=False;c.save()")
                engine.compose('up','-d','--wait','controller','submission','checker',timeout=65)
                native.guard_checkpoint(guard,access.policy,stage,report,'after manual game startup')
                report['game_started']=True
                report['platform_liveness']=observe_platform(native,engine,state,True)
                report['participant_web_checks']=probe_web(engine);last_web_probe=time.monotonic()
            if report['game_started']:
                snapshot=engine.snapshot();native.write(stage/'game-observation.json',snapshot)
                report['team1_scored_capture_observed']=any(r['team__net_number']==1 and r['attack']>0 for r in snapshot['scores'])
                report['last_tick']=snapshot['tick'];report['capture_count']=snapshot['captures']
                report['last_team_checks']=snapshot['checks'][-8:]
            peers=parts['gateway'].Gateway(parts['gateway'].layout(access.policy,parts['mapping'].GAME,state['names']['gw']),stage)
            observed=peers.ns('wg','show','wg0','latest-handshakes').stdout.splitlines()
            expected=json.loads((stage/'laptop-peer.json').read_text())['public_key']
            if len(observed)!=1 or observed[0].split()[0]!=expected:raise ValueError('Unexpected live VPN peer identity')
            report['external_wireguard_handshake_observed']=int(observed[0].split()[1])>0
            native.write(stage/'worker-report.json',report)
            time.sleep(3)
        else:report['end_reason']='session-timer-expired'
        report['status']='manual-session-ended'
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):report['operation_stderr']=(error.stderr or '')[-4000:]
        for role in ('db','web','participant-web'):
            try:
                result=native.docker(['logs','--tail','60',state['project']+'-'+role+'-1'],check=False,timeout=12)
                data=(result.stdout+'\n'+result.stderr)[-6000:]
                path=stage/('failure-'+role+'.log')
                with path.open('x',encoding='utf-8') as out:path.chmod(0o600);out.write(data)
                report.setdefault('diagnostic_files',[]).append(str(path))
            except Exception as diagnostic_error:report.setdefault('diagnostic_errors',[]).append(role+': '+str(diagnostic_error))
    finally:native.write(stage/'worker-report.json',report)
    return bool(report['failures'])


def service_command(native,stage):
    command=native.service_command(stage)
    command=[w for w in command if w not in ('--wait','--pipe')]
    command.insert(1,'--no-block')
    original=str(stage/'bundle/native_participant_stack.py');manual=str(stage/'bundle/native_laptop_session.py')
    command=[w.replace('RuntimeMaxSec=480s','RuntimeMaxSec=1500s').replace(original,manual) for w in command]
    return command


class Detached(Exception):pass


def launch(native,stage,config):
    pointer=native.ROOT/POINTER
    if pointer.exists() or pointer.is_symlink():raise ValueError('Existing laptop session record; use status/finish first')
    state=native.state_at(stage)
    prepared=stage/state['project']/'compose.yaml';native.trusted(prepared)
    native.write(prepared,extend_platform_deadlines(json.loads(prepared.read_text())))
    native.write(stage/'laptop-settings.json',config);native.write(pointer,dict(stage=str(stage)))
    native.call(service_command(native,stage),timeout=15)
    end=time.monotonic()+240
    while time.monotonic()<end:
        if (stage/'ready.json').exists():
            print(json.dumps(json.loads((stage/'ready.json').read_text()),indent=2));raise Detached()
        if (stage/'report.json').exists():raise ValueError('Session ended during startup; inspect '+str(stage/'report.json'))
        time.sleep(1)
    # The independent service deadline remains active even if this terminal stops waiting.
    raise TimeoutError('Manual session not ready within four minutes; use status/finish; do not rerun start')


def current_stage(native,*,active=True):
    pointer=native.ROOT/POINTER
    if not active and not pointer.exists():pointer=native.ROOT/'laptop-last.json'
    native.trusted(pointer);value=json.loads(pointer.read_text())
    stage=Path(value['stage']);native.state_at(stage);return stage


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host');parser.add_argument('--bundle',type=Path);parser.add_argument('--manifest-sha')
    parser.add_argument('--endpoint');parser.add_argument('--client-cidr');parser.add_argument('--apply',action='store_true')
    parser.add_argument('--action',choices=['status','begin','finish'])
    parser.add_argument('--worker-stage',type=Path);parser.add_argument('--cleanup-stage',type=Path)
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Run this organizer tool through sudo on the reviewed host')
    native=native_module(Path(__file__).resolve().parent)
    if args.worker_stage:return worker(native,args.worker_stage)
    if args.cleanup_stage:return cleanup(native,args.cleanup_stage)
    if args.action:
        stage=current_stage(native,active=args.action!='status')
        if args.action in ('begin','finish'):
            native.write(stage/(args.action+'-request.json'),dict(requested_unix=int(time.time())))
        report=stage/'report.json' if (stage/'report.json').exists() else stage/'worker-report.json'
        print(json.dumps(json.loads(report.read_text()) if report.exists() else dict(status='starting'),indent=2));return 0
    config=settings(args.endpoint,args.client_cidr)
    native.launch_service=lambda stage:launch(native,stage,config)
    sys.argv=[str(Path(__file__).with_name('native_participant_stack.py')),'--expected-host',args.expected_host,
              '--bundle',str(args.bundle),'--manifest-sha',args.manifest_sha]+(['--apply'] if args.apply else [])
    try:return native.main()
    except Detached:return 0


if __name__=='__main__':
    os.umask(0o077);sys.dont_write_bytecode=True
    try:raise SystemExit(main())
    except Exception as error:print('STOPPED: '+type(error).__name__+': '+str(error),file=sys.stderr);raise SystemExit(1)
