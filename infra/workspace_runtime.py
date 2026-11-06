"""Reviewed workspace-only gVisor socket profile; default/application profiles stay intact.

The optional installer backs up daemon.json, adds one named entry and reloads
Docker. It creates no containers, sockets, users, network rules or paid resources.
"""
import argparse
import copy
import json
import os
import platform
import secrets
import signal
import socket
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RUNTIME='runsc-workspace'
BINARY_PATH='/usr/bin/runsc'
BINARY=Path(BINARY_PATH)
CONFIG=Path('/etc/docker/daemon.json')
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
ENTRY={'path':BINARY_PATH,'runtimeArgs':['--host-uds=open']}
BACKUP_ROOT=Path('/var/backups/silverhill')


def trusted(path):
    for part in (path,*path.parents):
        info=part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned non-writable runtime configuration/binary')


def base_config(config):
    if not isinstance(config,dict) or config.get('default-runtime','runc')!='runc':
        raise ValueError('Default runtime differs from reviewed runc')
    runtimes=config.get('runtimes')
    if not isinstance(runtimes,dict):raise ValueError('Expected existing application runsc entry')
    app=runtimes.get('runsc')
    if not isinstance(app,dict) or set(app)-{'path','runtimeArgs'} \
            or app.get('path')!=BINARY_PATH or app.get('runtimeArgs',[])!=[]:
        raise ValueError('Application runsc entry differs; refusing any broadening')


def proposal(config):
    base_config(config)
    if RUNTIME in config['runtimes']:raise ValueError('Workspace entry already exists; review instead of overwriting')
    result=copy.deepcopy(config);result['runtimes'][RUNTIME]=copy.deepcopy(ENTRY)
    return result


def validate_config(config):
    base_config(config)
    if config['runtimes'].get(RUNTIME)!=ENTRY:raise ValueError('Workspace socket runtime differs from exact reviewed entry')


def verify_engine(config,info):
    validate_config(config)
    if info.get('DefaultRuntime')!='runc':raise ValueError('Loaded default runtime changed')
    for name,args in (('runsc',[]),(RUNTIME,ENTRY['runtimeArgs'])):
        item=info.get('Runtimes',{}).get(name)
        if not isinstance(item,dict) or item.get('path')!=BINARY_PATH:
            raise ValueError('Loaded runtime path/registration differs: '+name)
        # Some Engine versions omit empty runtimeArgs from their info response.
        if 'runtimeArgs' in item and item['runtimeArgs']!=args:
            raise ValueError('Loaded runtime arguments differ: '+name)


def command(words,timeout=20,combine=False):
    result=subprocess.run(words,check=True,text=True,capture_output=True,timeout=timeout,env=ENV)
    return result.stdout+(result.stderr if combine else '')


def verify_version():
    version=command([str(BINARY),'--version'],combine=True)
    if not version.splitlines() or version.splitlines()[0].strip()!='runsc version release-20261102.0':
        raise ValueError('Runtime release changed; review before using the workspace profile')


def verify(docker=DOCKER):
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Reviewed Linux root runtime verification required')
    trusted(CONFIG);trusted(BINARY)
    verify_version()
    config=json.loads(CONFIG.read_text())
    verify_engine(config,json.loads(command(docker+['info','--format','{{json .}}'])))
    return {'runtime':RUNTIME,'host_uds':'open','application_runtime':'runsc','default_runtime':'runc'}


