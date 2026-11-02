"""Organizer fault injection confined to the disposable loopback three-team fixture."""
import copy
import json
import os
import signal
import subprocess
import time
from pathlib import Path, PurePosixPath


def broker_pid(team, root=PurePosixPath('/opt/silverhill'), proc=Path('/proc')):
    import pwd
    uid=pwd.getpwnam(f'silverhill-team{team:03}').pw_uid
    found=[]
    for entry in proc.iterdir():
        if not entry.name.isdecimal():continue
        try:
            args=(entry/'cmdline').read_bytes().split(b'\0')
            env=(entry/'environ').read_bytes().split(b'\0')
        except (OSError,ProcessLookupError):continue
        if str(root/'team_access.py').encode() in args and args[-3:-1]==[b'reset-source',b'probe'] \
                and f'SUDO_UID={uid}'.encode() in env:
            found.append(int(entry.name))
    if len(found)!=1:raise RuntimeError('Expected exactly one fixture reset broker; refusing process signal')
    return found[0]


def check_timeout(p, report, result, elapsed):
    # Python's communicate() reports a remaining fractional deadline, even when
    # subprocess.run(timeout=60) was requested. Check failure, cause and elapsed
    # time together; never match the string representation of an exact integer.
    p.must_refuse(report,'helper timeout',result,'timed out after')
    if not 59 <= elapsed <= 85:
        raise RuntimeError('Observed timeout is outside the production helper bound')
    report['observed_timeout_seconds']=round(elapsed,3)


