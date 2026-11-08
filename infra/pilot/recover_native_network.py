"""Recover only the empty, reviewed first native network trial; never start workloads."""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import secrets
import socket
import stat
import sys
from pathlib import Path

TOKEN='4b2e0fd95915'
ROOT=Path('/opt/silverhill-pilots/arm-network-20261108')
STAGE=ROOT/('trial-'+TOKEN)
FROZEN={
    'native_network_trial.py':'db2c0a69d218012df607536f25fe64d5e743e21d909511ca084c02a9be2f699a',
    'run_network_pilot.py':'df571ce191edc26bb5526c904f0e31fe9de151c517edf8e6e1aab590c8e874a6',
    'native_network_preflight.py':'0d0fbe6b4dffb18b8669574ebdb10aa28961be27262ce9d8fef39447579857b5',
    'network_guard.py':'251e5d27f48b4a7d72cfc34f48899fea28da4494f1a6266dd13371ad22976f55',
    'team_access.py':'d8b9ad4ae634808303caa59e03303b7c2810f180cd46341a3bb1a67e33d84497',
}


def digest(raw):return hashlib.sha256(raw).hexdigest()


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def private_file(path,raw):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as out:out.write(raw)


def inactive(trial,record):
    if not record:return
    try:current=trial.process_start(record['pid'])
    except (FileNotFoundError,ProcessLookupError):return
    if current==record['start_ticks']:
        raise ValueError('Recorded trial process is still present; recovery will not signal it')


def old_bridges_unchanged(current,before,bridge):
    prefix=bridge+'/bridge/'
    previous={k:v for k,v in current['bridge_settings'].items() if not k.startswith(prefix)}
    if previous!=before['bridge_settings']:
        raise ValueError('Original bridge flags or inventory changed; preserve module')
    if any(current['bridge_settings'].get(prefix+'nf_call_'+key)!=value
           for key,value in [('iptables','1'),('ip6tables','1'),('arptables','0')]):
        raise ValueError('Owned bridge flags differ')
    if not current['loaded'] or any(current['settings'].get('bridge-nf-call-'+key)!='0'
            for key in ('iptables','ip6tables','arptables')):
        raise ValueError('Temporary module/global call flags differ')