def atomic_write(blob,mode):
    temporary=CONFIG.with_name('.silverhill-runtime-'+secrets.token_hex(8)+'.json')
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'wb') as output:
            output.write(blob);output.flush();os.fchmod(output.fileno(),mode);os.fsync(output.fileno())
        temporary.replace(CONFIG)
        directory=os.open(CONFIG.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
    finally:
        if temporary.exists():temporary.unlink()


def wait_loaded(config,present):
    deadline=time.monotonic()+12
    while True:
        try:
            info=json.loads(command(DOCKER+['info','--format','{{json .}}']))
            if present:verify_engine(config,info)
            elif info.get('DefaultRuntime')!='runc' or RUNTIME in info.get('Runtimes',{}):
                raise ValueError('Rollback registration has not reloaded')
            return
        except ValueError:
            if time.monotonic()>=deadline:raise
            time.sleep(.2)


def interrupted(signum,frame):raise InterruptedError('Runtime change interrupted')


def install(expected_host,apply=False):
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64') \
            or socket.gethostname()!=expected_host:raise ValueError('Reviewed ARM64 Linux sudo host required')
    trusted(CONFIG);trusted(BINARY)
    original=CONFIG.read_bytes();config=json.loads(original);after=proposal(config)
    verify_version()
    flags=command([str(BINARY),'flags'],combine=True)
    if 'host-uds' not in flags or 'none|open|create|all' not in flags:raise ValueError('Expected host-UDS support missing')
    before=json.loads(command(DOCKER+['info','--format','{{json .}}']))
    if before.get('DefaultRuntime')!='runc' or RUNTIME in before.get('Runtimes',{}):
        raise ValueError('Loaded runtime state differs from reviewed pre-change state')
    original_ids=set(command(DOCKER+['ps','-aq','--no-trunc']).split())
    if command(DOCKER+['ps','-q']).strip():raise ValueError('Running containers found; no changes made')
    print(json.dumps({'status':'preflight-passed','add_runtime':{RUNTIME:ENTRY},
        'default_runtime':'runc','application_runtime_unchanged':True,
        'original_stopped_containers':len(original_ids)}),flush=True)
    if not apply:
        print('Read-only proposal only. --apply backs up configuration, adds the entry and reloads Docker.');return
    parent=BACKUP_ROOT;trusted(parent.parent)
    parent.mkdir(mode=0o700,exist_ok=True);trusted(parent)
    backup=parent/('workspace-runtime-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    backup.mkdir(mode=0o700)
    (backup/'daemon.before.json').write_bytes(original)
    blob=(json.dumps(after,indent=2)+'\n').encode()
    candidate=backup/'daemon.proposed.json';candidate.write_bytes(blob)
    (backup/'installer.py').write_bytes(Path(__file__).resolve().read_bytes())
    print('Private configuration backup: '+str(backup),flush=True)
    dockerd=Path('/usr/bin/dockerd');trusted(dockerd)
    command([str(dockerd),'--validate','--config-file',str(candidate)])
    import fcntl
    lockpath=CONFIG.parent/'.silverhill-runtime.lock'
    fd=os.open(lockpath,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as lock:
        trusted(lockpath);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if CONFIG.read_bytes()!=original:raise ValueError('Concurrent configuration change; nothing replaced')
        mode=stat.S_IMODE(CONFIG.stat().st_mode)
        report={'status':'preparing','backup':str(backup),'runtime':RUNTIME}
        report_path=backup/'report.json';report_path.write_text(json.dumps(report,indent=2)+'\n')
        for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,interrupted)
        try:
            atomic_write(blob,mode)
            command(['systemctl','reload','docker'],timeout=30)
            wait_loaded(after,True)
            if CONFIG.read_bytes()!=blob:raise ValueError('Concurrent configuration change detected after reload')
            if set(command(DOCKER+['ps','-aq','--no-trunc']).split())!=original_ids or command(DOCKER+['ps','-q']).strip():
                raise ValueError('Container inventory changed unexpectedly')
            report.update(status='registered-not-transport-tested',original_inventory_preserved=True,
                          running_containers=0,default_runtime='runc',application_runtime_unchanged=True)
        except BaseException as error:
            report.update(status='failed',error=type(error).__name__+': '+str(error))
            try:
                if CONFIG.read_bytes() not in (blob,original):
                    raise ValueError('Configuration changed by another writer; preserve it for manual review')
                atomic_write(original,mode)
                command(['systemctl','reload','docker'],timeout=30);wait_loaded(config,False)
                report['rollback']='original configuration restored and reloaded'
            except BaseException as rollback:
                report['rollback_error']=type(rollback).__name__+': '+str(rollback)
            report_path.write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report,indent=2),flush=True)
            raise ValueError('Runtime registration failed; preserve backup/report before continuing') from error
        report_path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
    print('PASS: separate workspace runtime registered; application/default profiles preserved; zero containers running.')
    print('Control socket connectivity and production broker acceptance are still pending.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();install(args.expected_host,args.apply)


if __name__=='__main__':
    os.umask(0o077)
    try:main()
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
