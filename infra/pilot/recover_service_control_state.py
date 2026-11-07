"""Remove only frozen temporary state from service-controls attempt 5e490b34d4634a79.

No containers/images/services are started, stopped or deleted. Original failed
report, reports/backups, helper images and bounded source/data storage are kept.
"""
import argparse
import errno
import hashlib
import json
import math
import os
import platform
import secrets
import socket
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

TOKEN='5e490b34d4634a79'
ROOT=Path('/opt/silverhill');CLIENT=Path('/etc/silverhill/docker-client')
RPC=Path('/run/silverhill-control');LOCKS=Path('/run/silverhill-access')
WORK=Path('/opt/silverhill-pilots/arm-workspace-20261107/reports')/('native-service-controls-'+TOKEN)
HELPERS={'team_access.py','workspace_control.py','workspace_shell.py','workspace_runtime.py',
         'storage.py','reset_source.py','native_workspace_files.py'}
ROOT_NAMES=HELPERS|{'pilot-owner.json','access-policy.json','releases/secretbin/server.py'}
ROOT_DIRS={'releases','releases/secretbin'}
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']


def digest(raw):return hashlib.sha256(raw).hexdigest()


def validate_contract(value):
    if not isinstance(value,dict) or set(value)!={'schema','attempt','host','reset_image','runner_sha256','helpers','root_files'} \
            or type(value['schema']) is not int or value['schema']!=1 or value['attempt']!=TOKEN \
            or value['host']!='hack0n2025-vm' or not isinstance(value['helpers'],dict) or not isinstance(value['root_files'],dict) \
            or set(value['helpers'])!=HELPERS or set(value['root_files'])!=ROOT_NAMES:
        raise ValueError('Unexpected fixed recovery contract')
    hashes=[value['runner_sha256'],*value['helpers'].values(),*value['root_files'].values()]
    if any(not isinstance(h,str) or len(h)!=64 or any(c not in '0123456789abcdef' for c in h) for h in hashes):
        raise ValueError('Expected frozen SHA256 values')
    if value['reset_image']!='sha256:ef8b7b8b6fe9000b5aa2f1182e08dc4d62a8cf65993e68ffbc18f89504f29327':
        raise ValueError('Recovery reset-image identity differs')
    return value


def trusted(path):
    for item in (path,*path.parents):
        info=item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned non-writable recovery parent/state')


def snapshot(path,uid,mode,kind,expected=None):
    info=path.lstat()
    actual='file' if stat.S_ISREG(info.st_mode) else 'dir' if stat.S_ISDIR(info.st_mode) else 'socket' if stat.S_ISSOCK(info.st_mode) else 'other'
    if actual!=kind or info.st_uid!=uid or info.st_gid!=(1000 if uid==1000 else 0) or stat.S_IMODE(info.st_mode)!=mode:
        raise ValueError('Temporary state ownership/mode/type differs: '+str(path))
    value={'dev':info.st_dev,'inode':info.st_ino,'mode':info.st_mode,'uid':info.st_uid,'gid':info.st_gid,'kind':kind}
    if kind=='file':
        raw=path.read_bytes();value['sha256']=digest(raw)
        if expected is not None and value['sha256']!=expected:raise ValueError('Temporary file changed: '+str(path))
    return value


def assert_same(path,value):
    current=snapshot(path,value['uid'],stat.S_IMODE(value['mode']),value['kind'],value.get('sha256'))
    if current!=value:raise ValueError('State changed since preflight; preserve: '+str(path))


def matching_processes(proc=Path('/proc')):
    found=[]
    for directory in proc.iterdir():
        if not directory.name.isdecimal():continue
        try:words=(directory/'cmdline').read_bytes().split(b'\0')
        except (FileNotFoundError,ProcessLookupError):continue
        if b'/opt/silverhill/workspace_control.py' in words or b'/opt/silverhill/team_access.py' in words:
            found.append(int(directory.name))
    return found


def inventory():
    def run(args):return subprocess.check_output(DOCKER+args,text=True,timeout=20,env=ENV).split()
    if run(['ps','-q']):raise ValueError('Running containers found; no cleanup authorized')
    return set(run(['ps','-aq','--no-trunc']))


def require_inactive():
    found=matching_processes()
    if found:raise ValueError('Controller/worker processes remain active; preserve state. PIDs: '+str(found))


def require_stale(path):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
        client.settimeout(.3)
        try:client.connect(str(path))
        except OSError as error:
            if error.errno==errno.ECONNREFUSED:return
            raise ValueError('Socket state uncertain; preserve: '+str(path)) from error
    raise ValueError('Socket still accepts connections; preserve: '+str(path))


