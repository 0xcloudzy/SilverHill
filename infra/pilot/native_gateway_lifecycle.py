"""Private lifecycle/relay check. All network objects live in a disposable namespace.

This does not claim Docker guard, SSH authentication, game integration or WAN
acceptance. systemd owns the entire worker process group and its hard lifetime.
"""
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
FILES={'native_gateway_lifecycle.py','native_wireguard_trial.py','participant_gateway.py',
       'network_guard.py','access_relay.py','run_network_pilot.py','native_network_preflight.py'}
PRIOR_SHA='fea6b6e5a4054f39bcc4b940dbb1725c2c75d6c9026d610b4587ecb91e88c5e1'


def digest(raw):return hashlib.sha256(raw).hexdigest()


def trusted(path):
    for part in (path,*path.parents):
        item=part.lstat()
        if stat.S_ISLNK(item.st_mode) or item.st_uid!=0 or item.st_mode&0o022:
            raise ValueError('Untrusted lifecycle path')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def helpers(stage):
    trusted(stage)
    for name in FILES:trusted(stage/name)
    if digest((stage/'native_wireguard_trial.py').read_bytes())!=PRIOR_SHA:
        raise ValueError('Accepted encrypted trial helper differs')
    old=load('gateway_prior',stage/'native_wireguard_trial.py')
    gateway,snapshot=old.helpers(stage)
    return old,gateway,snapshot


def read_state(stage):
    if stage.parent!=ROOT or not re.fullmatch('lifecycle-[0-9a-f]{12}',stage.name):
        raise ValueError('Unexpected lifecycle stage')
    trusted(stage);trusted(stage/'state.json')
    info=(stage/'state.json').lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Linked lifecycle state')
    state=json.loads((stage/'state.json').read_text())
    if state['unit']!='silverhill-gateway-'+stage.name.removeprefix('lifecycle-') \
            or len(state['originals'])!=46 or not all(re.fullmatch('[0-9a-f]{64} (exited|created)',r) for r in state['originals']) \
            or not state['module_plan'] or state['module_plan'][-1]!='wireguard' \
            or len(state['module_plan'])>16 or any(not re.fullmatch('[A-Za-z0-9_]+',m) for m in state['module_plan']):
        raise ValueError('Unexpected lifecycle ownership state')
    if len(set(state['module_plan']))!=len(state['module_plan']):raise ValueError('Duplicate module plan')
    return state


def cleanup(stage):
    """ExecStopPost: worker cgroup has exited; only recorded keys/modules touched."""
    state=read_state(stage);old,_,snapshot=helpers(stage);errors=[]
    # No network deletion runs in this host-side cleanup. The worker's private
    # mount/network namespaces disappear when systemd removes all its processes.
    try:
        if old.inventory()!=state['originals'] or old.images()!=state['images']:
            raise ValueError('Original container/image inventory differs')
        if snapshot.firewall_snapshot()!=state['firewall'] or snapshot.module_state()!=state['bridge']:
            raise ValueError('Host filtering/bridge state differs')
        if json.loads(old.call(['/usr/sbin/ip','-j','link']).stdout)!=state['links'] \
                or old.call(['/usr/sbin/ip','-j','route','show','table','all']).stdout!=state['routes']:
            raise ValueError('Host interface/route state differs')
        if old.call(['/usr/sbin/ip','netns','list']).stdout!=state['named_namespaces']:
            raise ValueError('Host named namespace state differs')
        if old.call(['ss','-H','-lun','sport = :51820']).stdout.strip():
            raise ValueError('Unexpected host UDP listener')
    except Exception as error:errors.append(str(error))
    if not errors:
        try:
            old.retire_modules(dict(module_plan=state['module_plan'],before_modules=state['before_modules']))
            if old.kernel_modules()&set(state['module_plan'])!=set(state['before_modules'])&set(state['module_plan']):
                raise ValueError('Planned module state differs')
        except Exception as error:errors.append('Module retirement: '+str(error))
    # Key hashes, never key contents, are journaled before creation.
    journal=stage/'key-files.json'
    if journal.exists():
        try:
            old.trusted(journal);rows=json.loads(journal.read_text())
            if set(rows)-{'server.wg.conf','c1.wg.conf','c2.wg.conf'}:raise ValueError('Unexpected key path')
            for name,checksum in rows.items():
                path=stage/name
                if not path.exists():continue
                old.trusted(path);item=path.lstat()
                if not stat.S_ISREG(item.st_mode) or item.st_nlink!=1 or digest(path.read_bytes())!=checksum:
                    raise ValueError('Changed private key file; preserve')
                path.unlink()
        except Exception as error:errors.append('Key retirement: '+str(error))
    report=dict(status='cleaned-private-gateway-lifecycle' if not errors else 'failed-cleanup',
        cleanup_errors=errors,original_inventory_preserved=not errors,host_network_state_restored=not errors,
        planned_kernel_module_state_restored=not errors,private_keys_retired=not errors,
        host_network_deletion_attempted=False)
    old.write(stage/'cleanup-report.json',report)
    return report


