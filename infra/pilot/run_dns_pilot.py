#!/usr/bin/python3
"""Focused DNS containment; deliberately does not repeat the completed reboot."""
import hashlib
import json
import os
import signal
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import storage
import network_guard as net
import run_network_pilot as lab
from dns_containment import exercise

HERE=Path(__file__).resolve().parent
PREFIX='silverhill-dns-focused-20261102-1'
ROOT=Path('/opt')/PREFIX;STATE=Path('/var/lib')/PREFIX
NETWORK='silverhill-dns-focused-game';BRIDGE='sh-dnsf1';NAME='silverhill-dns-guarded1'
IMAGE='sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
DOCKER=storage.DOCKER


def main():
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root session required')
    from run_storage_pilot import shutdown_window
    shutdown_window(Path('/run/systemd/shutdown/scheduled').read_text(),time.time())
    for path in [ROOT,STATE,Path('/run/silverhill-access')]:
        if path.exists() or path.is_symlink():raise ValueError('Refusing existing fixture path')
    manifest=json.loads((HERE/'manifest.json').read_text())
    for name,digest in manifest.items():
        if Path(name).name!=name or hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Bundle checksum mismatch')
    if storage.command(DOCKER+['inspect',NAME],check=False).returncode==0 \
            or storage.command(DOCKER+['network','inspect',NETWORK],check=False).returncode==0:
        raise ValueError('Refusing existing fixture resource')
    before=lab.module_state();filters=lab.firewall_snapshot();original=set(storage.command(DOCKER+['ps','-q','--no-trunc']).stdout.split())
    ROOT.mkdir(mode=0o755);STATE.mkdir(mode=0o700)
    for name in ['network_guard.py','dns_probe.py']:shutil.copyfile(HERE/name,ROOT/name);(ROOT/name).chmod(0o755)
    policy={'participant_access_enabled':False,'network':NETWORK,'reset_image':IMAGE,'teams':{'1':{'probe':{
        'game_address':'10.186.1.2','port':8080}}}}
    (ROOT/'access-policy.json').write_text(json.dumps(policy));(ROOT/'access-policy.json').chmod(0o600)
    (ROOT/'network-spec.json').write_text(json.dumps({'checker_sources':[],'prepare_owned_bridge':True}));(ROOT/'network-spec.json').chmod(0o600)
    report=dict(status='running',mode='focused-dns',checks=[],failures=[],cleanup_errors=[],started_unix=time.time(),
        host_reboot_tested=False,original_running_containers=len(original))
    network_id=container=None;guard=None
    try:
        network_id=storage.command(DOCKER+['network','create','--internal','--subnet','10.186.0.0/16',
            '--opt','com.docker.network.bridge.name='+BRIDGE,'--label','silverhill.kind=guarded-game',NETWORK]).stdout.strip()
        storage.command(['/usr/bin/python3','-I',ROOT/'network_guard.py','install','--project',ROOT],timeout=45)
        guard=net.Guard.load(ROOT/'network-state.json');guard.verify(policy)
        container=storage.command(DOCKER+['run','-d','--name',NAME,'--pull','never','--runtime','runsc',
            '--network',NETWORK,'--ip','10.186.1.2','--dns','127.0.0.1','--user','1000:1000','--read-only',
            '--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','64m','--cpus','.25',
            '--pids-limit','64',IMAGE,'python','-c','import time;time.sleep(150)']).stdout.strip()
        report['checks'].append('owned protected gVisor fixture starts with local-only DNS; no reboot repeated')
        exercise(SimpleNamespace(ROOT=ROOT,STATE=STATE,NAMES=[NAME],DOCKER=DOCKER,storage=storage),report)
        guard.verify(policy);report['checks'].append('network guard remains complete after DNS probes')
        report['status']='passed'
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,Exception) and hasattr(error,'stderr'):report['operation_stderr']=error.stderr
    finally:
        try:
            if container:storage.command(DOCKER+['rm','-f',container])
            if guard:
                guard.remove(policy)
                if guard.state.get('initial_preparation',{}).get('module_loaded_by_startup'):
                    storage.command(['/usr/sbin/rmmod','br_netfilter'])
            if network_id:storage.command(DOCKER+['network','rm',network_id])
            if lab.module_state()!=before or lab.firewall_snapshot()!=filters:raise ValueError('Original network/module state not restored')
            if not original<=set(storage.command(DOCKER+['ps','-q','--no-trunc']).stdout.split()):raise ValueError('Original container stopped')
            report['original_running_containers_preserved']=True;report['host_filter_module_state_restored']=True
            report['checks'].append('owned DNS fixture removed; original filter/module state and original containers preserved')
        except Exception as error:report['cleanup_errors'].append(str(error));report['status']='failed-cleanup'
        report['finished_unix']=time.time();payload=json.dumps(report,indent=2)+'\n';(STATE/'report.json').write_text(payload)
        print('SILVERHILL_REPORT_BEGIN\n'+payload+'SILVERHILL_REPORT_END\nSILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    def interrupted(signum,frame):
        signal.signal(signal.SIGTERM,signal.SIG_IGN);raise InterruptedError('DNS pilot deadline reached')
    signal.signal(signal.SIGTERM,interrupted)
    try:raise SystemExit(main())
    except Exception as error:print('DNS pilot refused: '+str(error),file=sys.stderr);raise SystemExit(1)