def inspect_state(contract):
    entries={}
    for base in (ROOT,CLIENT,RPC,LOCKS):trusted(base.parent)
    if json.loads((ROOT/'pilot-owner.json').read_text())!={'token':TOKEN} \
            or json.loads((LOCKS/'pilot-owner.json').read_text())!={'token':TOKEN}:
        raise ValueError('Temporary deployment owner marker differs')
    if set(ROOT.rglob('*'))!={ROOT/name for name in ROOT_NAMES|ROOT_DIRS}:
        raise ValueError('Unexpected code/release files; preserve for review')
    for path in (ROOT,*(ROOT/name for name in ROOT_DIRS),CLIENT,LOCKS):entries[path]=snapshot(path,0,0o700,'dir')
    for name,expected in contract['root_files'].items():entries[ROOT/name]=snapshot(ROOT/name,0,0o600,'file',expected)
    if {p.name for p in CLIENT.iterdir()}!={'config.json'}:raise ValueError('Unexpected Docker client configuration')
    entries[CLIENT/'config.json']=snapshot(CLIENT/'config.json',0,0o600,'file',digest(b'{}\n'))
    allowed={'pilot-owner.json','operations.lock','1-secretbin.lock','2-secretbin.lock'}
    if {p.name for p in LOCKS.iterdir()}!=allowed:raise ValueError('Unexpected operation/journal state; preserve')
    for name in allowed:
        path=LOCKS/name;entries[path]=snapshot(path,0,0o600,'file')
        if name.endswith('secretbin.lock'):
            stamp=float(path.read_text())
            if not math.isfinite(stamp) or stamp<=0:raise ValueError('Unexpected operation timestamp')
        elif name=='operations.lock' and path.read_bytes():raise ValueError('Unexpected global lock contents')
    if RPC.exists() or RPC.is_symlink():
        entries[RPC]=snapshot(RPC,0,0o700,'dir')
        if {p.name for p in RPC.iterdir()}!={'team001','team002'}:raise ValueError('Unexpected control endpoints')
        for team in (1,2):
            directory=RPC/f'team{team:03}';entries[directory]=snapshot(directory,0,0o711,'dir')
            if {p.name for p in directory.iterdir()}!={'control.sock'}:raise ValueError('Unexpected endpoint files')
            path=directory/'control.sock';entries[path]=snapshot(path,1000,0o600,'socket');require_stale(path)
    return entries


def verify_failed_report(contract):
    trusted(WORK)
    for name in ('report.json','manifest.json','runner.py'):trusted(WORK/name)
    report=json.loads((WORK/'report.json').read_text())
    if report.get('status')!='failed-cleanup' or report.get('failures')!=[] or len(report.get('checks',[]))!=6 \
            or report.get('cleanup_errors')!=['Daemon drain timed out; preserve code/state for worker review'] \
            or report.get('reset_image')!=contract['reset_image'] or report.get('zero_running_containers') is not True \
            or report.get('original_inventory_preserved') is not True or report.get('temporary_configuration_removed') is not False:
        raise ValueError('Failed report differs; preserve state for review')
    if json.loads((WORK/'manifest.json').read_text())!=contract['helpers'] \
            or digest((WORK/'runner.py').read_bytes())!=contract['runner_sha256']:
        raise ValueError('Original runner/helper manifest differs')


def remove_snapshots(entries):
    # Verify the entire set before the first deletion, then each identity again.
    for path,value in entries.items():assert_same(path,value)
    files=[path for path,value in entries.items() if value['kind']!='dir']
    # Keep ownership markers until other files have gone.
    files.sort(key=lambda path:(path.name=='pilot-owner.json',-len(path.parts),str(path)))
    for path in files:assert_same(path,entries[path]);path.unlink()
    directories=sorted((p for p,v in entries.items() if v['kind']=='dir'),key=lambda p:len(p.parts),reverse=True)
    for path in directories:assert_same(path,entries[path]);path.rmdir()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    contract=validate_contract(json.loads(Path(__file__).with_name('contract.json').read_text()))
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64') \
            or args.expected_host!=contract['host'] or socket.gethostname()!=contract['host']:
        raise ValueError('Reviewed ARM64 Linux sudo host required')
    verify_failed_report(contract);require_inactive();original=inventory();entries=inspect_state(contract)
    print(json.dumps({'status':'recovery-preflight-passed','attempt':TOKEN,'stopped_containers':len(original),
        'temporary_entries':len(entries),'bounded_source_data_volumes_and_images_untouched':True}),flush=True)
    if not args.apply:print('Read-only inspection. --apply backs up and removes only these unchanged temporary entries.');return 0
    nonce=secrets.token_hex(6);backup=WORK/('cleanup-recovery-'+nonce+'.tar.gz')
    with tarfile.open(backup,'x:gz') as tar:
        for path,value in entries.items():
            if value['kind']=='file':assert_same(path,value);tar.add(path,arcname=str(path).lstrip('/'),recursive=False)
    result={'status':'recovering','attempt':TOKEN,'backup':str(backup),
        'backup_sha256':digest(backup.read_bytes()),'cleanup_errors':[],
        'bounded_source_data_volumes_and_images_untouched':True,
        'controllers_workers_or_containers_started_stopped_deleted':False}
    report=WORK/('cleanup-recovery-'+nonce+'.json')
    try:
        require_inactive()
        if inventory()!=original:raise ValueError('Container inventory changed; no removal performed')
        remove_snapshots(entries)
        if inventory()!=original:raise ValueError('Container inventory changed during cleanup')
        require_inactive()
        result.update(status='recovered-temporary-state-only',stopped_inventory_preserved=True,
            stopped_inventory_count=len(original),
            zero_running_containers=True,temporary_configuration_removed=all(not p.exists() for p in (ROOT,CLIENT,RPC,LOCKS)),
            docker_client_parent_retained=True,original_failed_report_retained=True)
        if not result['temporary_configuration_removed']:raise ValueError('Temporary state remains')
    except BaseException as error:
        result['status']='recovery-incomplete';result['cleanup_errors'].append(type(error).__name__+': '+str(error))
    report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True);print('Recovery report: '+str(report))
    return 0 if result['status']=='recovered-temporary-state-only' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('REFUSED: '+str(error),file=sys.stderr);raise SystemExit(1)