def service_command(stage):
    token=stage.name.removeprefix('lifecycle-')
    if stage.parent!=ROOT or not re.fullmatch('[0-9a-f]{12}',token):raise ValueError('Unsafe service path')
    return ['/usr/bin/systemd-run','--unit=silverhill-gateway-'+token,'--wait','--pipe',
        '--property=Type=exec','--property=RuntimeMaxSec=180s','--property=TimeoutStopSec=15s',
        '--property=KillMode=control-group','--property=UMask=0077','--property=LimitCORE=0',
        '--property=LimitFSIZE=1048576','--property=MemoryMax=384M','--property=TasksMax=96',
        '--property=ExecStopPost=/usr/bin/python3 -I -B '+str(stage/'native_gateway_lifecycle.py')+' --cleanup-stage '+str(stage),
        '/usr/bin/unshare','--mount','--net','--propagation','private',
        '/usr/bin/python3','-I','-B',str(stage/'native_gateway_lifecycle.py'),'--worker-stage',str(stage)]


class PrivateBridgeWitness:
    """Fixture dependency only. Production Docker guard acceptance stays separate."""
    def __init__(self,old,bridge):self.old=old;self.state=dict(subnet='10.189.0.0/16',bridge=bridge)
    def verify(self,policy):
        row=json.loads(self.old.call(['/usr/sbin/ip','-j','-d','link','show',self.state['bridge']]).stdout)
        if len(row)!=1 or row[0].get('linkinfo',{}).get('info_kind')!='bridge':
            raise ValueError('Private fixture bridge differs')


def verify_stopped(old,stage,namespace,host_link,seconds=3):
    # Namespace references and paired interfaces can be retired asynchronously
    # by the kernel. Wait for actual absence; never turn a still-present device
    # or an unexpected command error into a successful cleanup result.
    deadline=time.monotonic()+seconds
    while True:
        names=old.call(['/usr/sbin/ip','netns','list']).stdout.split()
        result=old.call(['/usr/sbin/ip','-j','link','show',host_link],check=False)
        if not (stage/'gateway-runtime.json').exists() and namespace not in names and result.returncode==1:return
        if result.returncode not in (0,1):raise ValueError('Gateway interface inspection failed')
        if time.monotonic()>=deadline:raise ValueError('Actual gateway stop did not retire its namespace and host veth')
        time.sleep(.05)


