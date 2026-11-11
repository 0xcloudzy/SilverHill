#!/usr/bin/python3 -I
"""Root-owned team access broker. Identity comes from sudo's caller UID, never CLI team input."""
import json
import contextlib
import os
import re
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

POLICY = Path('/opt/silverhill/access-policy.json')
DOCKER = ['/usr/bin/docker','--host','unix:///var/run/docker.sock','--config','/etc/silverhill/docker-client']
ACTIONS = {'shell', 'status', 'logs', 'start', 'stop', 'restart', 'reset-source'}


def trusted(path, directory=False):
    if not path.is_absolute():
        raise ValueError('Organizer path must be absolute')
    for item in [path, *path.parents]:
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Organizer configuration/code must be root-owned and not writable by teams')
    if directory and not path.is_dir():
        raise ValueError('Expected an organizer release directory')


def caller_team(uid, username):
    match = re.fullmatch(r'silverhill-team([0-9]{3})', username)
    if type(uid) is not int or uid <= 0 or not match or not 1 <= int(match[1]) <= 250:
        raise ValueError('Not an enrolled team account')
    return str(int(match[1]))


def target(policy, team, service):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', service):
        raise ValueError('Invalid service')
    try:
        selected = policy['teams'][team][service]
    except KeyError:
        raise ValueError('That service is not assigned to your team on this host') from None
    expected = f'silverhill-team{int(team):03}-{service}'
    namespace = policy.get('volume_namespace', '')
    if not isinstance(namespace, str) or (namespace and not re.fullmatch(r'[a-z][a-z0-9]{0,7}', namespace)):
        raise ValueError('Invalid explicit storage namespace')
    scoped = (namespace+'-' if namespace else '') + service
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', scoped):
        raise ValueError('Namespaced service exceeds the storage identity bound')
    volume = f'silverhill-team{int(team):03}-{scoped}'
    if selected['container'] != expected or selected['source_volume'] != volume+'-source' \
            or selected['data_volume'] != volume+'-data':
        raise ValueError('Invalid organizer mapping')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', selected['image']):
        raise ValueError('Organizer image must be pinned')
    return selected


def validate_container(info, selected, policy, team, service):
    host = info['HostConfig']
    config = info['Config']
    labels = config.get('Labels') or {}
    if info['Name'] != '/'+selected['container'] or info['Image'] != selected['image']:
        raise ValueError('Container identity/image changed')
    if labels.get('silverhill.kind') != 'team-service' or labels.get('silverhill.team') != team \
            or labels.get('silverhill.service') != service:
        raise ValueError('Container ownership does not match')
    if host.get('Runtime') != 'runsc' or host.get('Privileged') or not host.get('ReadonlyRootfs') \
            or config.get('User') != '1000:1000' or host.get('CapAdd') \
            or 'ALL' not in (host.get('CapDrop') or []) \
            or not any(x in (host.get('SecurityOpt') or []) for x in ['no-new-privileges', 'no-new-privileges:true']):
        raise ValueError('Required non-root/gVisor restrictions are missing; refusing access')
    if set(info['NetworkSettings']['Networks']) != {policy['network']}:
        raise ValueError('Unexpected network attachment')
    mounts = info['Mounts']
    expected = {'/workspace': selected['source_volume'], '/data': selected['data_volume']}
    actual = {x['Destination']: x.get('Name') for x in mounts if x['Type'] == 'volume'}
    if actual != expected or len([x for x in mounts if x['Type']=='volume']) != 2 \
            or any(x.get('RW') is not True for x in mounts if x['Type']=='volume') \
            or any(x['Type'] != 'volume' and not (x['Type']=='tmpfs' and x['Destination']=='/tmp') for x in mounts):
        raise ValueError('Unexpected source/data/host mount')
    if host.get('NetworkMode') == 'host' or host.get('PidMode') or host.get('IpcMode') == 'host' \
            or host.get('Devices') or host.get('DeviceRequests') or host.get('PortBindings'):
        raise ValueError('Host/device access is forbidden')
    if host.get('Memory', 0) <= 0 or host.get('PidsLimit', 0) <= 0 or host.get('NanoCpus', 0) <= 0:
        raise ValueError('Resource ceilings must be configured')
    if policy.get('network_guard_required') is True and host.get('Dns')!=['127.0.0.1']:
        raise ValueError('External DNS forwarding is forbidden for guarded services')


