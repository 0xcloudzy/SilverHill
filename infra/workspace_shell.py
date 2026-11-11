"""One source-only, networkless team shell; applications remain separate containers."""
import copy
import contextlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

IMAGE = re.compile(r'sha256:[0-9a-f]{64}')
CONTROL_ROOT = '/run/silverhill-control'
PAUSE_ROOT = Path('/run/silverhill-access')
RUNTIME = 'runsc-workspace'


def verify_runtime(broker):
    import importlib.util
    helper=Path(__file__).resolve().with_name('workspace_runtime.py');broker.trusted(helper)
    spec=importlib.util.spec_from_file_location('silverhill_workspace_runtime',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.verify(broker.DOCKER)


def selection(policy, team):
    if not isinstance(team, str) or not re.fullmatch(r'[1-9][0-9]{0,2}', team) or not 1 <= int(team) <= 250:
        raise ValueError('Invalid workspace team')
    item = policy.get('workspaces', {}).get(team)
    if not isinstance(item, dict) or set(item) != {'container', 'image', 'control_directory'} \
            or item['container'] != f'silverhill-team{int(team):03}-workspace' \
            or item['control_directory'] != f'{CONTROL_ROOT}/team{int(team):03}' \
            or not isinstance(item['image'], str) or not IMAGE.fullmatch(item['image']):
        raise ValueError('Common workspace is not assigned to this team')
    if team not in policy['teams'] or not policy['teams'][team] or 'workspace' in policy['teams'][team]:
        raise ValueError('Invalid workspace service mapping')
    return item


def mounts(policy, team):
    result = {}
    namespace = policy.get('volume_namespace', '')
    if not isinstance(namespace, str) or (namespace and not re.fullmatch(r'[a-z][a-z0-9]{0,7}', namespace)):
        raise ValueError('Invalid explicit storage namespace')
    for slug, service in policy['teams'][team].items():
        scoped = (namespace+'-' if namespace else '') + slug
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', slug) or slug == 'workspace' \
                or not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', scoped) \
                or service['source_volume'] != f'silverhill-team{int(team):03}-{scoped}-source':
            raise ValueError('Unexpected workspace source identity')
        result['/workspace/challenges/'+slug] = service['source_volume']
    return result


def prepare(policy, image):
    if not isinstance(image, str) or not IMAGE.fullmatch(image):
        raise ValueError('Workspace image must be an approved loaded SHA256 image ID')
    if policy.get('architecture') not in ('amd64','arm64') or not policy.get('teams') or len(policy['teams'])>250:
        raise ValueError('Expected a native platform and 1..250 assigned teams')
    policy = copy.deepcopy(policy)
    policy.update(workspace_access_enabled=False, workspaces={})
    services, volumes = {}, {}
    for team in policy['teams']:
        policy['workspaces'][team] = dict(container=f'silverhill-team{int(team):03}-workspace',
            image=image, control_directory=f'{CONTROL_ROOT}/team{int(team):03}')
        item = selection(policy, team)
        sources = mounts(policy, team)
        for volume in sources.values():
            volumes[volume] = dict(name=volume, external=True)
        services[item['container']] = dict(image=image, container_name=item['container'],
            platform='linux/'+policy['architecture'], pull_policy='never', runtime=RUNTIME,
            user='1000:1000', read_only=True, init=True, network_mode='none',
            cap_drop=['ALL'], security_opt=['no-new-privileges:true'], restart='no',
            mem_limit='128m', cpus=.25, pids_limit=64, working_dir='/workspace/challenges',
            command=['python','-I','-B','-c','import time; time.sleep(2147483647)'],
            environment={'HOME':'/tmp','PYTHONDONTWRITEBYTECODE':'1'},
            volumes=[dict(type='volume', source=volume, target=destination)
                     for destination, volume in sorted(sources.items())] +
                    [dict(type='bind',source=item['control_directory'],target=CONTROL_ROOT,read_only=True,
                          bind={'create_host_path':False})],
            tmpfs=['/tmp:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700'],
            labels={'silverhill.kind':'team-workspace','silverhill.team':team},
            logging={'driver':'json-file','options':{'max-size':'1m','max-file':'2'}})
    return policy, dict(services=services, volumes=volumes)


def validate(info, policy, team):
    item = selection(policy, team)
    host, config = info['HostConfig'], info['Config']
    labels = config.get('Labels') or {}
    if info['Name'] != '/'+item['container'] or info['Image'] != item['image'] \
            or labels.get('silverhill.kind') != 'team-workspace' or labels.get('silverhill.team') != team:
        raise ValueError('Workspace ownership/image differs')
    if host.get('Runtime') != RUNTIME or host.get('Privileged') or not host.get('ReadonlyRootfs') \
            or config.get('User') != '1000:1000' or host.get('CapAdd') \
            or 'ALL' not in (host.get('CapDrop') or []) \
            or not any(x in (host.get('SecurityOpt') or []) for x in ['no-new-privileges','no-new-privileges:true']):
        raise ValueError('Workspace sandbox restrictions missing')
    if host.get('NetworkMode') != 'none' or set(info['NetworkSettings']['Networks']) - {'none'} \
            or host.get('PidMode') or host.get('IpcMode') == 'host' or host.get('UTSMode') == 'host' \
            or host.get('Devices') or host.get('DeviceRequests') or host.get('PortBindings'):
        raise ValueError('Workspace host/device/network access is forbidden')
    if host.get('Memory') != 128*1024**2 or host.get('NanoCpus') != 250000000 \
            or host.get('PidsLimit') != 64 or host.get('RestartPolicy', {}).get('Name') != 'no':
        raise ValueError('Workspace resource/restart policy differs')
    rows = info['Mounts']; expected = mounts(policy, team)
    actual = {row['Destination']:row.get('Name') for row in rows if row['Type']=='volume'}
    binds = [row for row in rows if row['Type']=='bind']
    if actual != expected or sum(row['Type']=='volume' for row in rows) != len(expected) \
            or any(not row.get('RW') for row in rows if row['Type']=='volume') \
            or len(binds) != 1 or binds[0].get('Source') != item['control_directory'] \
            or binds[0]['Destination'] != CONTROL_ROOT or binds[0].get('RW') is not False \
            or any(row['Type'] not in ('volume','bind') and not
                   (row['Type']=='tmpfs' and row['Destination']=='/tmp') for row in rows):
        raise ValueError('Unexpected workspace mount; only own source and scoped control socket allowed')