def worker(stage):
    old,gateway,_=helpers(stage);state=read_state(stage)
    if any(Path('/proc/self/ns',kind).stat().st_ino==state['host_namespace_ids'][kind] for kind in ('mnt','net')):
        raise ValueError('Refuse network setup outside disposable mount/network namespaces')
    old.call(['/usr/bin/mount','-t','tmpfs','-o','size=1m,mode=755','tmpfs','/run'])
    Path('/run/netns').mkdir()
    old.call(['/usr/sbin/ip','link','set','lo','up'])
    old.call(['/usr/sbin/modprobe','wireguard'])
    token=stage.name.removeprefix('lifecycle-');names={r:'sh-gt-'+token+'-'+r for r in ('under','c1','c2','svc','gw')}
    processes=[];created=[];keys={};gw=None
    report=dict(status='failed',checks=[],failures=[],cleanup_errors=[],
        scope='private actual gateway lifecycle and relay bytes; synthetic services, no authenticated SSH or game',
        actual_ssh_tested=False,actual_platform_tested=False,production_network_guard_tested=False,
        external_participant_device_tested=False,public_ports_opened=False,containers_started=False)
    def passed(message):report['checks'].append(message);print('PASS: '+message,flush=True)
    def ip(role,*args):return old.call(['/usr/sbin/ip','-n',names[role],*args])
    def ns(role,*args,**kw):return old.ns(names[role],*args,**kw)
    def address(role,link,value):ip(role,'addr','add',value,'dev',link)
    def keyfile(name,text):
        keys[name]=digest(text.encode());old.write(stage/'key-files.json',keys)
        fd=os.open(stage/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as out:out.write(text)
        return stage/name
    def start(words,ready):
        log=(stage/('process-'+str(len(processes))+'.stderr')).open('w')
        child=subprocess.Popen(list(map(str,words)),stdout=subprocess.PIPE,stderr=log,text=True,env=old.ENV)
        processes.append((child,dict(pid=child.pid,start_ticks=old.start_ticks(child.pid)),log))
        if not select.select([child.stdout],[],[],4)[0] or child.stdout.readline()!=ready+'\n':
            raise ValueError('Owned lifecycle listener failed; inspect bounded private stderr')
        return child
    def interrupted(signum,frame):raise InterruptedError('Private lifecycle worker interrupted')
    for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):signal.signal(sig,interrupted)
    try:
        old.call(['/usr/sbin/ip','link','add','sh-gt-game','type','bridge'])
        old.call(['/usr/sbin/ip','addr','add','10.189.0.1/16','dev','sh-gt-game'])
        old.call(['/usr/sbin/ip','link','set','sh-gt-game','up'])
        for role in ('under','c1','c2','svc'):
            old.call(['/usr/sbin/ip','netns','add',names[role]]);created.append(role);ip(role,'link','set','lo','up')
        ip('under','link','add','underbr','type','bridge');address('under','underbr','192.0.2.1/24');ip('under','link','set','underbr','up')
        for team in (1,2):
            ns('under','ip','link','add','u'+str(team),'type','veth','peer','name','under','netns',names['c'+str(team)])
            ip('under','link','set','u'+str(team),'master','underbr');ip('under','link','set','u'+str(team),'up')
            ip('c'+str(team),'link','set','under','up');address('c'+str(team),'under',f'192.0.2.{team+10}/24')
        old.call(['/usr/sbin/ip','link','add','gt-svc','type','veth','peer','name','game','netns',names['svc']])
        old.call(['/usr/sbin/ip','link','set','gt-svc','master','sh-gt-game']);old.call(['/usr/sbin/ip','link','set','gt-svc','up'])
        ip('svc','link','set','game','up')
        endpoints=[['10.189.1.2',8080],['10.189.2.2',8080],['10.189.0.10',6666],['10.189.0.11',8080]]
        for value,port in endpoints:address('svc','game',value+'/16')
        private={r:old.call(['wg','genkey']).stdout.strip() for r in ('gw','c1','c2')}
        public={r:old.call(['wg','pubkey'],input=k+'\n').stdout.strip() for r,k in private.items()}
        text='[Interface]\nPrivateKey = '+private['gw']+'\nListenPort = 51820\n'
        for team in (1,2):text+=f'\n[Peer]\nPublicKey = {public["c"+str(team)]}\nAllowedIPs = 10.79.{team}.1/32\n'
        keyfile('server.wg.conf',text)
        config=gateway.layout(old.policy(),'10.189.0.0/16',names['gw'])
        gw=gateway.Gateway(config,stage);runtime=gw.start(old.policy(),PrivateBridgeWitness(old,'sh-gt-game'),transport_namespace=names['under'])
        if runtime['host_udp_transport'] or old.call(['ss','-H','-lun','sport = :51820']).stdout.strip():
            raise ValueError('Private gateway unexpectedly bound the outer host UDP port')
        for team in (1,2):
            role='c'+str(team)
            path=keyfile(role+'.wg.conf','[Interface]\nPrivateKey = '+private[role]+'\n\n[Peer]\nPublicKey = '+public['gw']+'\nEndpoint = 192.0.2.1:51820\nAllowedIPs = 10.189.0.0/16\n')
            ip(role,'link','add','wg0','type','wireguard');ns(role,'wg','setconf','wg0',path)
            address(role,'wg0',f'10.79.{team}.1/32');ip(role,'link','set','wg0','up');ip(role,'route','add','10.189.0.0/16','dev','wg0')
        private.clear()
        start(['/usr/sbin/ip','netns','exec',names['svc'],'/usr/bin/python3','-I','-B','-c',old.SERVER,json.dumps(endpoints)],'ready')
        for team in (1,2):
            for value,port in endpoints:old.positive(names['c'+str(team)],value,port,f'10.189.{team}.254')
        passed('actual gateway startup uses a private encrypted transport and preserves both team source identities')
        echo="import socket; s=socket.socket();s.bind(('127.0.0.1',22222));s.listen(2);print('ready',flush=True);c,_=s.accept();assert c.recv(8)==b'sshprobe';c.sendall(b'VPN_RELAY_OK');c.close();s.close()"
        start(['/usr/bin/python3','-I','-B','-c',echo],'ready')
        path=stage/'relay.sock'
        start(['/usr/bin/python3','-I','-B',stage/'access_relay.py','host','--unix-path',path],'RELAY_READY')
        start(['/usr/sbin/ip','netns','exec',names['gw'],'/usr/bin/python3','-I','-B',stage/'access_relay.py','vpn','--unix-path',path,'--address','10.189.0.254','--port','2222'],'RELAY_READY')
        probe="import socket,os;os.setgroups([]);os.setgid(1000);os.setuid(1000);s=socket.create_connection(('10.189.0.254',2222),2);s.sendall(b'sshprobe');assert s.recv(64)==b'VPN_RELAY_OK';s.close()"
        ns('c1','/usr/bin/python3','-I','-B','-c',probe)
        passed('encrypted peer reaches the real namespace-to-loopback relay; synthetic payload preserved')
        for child,record,log in reversed(processes):old.stop_owned(record)
        gw.stop()
        verify_stopped(old,stage,names['gw'],gateway.HOST_LINK)
        gw=None;passed('actual gateway shutdown removes only its recorded namespace and paired interface')
        report.update(status='passed-private-gateway-lifecycle',production_gateway_lifecycle_tested=True,relay_bytes_tested=True)
    except BaseException as error:
        report['failures'].append(type(error).__name__+': '+str(error))
    finally:
        for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):signal.signal(sig,signal.SIG_IGN)
        for child,record,log in reversed(processes):
            try:old.stop_owned(record);child.wait(timeout=3);log.close()
            except Exception as error:report['cleanup_errors'].append('Owned child: '+str(error))
        if gw is not None and (stage/'gateway-runtime.json').exists():
            try:gw.stop()
            except Exception as error:report['cleanup_errors'].append('Gateway: '+str(error))
        for role in reversed(created):
            try:old.call(['/usr/sbin/ip','netns','delete',names[role]])
            except Exception as error:report['cleanup_errors'].append('Private namespace: '+str(error))
        if report['cleanup_errors']:report['status']='failed-cleanup'
        old.write(stage/'worker-report.json',report)
    return report['status']!='passed-private-gateway-lifecycle'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-stage',type=Path);parser.add_argument('--cleanup-stage',type=Path)
    parser.add_argument('--expected-host');parser.add_argument('--bundle',type=Path);parser.add_argument('--manifest-sha')
    parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root required')
    if args.worker_stage:return worker(args.worker_stage)
    if args.cleanup_stage:return bool(cleanup(args.cleanup_stage)['cleanup_errors'])
    if args.expected_host!='hack0n2025-vm' or socket.gethostname()!=args.expected_host or platform.machine() not in ('arm64','aarch64'):
        raise ValueError('Require the reviewed ARM host')
    raw=(args.bundle/'manifest.json').read_bytes()
    if digest(raw)!=args.manifest_sha:raise ValueError('Manifest differs')
    manifest=json.loads(raw)
    if set(manifest)!=FILES:raise ValueError('Unexpected bundle')
    files={}
    for name,checksum in manifest.items():
        path=args.bundle/name;info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>128*1024:raise ValueError('Unsafe input')
        files[name]=path.read_bytes()
        if digest(files[name])!=checksum:raise ValueError('Input differs: '+name)
    # Execute the reviewed bytes from a new root-private copy, never reopen
    # Python inputs from the user's writable transfer directory after checking.
    trusted(ROOT);stage=ROOT/('lifecycle-'+secrets.token_hex(6));stage.mkdir(mode=0o700)
    for name,value in files.items():(stage/name).write_bytes(value)
    pre=load('lifecycle_preflight',stage/'native_network_preflight.py');inspection={};pre.collect(inspection)
    if inspection['existing_namespace_count']!=0:raise ValueError('Review existing named namespaces first')
    old,_,snapshot=helpers(stage);modules=old.module_plan()
    for command in ('/usr/bin/unshare','/usr/bin/mount'):
        old.trusted(Path(command).resolve(strict=True))
    if old.call(['ss','-H','-lun','sport = :51820']).stdout.strip():raise ValueError('Host UDP port is already in use')
    print('Preflight passed: 46 stopped originals, installed tools/modules and zero public UDP listeners.',flush=True)
    if not args.apply:return 0
    state=dict(unit='silverhill-gateway-'+stage.name.removeprefix('lifecycle-'),originals=old.inventory(),images=old.images(),
        firewall=snapshot.firewall_snapshot(),bridge=snapshot.module_state(),before_modules=sorted(old.kernel_modules()),module_plan=modules,
        host_namespace_ids={kind:Path('/proc/self/ns',kind).stat().st_ino for kind in ('net','mnt')},
        links=json.loads(old.call(['/usr/sbin/ip','-j','link']).stdout),
        routes=old.call(['/usr/sbin/ip','-j','route','show','table','all']).stdout,
        named_namespaces=old.call(['/usr/sbin/ip','netns','list']).stdout)
    old.write(stage/'state.json',state)
    print('Private report: '+str(stage/'report.json'),flush=True)
    # The unit's RuntimeMaxSec and cgroup cleanup remain active if this terminal
    # closes. ExecStopPost runs after all worker descendants have been retired.
    result=subprocess.run(service_command(stage),capture_output=True,text=True,timeout=235,env=old.ENV)
    report=json.loads((stage/'worker-report.json').read_text()) if (stage/'worker-report.json').exists() else dict(status='failed',checks=[],failures=['Worker produced no final report'])
    final=json.loads((stage/'cleanup-report.json').read_text()) if (stage/'cleanup-report.json').exists() else dict(cleanup_errors=['Missing independent cleanup report'])
    report['cleanup_errors']=report.get('cleanup_errors',[])+final['cleanup_errors']
    report.update({k:v for k,v in final.items() if k not in ('status','cleanup_errors')})
    report.update(worker_hard_deadline_seconds=180,worker_group_memory_limit_mib=384,fixture_only=True,
        actual_ssh_tested=False,actual_platform_tested=False,external_participant_device_tested=False)
    if result.returncode or report['cleanup_errors']:report['status']='failed-cleanup' if report['cleanup_errors'] else 'failed'
    old.write(stage/'service.stderr.txt',dict(stderr=result.stderr[-4000:]))
    old.write(stage/'report.json',report)
    print(json.dumps(report,indent=2));print('Report: '+str(stage/'report.json'))
    return report['status']!='passed-private-gateway-lifecycle'


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except Exception as error:
        print('STOPPED: '+type(error).__name__+': '+str(error),file=sys.stderr);raise SystemExit(1)