def load_storage(path):
    # The broker runs with Python -I: load this exact trusted sibling explicitly,
    # without adding participant-controlled locations to Python's import path.
    import importlib.util
    helper = Path(__file__).resolve().with_name('storage.py')
    trusted(helper)
    spec = importlib.util.spec_from_file_location('silverhill_bounded_storage', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Store.load(path)


def load_network_guard(path):
    import importlib.util
    helper=Path(__file__).resolve().with_name('network_guard.py');trusted(helper)
    spec=importlib.util.spec_from_file_location('silverhill_network_guard',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.Guard.load(path)


def load_workspace_module():
    import importlib.util
    helper=Path(__file__).resolve().with_name('workspace_shell.py'); trusted(helper)
    spec=importlib.util.spec_from_file_location('silverhill_workspace_shell',helper)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def execute(policy, selected, team, service, action):
    if policy.get('participant_access_enabled') is not True:
        raise ValueError('Participant access is disabled pending organizer validation')
    if action not in ACTIONS:
        raise ValueError('Unsupported team operation')
    if action in {'start', 'stop'} and policy.get('service_control_enabled') is not True:
        raise ValueError('Participant start/stop is disabled pending organizer validation')
    if policy.get('network_guard_required') is True:
        load_network_guard(Path(policy['network_state'])).verify(policy)
    if policy.get('storage_required') is True:
        # New workspace plans refuse all access when bounded storage is absent or changed.
        # The older RAM-backed diagnostic policy has no such requirement.
        load_storage(Path(policy['storage_state'])).verify(
            {selected['source_volume'], selected['data_volume']})
    name = selected['container']
    info = json.loads(subprocess.check_output(DOCKER+['inspect',name], timeout=10))[0]
    validate_container(info, selected, policy, team, service)
    if action == 'status':
        print(json.dumps({'service':service,'running':info['State']['Running']}))
    elif action == 'logs':
        subprocess.run(DOCKER+['logs','--tail','100','--since','10m',name], check=True, timeout=15)
    elif action == 'shell':
        args = DOCKER+['exec','-i'] + (['-t'] if sys.stdin.isatty() else [])
        workspace = load_workspace_module()
        with workspace.shell_slot(team, trusted):
            subprocess.run(args+['--user','1000:1000','--workdir','/workspace',name,'/bin/sh'], check=True)
    else:
        import fcntl
        lockdir = Path('/run/silverhill-access')
        lockdir.mkdir(mode=0o700, exist_ok=True)
        trusted(lockdir, directory=True)
        global_fd = os.open(lockdir/'operations.lock', os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
        with os.fdopen(global_fd,'r+') as global_lock:
            fcntl.flock(global_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            descriptor = os.open(lockdir/f'{team}-{service}.lock', os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
            lock = os.fdopen(descriptor,'r+')
            try:
                # Another serialized operation may have finished since the first
                # inspection. Preserve the actual state at the mutation boundary.
                info = json.loads(subprocess.check_output(DOCKER+['inspect',name], timeout=10))[0]
                validate_container(info, selected, policy, team, service)
                mutate(policy, selected, name, action, lock, fcntl, was_running=info['State']['Running'])
            finally:
                lock.close()


def reset_helper_name(name):
    if not re.fullmatch(r'silverhill-team[0-9]{3}-[a-z][a-z0-9-]{0,29}', name):
        raise ValueError('Invalid reset target')
    return name+'-reset-helper'


def remove_reset_helper(policy, selected, name):
    """Remove only this target's identifiable helper; uncertainty never starts an app."""
    helper_name = reset_helper_name(name)
    ids = subprocess.check_output(DOCKER+['ps','-aq','--no-trunc','--filter',
        'name=^/'+helper_name+'$'], timeout=10).decode().split()
    if not ids:
        return
    if len(ids) != 1 or not re.fullmatch(r'[0-9a-f]{64}', ids[0]):
        raise ValueError('Ambiguous reset helper identity; organizer review required')
    info = json.loads(subprocess.check_output(DOCKER+['inspect',ids[0]], timeout=10))[0]
    labels = info['Config'].get('Labels') or {}
    if info['Name'] != '/'+helper_name or info['Id'] != ids[0] \
            or info['Image'] != policy['reset_image'] \
            or labels.get('silverhill.kind') != 'reset-helper' \
            or labels.get('silverhill.target') != name:
        raise ValueError('Reset helper ownership changed; organizer review required')
    # IDs, rather than reusable names, scope removal to the container just inspected.
    subprocess.run(DOCKER+['rm','-f',ids[0]], check=True, timeout=25)
    remaining = subprocess.check_output(DOCKER+['ps','-aq','--no-trunc','--filter',
        'name=^/'+helper_name+'$'], timeout=10).decode().strip()
    if remaining:
        raise ValueError('Reset helper still present; refusing application restart')


def mutate(policy, selected, name, action, lock, fcntl, was_running=True):
    if action not in {'start', 'stop', 'restart', 'reset-source'}:
        raise ValueError('Unsupported mutating operation')
    if action in {'start', 'stop'} and policy.get('service_control_enabled') is not True:
        raise ValueError('Participant start/stop is disabled pending organizer validation')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    raw = lock.read()
    if raw and time.time()-float(raw)<15:
        raise ValueError('Please wait 15 seconds between service-control operations')
    lock.seek(0); lock.truncate(); lock.write(str(time.time())); lock.flush()
    # Also recovers helpers left by a killed broker. Never start the app while a
    # previous source writer might still be running, including after SIGKILL.
    remove_reset_helper(policy, selected, name)
    shell = None
    if policy.get('workspaces'):
        from types import SimpleNamespace
        match = re.fullmatch(r'silverhill-team([0-9]{3})-[a-z][a-z0-9-]{0,29}',name)
        if not match: raise ValueError('Invalid workspace reset identity')
        team = str(int(match[1]))
        shell = load_workspace_module()
        workspace_broker = SimpleNamespace(DOCKER=DOCKER,trusted=trusted)
        shell.recover_pause(policy,team,workspace_broker)
    if action in {'start', 'stop', 'restart'}:
        arguments = [action] + (['--timeout', '5'] if action != 'start' else []) + [name]
        subprocess.run(DOCKER+arguments,check=True,timeout=30)
    else:
        guard = shell.quiesce(policy,team,workspace_broker) if shell else contextlib.nullcontext()
        with guard:
            reset_operation(policy,selected,name,was_running)


def reset_operation(policy, selected, name, was_running):
    release = Path(selected['release'])
    trusted(release,directory=True)
    helper = Path('/opt/silverhill/reset_source.py')
    trusted(helper)
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', policy['reset_image']):
        raise ValueError('Reset helper image must be pinned')
    # Creation must finish before starting the source writer. If the create
    # request times out, a delayed daemon response can only leave a stopped
    # helper, never a writer racing an already-restarted application.
    subprocess.run(DOCKER+['create','--name',reset_helper_name(name),
            '--label','silverhill.kind=reset-helper','--label','silverhill.target='+name,
            '--pull','never','--runtime','runsc','--network','none',
            '--read-only','--cap-drop','ALL','--cap-add','CHOWN','--cap-add','DAC_OVERRIDE',
            '--cap-add','FOWNER','--security-opt','no-new-privileges:true',
            '--memory','128m','--cpus','0.25','--pids-limit','64',
            '--mount',f'type=volume,src={selected["source_volume"]},dst=/workspace',
            '--mount',f'type=bind,src={release},dst=/seed,readonly',
            '--mount',f'type=bind,src={helper},dst=/reset_source.py,readonly',
            policy['reset_image'],'python','-I','-B','/reset_source.py'],
            check=True,stdout=subprocess.DEVNULL,timeout=15)
    reset_completed = False
    try:
        subprocess.run(DOCKER+['stop','--timeout','5',name],check=True,timeout=30)
        subprocess.run(DOCKER+['start','--attach',reset_helper_name(name)],check=True,timeout=60)
        reset_completed = True
    finally:
        remove_reset_helper(policy, selected, name)
        # A failed/unknown reset can leave partial source. Keep the stopped app
        # stopped and propagate the error instead of serving that source.
        if was_running and reset_completed:
            subprocess.run(DOCKER+['start',name],check=True,timeout=30)


def interrupted(signum, frame):
    # Give finally blocks one opportunity to finish; a hard kill can still leave
    # an identifiable helper for the next locked restart/reset to recover.
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    raise InterruptedError('Operation interrupted; reset cleanup requested')


def main():
    import pwd
    if os.geteuid()!=0 or 'SUDO_UID' not in os.environ:
        raise ValueError('Use the organizer-configured SSH/sudo entry point')
    trusted(Path(__file__).resolve())
    trusted(POLICY)
    uid = int(os.environ['SUDO_UID'])
    account = pwd.getpwuid(uid)
    team = caller_team(uid, account.pw_name)
    workspace_request = sys.argv[1:] == ['workspace']
    if not workspace_request and (len(sys.argv)!=3 or sys.argv[1] not in ACTIONS):
        raise ValueError('Use: shell|status|logs|start|stop|restart|reset-source SERVICE')
    policy = json.loads(POLICY.read_text())
    signal.signal(signal.SIGTERM, interrupted)
    if workspace_request:
        load_workspace_module().execute(policy,team,sys.modules[__name__])
    else:
        execute(policy,target(policy,team,sys.argv[2]),team,sys.argv[2],sys.argv[1])


if __name__ == '__main__':
    try:
        main()
    except (ValueError,KeyError,OSError,KeyboardInterrupt,subprocess.SubprocessError) as error:
        print(f'Access refused or operation failed: {error}',file=sys.stderr)
        raise SystemExit(1)