def verify_empty(trial,guard,old,state):
    p=state['plan']
    if p!=trial.plan(TOKEN) or state.get('guard_owned') is not True \
            or state.get('module_requested') is not True or state['before_module']['loaded']:
        raise ValueError('Not the reviewed failed trial ownership state')
    if trial.inventory()!=state['originals'] or trial.docker(['ps','-q']).stdout.strip():
        raise ValueError('Require all recorded 46 originals stopped and no fixture containers')
    images=sorted(trial.docker(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
    if images!=state['images']:raise ValueError('Original images differ')
    inactive(trial,state['owner']);inactive(trial,state.get('host_server'))
    for ns in p['namespaces']:
        if (Path('/var/run/netns')/ns['name']).exists():
            raise ValueError('Trial namespace remains; review it before empty-bridge recovery')
        result=trial.call(['/usr/sbin/ip','-j','link','show',ns['host_link']],check=False)
        if result.returncode==0 or result.returncode!=1:
            raise ValueError('Trial veth remains or cannot be inspected')
    row=trial.network_record(p)
    if row is None or row.get('Containers'):raise ValueError('Require the empty owned bridge')
    expected=guard.configuration(trial.policy_for(p),row,[])
    if state['guard']!=expected:raise ValueError('Recorded bridge/rule mapping differs')
    old_bridges_unchanged(old.module_state(),state['before_module'],p['bridge'])
    guard.Guard(expected).verify(trial.policy_for(p))
    return row


def restore(trial,guard,old,state,row,report):
    # Recheck ownership and all negative preconditions immediately before edits.
    verify_empty(trial,guard,old,state)
    unit='silverhill-network-trial-'+TOKEN+'.timer'
    loaded=trial.call(['/usr/bin/systemctl','show',unit,'--property=LoadState','--value'],check=False)
    if loaded.stdout.strip()=='loaded':
        trial.call(['/usr/bin/systemctl','stop',unit])
    elif loaded.stdout.strip()!='not-found':
        raise ValueError('Cannot identify the original cleanup timer')
    report['cleanup_timer_retired']=True
    trial.remove_rules(guard,state['guard'])
    report['owned_rules_removed']=True
    # Only remove this empty labelled network, identified by its recorded full ID.
    current=trial.network_record(state['plan'])
    if current is None or current['Id']!=row['Id'] or current.get('Containers'):
        raise ValueError('Bridge changed during recovery; preserve it')
    trial.docker(['network','rm',row['Id']])
    report['owned_bridge_removed']=True
    module=old.module_state()
    if module['bridge_settings']!=state['before_module']['bridge_settings']:
        raise ValueError('Original bridge flags differ after owned bridge removal; retain module')
    if trial.inventory()!=state['originals'] or trial.docker(['ps','-q']).stdout.strip():
        raise ValueError('Workloads changed during recovery; retain module')
    if module['loaded']:trial.call(['/usr/sbin/rmmod','br_netfilter'])
    if old.module_state()!=state['before_module']:raise ValueError('Original module state not restored')
    if old.firewall_snapshot()!=state['before_firewall']:raise ValueError('Original filter snapshot not restored')
    if trial.inventory()!=state['originals'] or trial.docker(['ps','-q']).stdout.strip():
        raise ValueError('Original stopped inventory differs')
    images=sorted(trial.docker(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
    if images!=state['images']:raise ValueError('Original images differ')
    report.update(status='recovered-owned-network-only',original_inventory_preserved=True,
        original_stopped_count=46,zero_running_containers=True,original_images_preserved=True,
        original_filter_and_module_state_restored=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--guard-sha256',required=True)
    parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or args.expected_host!='hack0n2025-vm' \
            or socket.gethostname()!=args.expected_host or platform.machine() not in ('arm64','aarch64'):
        raise ValueError('Require root on the reviewed ARM host')
    # Frozen source/state is root-owned, private and checked before execution.
    for path in (STAGE,*STAGE.parents):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022 or stat.S_ISLNK(info.st_mode):
            raise ValueError('Untrusted original stage')
    for name,expected in FROZEN.items():
        path=STAGE/name;info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022 or info.st_nlink!=1 \
                or digest(path.read_bytes())!=expected:raise ValueError('Original frozen source differs: '+name)
    guard_path=Path(__file__).absolute().with_name('network_guard.py')
    info=guard_path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or digest(guard_path.read_bytes())!=args.guard_sha256:
        raise ValueError('Reviewed recovery guard checksum differs')
    guard=load('recovery_network_guard',guard_path)
    trial=load('original_network_trial',STAGE/'native_network_trial.py')
    old=load('original_network_snapshot',STAGE/'run_network_pilot.py')
    import fcntl
    lockpath=STAGE/'cleanup.lock'
    trial.trusted(lockpath)
    fd=os.open(lockpath,os.O_RDWR|os.O_NOFOLLOW)
    with os.fdopen(fd,'a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        state=trial.read_state(STAGE)
        row=verify_empty(trial,guard,old,state)
        print('Preflight passed: exact empty trial bridge/rules, inactive trial processes, originals and old flags verified.',flush=True)
        if not args.apply:return 0
        recovery=STAGE/('recovery-'+secrets.token_hex(6));recovery.mkdir(mode=0o700)
        for name in ('state.json','report.json'):
            trial.trusted(STAGE/name);private_file(recovery/('original-'+name),(STAGE/name).read_bytes())
        for tool in ('iptables-save','ip6tables-save'):
            private_file(recovery/(tool+'.txt'),trial.call(['/usr/sbin/'+tool,'-t','filter']).stdout.encode())
        private_file(recovery/'before-module.json',(json.dumps(old.module_state(),indent=2)+'\n').encode())
        # Keep a reviewable copy of the exact recovery code; original report and
        # frozen trial files are never replaced, even after successful cleanup.
        private_file(recovery/'recovery.py',Path(__file__).read_bytes())
        private_file(recovery/'network_guard.py',guard_path.read_bytes())
        report=dict(status='failed-recovery',scope='empty owned network cleanup only',failures=[],
            original_report_preserved=True,containers_started_stopped_deleted=False,
            images_changed=False,public_access_changed=False,host_power_changed=False,
            packet_test_passed=False,vpn_tested=False,recovery_directory=str(recovery))
        try:restore(trial,guard,old,state,row,report)
        except Exception as error:report['failures'].append(type(error).__name__+': '+str(error))
        target=recovery/'report.json';private_file(target,(json.dumps(report,indent=2)+'\n').encode())
        print(json.dumps(report,indent=2));print('Recovery report: '+str(target))
        return report['status']!='recovered-owned-network-only'


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except Exception as error:
        print('STOPPED: '+type(error).__name__+': '+str(error),file=sys.stderr);raise SystemExit(1)