def exercise(p, policy, compose, report, passed, ssh, fetch, tail_only=False):
    import team_access as broker
    def selected(team):return policy['teams'][str(team)]['probe']
    def inspect(name):return json.loads(p.run(p.DOCKER+['inspect',name]).stdout)[0]
    def ids(name):return p.run(p.DOCKER+['ps','-aq','--filter','name=^/'+name+'$']).stdout.strip()
    def request(team,action):
        return p.run(p.ssh_options(team)+[f'silverhill-team{team:03}@127.0.0.1',action],check=False,timeout=90)
    def healthy(team):
        if not inspect(selected(team)['container'])['State']['Running']:
            raise RuntimeError('Application did not recover')
        if ids(broker.reset_helper_name(selected(team)['container'])):
            raise RuntimeError('Reset helper remains after recovery')
        if ssh(team,'shell probe','cat /data/keep.txt\nexit\n')!=f'data{team}':
            raise RuntimeError('Team data changed during recovery')

    # Only a neutral fixture runs with the changed settings, on its internal network.
    name=selected(3)['container']
    variants=[]
    bad=copy.deepcopy(compose);bad['services'][name]['runtime']='runc'
    variants.append(('ordinary runtime',bad,'gVisor restrictions'))
    bad=copy.deepcopy(compose);bad['services'][name]['labels']['silverhill.team']='2'
    variants.append(('wrong ownership label',bad,'ownership does not match'))
    bad=copy.deepcopy(compose)
    bad['services'][name]['volumes'][0]+=':ro'
    variants.append(('read-only source volume',bad,'Unexpected source/data/host mount'))
    bad=copy.deepcopy(compose)
    bad['services'][name]['volumes'].append(str(p.ROOT/'releases/probe')+':/extra:ro')
    variants.append(('extra organizer bind mount',bad,'Unexpected source/data/host mount'))
    if tail_only:variants=[]
    try:
        for label,bad,reason in variants:
            p.save(p.STATE/'unsafe-compose.json',json.dumps(bad))
            p.run(p.DOCKER+['compose','-f',p.STATE/'unsafe-compose.json','up','-d','--force-recreate',name],timeout=45)
            p.must_refuse(report,label,request(3,'shell probe'),reason)
            passed('actual broker refuses '+label+' before granting shell access')
    finally:
        if variants:
            p.run(p.DOCKER+['compose','-f',p.STATE/'compose.yaml','up','-d','--force-recreate',name],timeout=45)
    healthy(3)

    helper=p.ROOT/'reset_source.py';original=helper.read_bytes()
    active=None;active_team=None;pid=None
    try:
        if not tail_only:
            p.save(helper,'raise SystemExit(23)\n',0o755)
            p.must_refuse(report,'failed helper',request(3,'reset-source probe'),'exit status 23')
            healthy(3)
            passed('failed reset helper removed before app recovery; persistent data retained')
        p.save(helper,'import time\ntime.sleep(180)\n',0o755)
        for team,signum in ([] if tail_only else [(1,signal.SIGTERM),(2,signal.SIGKILL)]):
            active_team=team
            active=subprocess.Popen(p.ssh_options(team)+[f'silverhill-team{team:03}@127.0.0.1','reset-source probe'],
                text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            deadline=time.monotonic()+15
            helper_name=broker.reset_helper_name(selected(team)['container'])
            while not ids(helper_name) or not inspect(helper_name)['State']['Running']:
                if time.monotonic()>deadline:raise RuntimeError('Delayed helper did not start')
                time.sleep(.2)
            pid=broker_pid(team)
            if inspect(selected(team)['container'])['State']['Running']:
                raise RuntimeError('App overlaps active reset helper')
            if signum==signal.SIGTERM:
                before=inspect(selected(2)['container'])['State']['StartedAt']
                for other in (1,2):
                    p.must_refuse(report,'overlapping restart',request(other,'restart probe'),'Resource temporarily unavailable')
                if inspect(selected(2)['container'])['State']['StartedAt']!=before:
                    raise RuntimeError('Overlapping request restarted another application')
                passed('same-team and cross-team overlapping mutations refused by the global operation lock')
            os.kill(pid,signum);pid=None
            if signum==signal.SIGKILL:
                time.sleep(.5)
                if inspect(selected(team)['container'])['State']['Running'] or not ids(helper_name):
                    raise RuntimeError('Hard-kill recovery preconditions not reproduced')
                time.sleep(16)  # Respect the original cooldown; do not alter lock records.
                ssh(team,'restart probe')
            stdout,stderr=active.communicate(timeout=30)
            result=subprocess.CompletedProcess(active.args,active.returncode,stdout,stderr)
            if signum==signal.SIGTERM:
                p.must_refuse(report,'terminated broker',result,'Operation interrupted')
            elif result.returncode==0:
                raise RuntimeError('Killed broker unexpectedly returned success')
            healthy(team);active=None;active_team=None
            passed(('SIGTERM cleanup' if signum==signal.SIGTERM else 'SIGKILL leftover recovery on next locked restart')+
                   ': helper absent before app is running; data retained')
        # Exercise the production 60-second helper timeout, without lowering its bound.
        began=time.monotonic()
        result=request(3,'reset-source probe')
        check_timeout(p,report,result,time.monotonic()-began)
        healthy(3)
        passed('actual 60-second reset timeout removes helper before restarting app; data retained')
    finally:
        helper.write_bytes(original);helper.chmod(0o755)
        if active is not None:
            if pid is not None:
                try:os.kill(pid,signal.SIGTERM)
                except ProcessLookupError:pass
            if active_team is not None:
                broker.remove_reset_helper(policy,selected(active_team),selected(active_team)['container'])
            try:active.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                active.kill();active.communicate(timeout=5)
    # A successful real reset after faults establishes that the normal path remains usable.
    ssh(1,'reset-source probe')
    for team in (1,2,3):healthy(team)
    if fetch(1,'index.html')!=(p.HERE/'index.html').read_text():
        raise RuntimeError('Normal starter reset did not recover after fault injection')
    passed('normal source reset still restores starter after faults; other teams retain data')
    report['fault_scope']={'signals':[] if tail_only else ['SIGTERM','SIGKILL'],'helper_timeout_seconds':60,
        'overlapping_mutations':[] if tail_only else ['same team','different team'],
        'unsafe_container_variants':[row[0] for row in variants],
        'missing_runtime_registration_tested':False,'abrupt_host_power_loss_tested':False}