def verify_socket(policy, team, trusted):
    directory = Path(selection(policy, team)['control_directory'])
    trusted(directory, directory=True)
    if stat.S_IMODE(directory.lstat().st_mode) != 0o711:
        raise ValueError('Expected exact team control directory permissions 0711')
    info = (directory/'control.sock').lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != 1000 or stat.S_IMODE(info.st_mode) != 0o600:
        raise ValueError('Expected this team\'s restricted control socket')


@contextlib.contextmanager
def shell_slot(team, trusted):
    """Two aggregate interactive shells per team, including separate SSH transports."""
    import fcntl
    if not isinstance(team, str) or not re.fullmatch(r'[1-9][0-9]{0,2}', team) or not 1 <= int(team) <= 250:
        raise ValueError('Invalid shell team identity')
    PAUSE_ROOT.mkdir(mode=0o700, exist_ok=True)
    trusted(PAUSE_ROOT, directory=True)
    selected = None
    try:
        for number in (0, 1):
            path = PAUSE_ROOT / f'team{int(team):03}-shell-{number}.lock'
            fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            handle = os.fdopen(fd, 'r+')
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or info.st_mode & 0o077:
                handle.close()
                raise ValueError('Untrusted shell admission file')
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                handle.close()
                continue
            selected = handle
            break
        if selected is None:
            raise ValueError('Two shells are already open for this team; close one and retry')
        yield
    finally:
        if selected is not None:
            selected.close()


def execute(policy, team, broker):
    if policy.get('participant_access_enabled') is not True or policy.get('workspace_access_enabled') is not True:
        raise ValueError('Common workspace access is disabled pending organizer validation')
    item = selection(policy, team)
    if policy.get('storage_required') is not True:
        raise ValueError('Common workspace requires verified bounded storage')
    verify_runtime(broker)
    broker.load_storage(Path(policy['storage_state'])).verify(set(mounts(policy, team).values()))
    verify_socket(policy, team, broker.trusted)
    info = json.loads(subprocess.check_output(broker.DOCKER+['inspect',item['container']],timeout=10))[0]
    validate(info, policy, team)
    args = broker.DOCKER+['exec','-i']+(['-t'] if sys.stdin.isatty() else [])
    with shell_slot(team, broker.trusted):
        subprocess.run(args+['--user','1000:1000','--workdir','/workspace/challenges',item['container'],'/bin/sh'],check=True)


def pause_journal(team):
    if not re.fullmatch(r'[1-9][0-9]{0,2}',team) or not 1<=int(team)<=250:raise ValueError('Invalid pause team')
    return PAUSE_ROOT/f'team{int(team):03}-workspace-pause.json'


def recover_pause(policy, team, broker):
    """Only recover our root-owned journal and the exact recorded container ID."""
    journal=pause_journal(team)
    if not journal.exists() and not journal.is_symlink():return
    broker.trusted(journal)
    record=json.loads(journal.read_text())
    item=selection(policy,team)
    info=json.loads(subprocess.check_output(broker.DOCKER+['inspect',item['container']],timeout=10))[0]
    validate(info,policy,team)
    if not isinstance(record,dict) or set(record)!={'container','id','purpose','phase'} \
            or record['container']!=item['container'] or record['id']!=info['Id'] \
            or record['purpose']!='source-reset' or record['phase'] not in ('pause-requested','paused'):
        raise ValueError('Workspace pause identity changed; organizer review required')
    if info['State'].get('Paused'):
        subprocess.run(broker.DOCKER+['unpause',info['Id']],check=True,timeout=15)
    elif record['phase']=='pause-requested':
        raise ValueError('Workspace pause completion uncertain; preserve journal for organizer review')
    journal.unlink()


@contextlib.contextmanager
def quiesce(policy, team, broker):
    """Freeze source writers for reset, preserving existing interactive sessions."""
    recover_pause(policy,team,broker)
    item=selection(policy,team)
    found=subprocess.run(broker.DOCKER+['inspect',item['container']],check=False,capture_output=True,text=True,timeout=10)
    if found.returncode:
        subprocess.check_output(broker.DOCKER+['info','--format','{{.ServerVersion}}'],timeout=10)
        yield; return
    info=json.loads(found.stdout)[0];validate(info,policy,team)
    if info['State'].get('Paused'):raise ValueError('Workspace was paused outside reset; refusing to interfere')
    if not info['State']['Running']:
        yield;return
    broker.trusted(PAUSE_ROOT,directory=True)
    journal=pause_journal(team)
    fd=os.open(journal,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as output:
        json.dump({'container':item['container'],'id':info['Id'],'purpose':'source-reset','phase':'pause-requested'},output)
        output.flush();os.fsync(output.fileno())
    try:
        subprocess.run(broker.DOCKER+['pause',info['Id']],check=True,timeout=15)
        with journal.open('w') as output:
            json.dump({'container':item['container'],'id':info['Id'],'purpose':'source-reset','phase':'paused'},output)
            output.flush();os.fsync(output.fileno())
        yield
    finally:
        recover_pause(policy,team,broker)
