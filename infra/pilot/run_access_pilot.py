#!/usr/bin/python3
"""Organizer-run, disposable three-team access pilot. Linux/root only; never run on a laptop.

Historical amd64 fixture, not an ARM migration installer. Runtime installation or
Docker reconfiguration requires a separate explicit --allow-runtime-changes flag.
Removes only this run's accounts, keys, listener, containers and RAM storage.
Requires an independently scheduled host shutdown BEFORE execution.
"""
import json
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path('/opt/silverhill')
STATE = Path('/var/lib/silverhill-access-pilot')
RESET_STATE = Path('/var/lib/silverhill-reset-diagnostic-20261102-1')
VALIDATION_STATE = Path('/var/lib/silverhill-reset-validation-20261102-1')
DISK_STATE = Path('/var/lib/silverhill-disk-access-20261102-1')
DISK_ROOT = Path('/var/lib/silverhill-storage/access-20261102-1')
FAULT_HOST = 'faults-20261102-3'
FAULT_PREFIX = 'silverhill-access-faults-20261102-3'
KEYS = Path('/etc/ssh/silverhill')
CLIENT = Path('/etc/silverhill/docker-client')
SUDOERS = Path('/etc/sudoers.d/silverhill-access-pilot')
NETWORK = 'silverhill-pilot-game'
GROUP = 'silverhill-teams'
PORT = 22222
DOCKER = ['/usr/bin/docker']


def run(args, *, timeout=45, check=True, input=None):
    return subprocess.run([str(x) for x in args], input=input, text=True,
                          capture_output=True, timeout=timeout, check=check)


def save(path, text, mode=0o600):
    path.write_text(text)
    path.chmod(mode)


def diagnostic_text(value, limit=16384):
    """Retain both the causal first line and the command tail in fixture errors."""
    value = value or ''
    if len(value) <= limit:
        return value
    half = limit//2
    return value[:half]+'\n[intermediate output omitted]\n'+value[-half:]


def check_ssh_result(report, team, request, result, allowed):
    if (result.returncode == 0) != allowed:
        report.setdefault('operation_errors', []).append({
            'team': team, 'request': request, 'exit_code': result.returncode,
            'stdout': diagnostic_text(result.stdout), 'stderr': diagnostic_text(result.stderr)})
        raise RuntimeError(f'SSH operation had unexpected result: team {team}, {request}; '
                           'see operation_errors for captured output')


def reset_diagnostic(report, ssh, fetch, starter, passed, inspect_failure):
    """Two planned reset cycles; finish other teams but never retry a failed cycle."""
    report['reset_attempts'] = []
    for cycle in (1, 2):
        if cycle == 2:
            time.sleep(16)  # Respect the broker's existing restart/reset cooldown.
        failed = False
        for team in (1, 2, 3):
            attempt = {'team': team, 'cycle': cycle, 'status': 'running'}
            report['reset_attempts'].append(attempt)
            try:
                # Recreate an edit each cycle, while leaving the original data marker alone.
                ssh(team, 'shell probe', f'printf patch{cycle} > marker.txt\nexit\n')
                before = ssh(team, 'shell probe', 'cat marker.txt\ncat /data/keep.txt\nexit\n')
                if before != f'patch{cycle}data{team}':
                    raise RuntimeError('Pre-reset edit/data markers differ from expected values')
                ssh(team, 'reset-source probe')
                after = ssh(team, 'shell probe', 'test ! -e marker.txt && test -s index.html && '
                            'cat /data/keep.txt\nexit\n')
                if after != f'data{team}':
                    raise RuntimeError('Starter reset failed or application data changed')
                if fetch(team, 'index.html') != starter:
                    raise RuntimeError('Reset starter is not served over HTTP')
                ssh(team, 'logs probe')
                attempt['status'] = 'passed'
                passed(f'reset cycle {cycle}, team {team}: starter restored, edits removed, data retained, logs accessible')
            except InterruptedError:
                attempt['status'] = 'interrupted'
                raise  # Enter main's cleanup immediately when the outer timeout signals us.
            except Exception as error:
                failed = True
                attempt['status'] = 'failed'
                attempt['error'] = str(error)
                try:
                    attempt['diagnostics'] = inspect_failure(team)
                except Exception as diagnostic_error:
                    attempt['diagnostic_error'] = str(diagnostic_error)
                print(f'RESET FAILED: cycle {cycle}, team {team}; preserving error and checking remaining teams.', flush=True)
        if failed:
            raise RuntimeError(f'Reset diagnostic failed in cycle {cycle}; see reset_attempts and operation_errors')


def effective_ssh(text):
    values = dict(line.split(' ', 1) for line in text.splitlines() if ' ' in line)
    required = {'forcecommand': '/opt/silverhill/ssh_gate.py',
                'passwordauthentication': 'no', 'kbdinteractiveauthentication': 'no',
                'disableforwarding': 'yes', 'permituserrc': 'no',
                'permituserenvironment': 'no', 'authenticationmethods': 'publickey',
                'authorizedkeysfile': '/etc/ssh/silverhill/%u'}
    if any(values.get(key) != value for key, value in required.items()):
        raise RuntimeError('Effective SSH restrictions differ from the reviewed configuration')


def pilot_policy(policy, compose):
    """Use a separate subnet; do not remove old rehearsal networks to make room."""
    if policy['network'] != NETWORK or set(policy['teams']) != {'1', '2', '3'}:
        raise ValueError('Only the prepared three-team fixture is permitted')
    for team in ('1', '2', '3'):
        if set(policy['teams'][team]) != {'probe'}:
            raise ValueError('Unexpected fixture service')
        selected = policy['teams'][team]['probe']
        selected['game_address'] = f'10.180.{team}.2'
        compose['services'][selected['container']]['networks']['game']['ipv4_address'] = selected['game_address']
    policy['participant_access_enabled'] = True  # Loopback-only disposable pilot; never enroll participants.
    return policy, compose


def disk_policy(policy, compose):
    policy, compose = pilot_policy(policy, compose)
    policy['storage_required'] = True
    policy['storage_state'] = str(DISK_ROOT/'state.json')
    for service in compose['services'].values():
        service['restart'] = 'no'
    return policy, compose


def ssh_options(team, tty=False):
    return ['/usr/bin/ssh', '-F', '/dev/null', '-tt' if tty else '-T', '-p', str(PORT),
            '-i', str(STATE/f'client{team}'), '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes',
            '-o', 'StrictHostKeyChecking=yes', '-o', f'UserKnownHostsFile={STATE}/known_hosts',
            '-o', 'ConnectTimeout=5']


def must_refuse(report, request, result, reason):
    if result.returncode == 0 or reason not in result.stderr:
        report['operation_errors'].append(dict(request=request, exit_code=result.returncode,
            stdout=diagnostic_text(result.stdout), stderr=diagnostic_text(result.stderr)))
        raise RuntimeError(f'Expected explicit refusal for {request}; see operation_errors')


def main(reset_only=False, validate_reset=False, disk_access=False, fault_access=False, fault_tail=False, edge_only=False,
         allow_runtime_changes=False):
    global STATE, DISK_ROOT
    if fault_tail:fault_access=True
    if fault_access:
        disk_access = True
        DISK_ROOT = Path('/var/lib/silverhill-storage')/FAULT_HOST
    if edge_only:
        STATE = Path('/var/lib/silverhill-access-edges-20261102-1')
        reset_only = True
    elif disk_access:
        STATE = Path('/var/lib')/FAULT_PREFIX if fault_access else DISK_STATE
        reset_only = True
    elif validate_reset:
        STATE = VALIDATION_STATE
        reset_only = True
    elif reset_only:
        STATE = RESET_STATE
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise RuntimeError('Run only as root on the existing Ubuntu development server')
    if run(['dpkg', '--print-architecture']).stdout.strip() != 'amd64':
        raise RuntimeError('Historical amd64 pilot only; use the reviewed ARM migration workflow instead')
    import grp
    import pwd
    if not Path('/run/systemd/shutdown/scheduled').exists():
        raise RuntimeError('First schedule the host shutdown with: sudo shutdown -P +15')
    if not all((HERE/name).is_file() for name in
               ['compose.yaml', 'access-policy.json', 'team_access.py', 'ssh_gate.py',
                'reset_source.py', 'index.html', 'sshd-team-access.conf', 'sudoers-team-access']):
        raise RuntimeError('Incomplete pilot bundle')
    manifest = json.loads((HERE/'manifest.json').read_text())
    for name, digest in manifest.items():
        if Path(name).name != name or hashlib.sha256((HERE/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Pilot bundle verification failed')
    if disk_access:
        if not {'storage.py', 'run_storage_pilot.py'} <= set(manifest):
            raise RuntimeError('Missing bounded-storage modules')
        import storage as bounded_storage
        from run_storage_pilot import clean_store, shutdown_window
        shutdown_window(Path('/run/systemd/shutdown/scheduled').read_text(), time.time())
        if DISK_ROOT.exists() or DISK_ROOT.is_symlink():
            raise RuntimeError('Refusing to reuse an existing disk-access fixture')
    for path in [ROOT, STATE, KEYS, SUDOERS, Path('/run/silverhill-access'), Path('/etc/silverhill')]:
        if path.exists() or path.is_symlink():
            raise RuntimeError(f'Refusing to overwrite existing path: {path}')
    try:
        grp.getgrnam(GROUP)
    except KeyError:
        pass
    else:
        raise RuntimeError('Team group already exists; refusing to reuse it')
    users = [f'silverhill-team{n:03}' for n in (1, 2, 3)]
    for name in users:
        try:
            pwd.getpwnam(name)
        except KeyError:
            continue
        raise RuntimeError('Pilot account already exists; refusing to reuse it')
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', PORT))
    policy, compose = (disk_policy if disk_access else pilot_policy)(json.loads((HERE/'access-policy.json').read_text()),
                                    json.loads((HERE/'compose.yaml').read_text()))
    for selected in [policy['teams'][str(n)]['probe'] for n in (1, 2, 3)]:
        run(DOCKER+['image', 'inspect', selected['image']])
        if run(DOCKER+['inspect', selected['container']], check=False).returncode == 0:
            raise RuntimeError('Pilot container already exists')
        for key in ['source_volume', 'data_volume']:
            if run(DOCKER+['volume', 'inspect', selected[key]], check=False).returncode == 0:
                raise RuntimeError('Pilot volume already exists')
    if run(DOCKER+['network', 'inspect', NETWORK], check=False).returncode == 0:
        raise RuntimeError('Pilot network already exists')
    # Existing demo and retained diagnostics are observed, never reset or deleted.
    original = run(DOCKER+['ps', '-q']).stdout.split()
    STATE.mkdir(mode=0o700)
    report = {'schema_version': 5 if fault_access else 4 if disk_access else 3,
              'mode': 'access-edges' if edge_only else 'access-fault-tail' if fault_tail else 'access-faults' if fault_access else 'disk-access' if disk_access else 'reset-validation' if validate_reset else 'reset-diagnostic' if reset_only else 'access-pilot',
              'status': 'running', 'checks': [], 'failures': [], 'cleanup_errors': [],
              'operation_errors': [],
              'storage': '384 MiB bounded ext4 disk; host reboot not tested' if disk_access else '64 MiB RAM; container restart/reset only, not server-reboot persistence',
              'original_running_containers': len(original), 'started_unix': time.time()}
    owned_users, owned_volumes, owned_containers = [], [], []
    mounted = network_created = group_created = False
    sshd = None
    disk_store = None

    def passed(label):
        report['checks'].append(label)
        print('PASS:', label, flush=True)

    def ssh(team, request, payload=None, allowed=True, tty=False):
        result = run(ssh_options(team, tty)+[f'silverhill-team{team:03}@127.0.0.1', request],
                     input=payload, timeout=90, check=False)
        check_ssh_result(report, team, request, result, allowed)
        return result.stdout

    def fetch(team, filename):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic()+15
        while True:
            try:
                with opener.open(f'http://10.180.{team}.2:8080/{filename}', timeout=2) as response:
                    return response.read(16384).decode()
            except OSError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.5)

    def inspect_reset_failure(team):
        name = policy['teams'][str(team)]['probe']['container']
        state = json.loads(run(DOCKER+['inspect', name]).stdout)[0]['State']
        helper = ROOT/'reset_source.py'
        info = helper.stat()
        return {'application_state': {key: state.get(key) for key in ['Running', 'ExitCode', 'OOMKilled', 'Error']},
                'host_helper': {'uid': info.st_uid, 'mode': oct(info.st_mode & 0o777),
                                'bytes': info.st_size, 'sha256': hashlib.sha256(helper.read_bytes()).hexdigest()},
                'starter_exists': (ROOT/'releases/probe/index.html').is_file()}

    try:
        if reset_only:
            print('Focused reset diagnostic: using the already-installed gVisor runtime; no installation or Docker restart.', flush=True)
            if not shutil.which('runsc'):
                raise RuntimeError('Expected installed gVisor is missing; stop and review without installing')
            if 'runsc' not in json.loads(run(DOCKER+['info', '--format', '{{json .Runtimes}}']).stdout):
                raise RuntimeError('Expected registered runtime missing; refusing reconfiguration')
        else:
            print('Installing/checking gVisor; existing Docker services may briefly restart.', flush=True)
        if not shutil.which('runsc'):
            if not allow_runtime_changes:
                raise RuntimeError('Runtime missing; no installation allowed without --allow-runtime-changes and host approval')
            for dependency in ['curl', 'gpg', 'apt-get']:
                if not shutil.which(dependency):
                    raise RuntimeError(f'Missing installer prerequisite: {dependency}')
            key = Path('/usr/share/keyrings/gvisor-archive-keyring.gpg')
            repo = Path('/etc/apt/sources.list.d/gvisor.list')
            if key.exists() or repo.exists():
                raise RuntimeError('Partial gVisor installation exists; manual review required')
            armored = STATE/'archive.key'
            run(['curl', '--fail', '--silent', '--show-error', '--max-time', '30',
                 'https://gvisor.dev/archive.key', '--output', armored])
            run(['gpg', '--batch', '--dearmor', '--output', key, armored])
            key.chmod(0o644)
            arch = run(['dpkg', '--print-architecture']).stdout.strip()
            if arch != 'amd64':
                raise RuntimeError('This prepared pilot targets the existing amd64 instance')
            save(repo, 'deb [arch=amd64 signed-by=/usr/share/keyrings/gvisor-archive-keyring.gpg] '
                 'https://storage.googleapis.com/gvisor/releases release main\n', 0o644)
            # apt verifies package signatures; use the current complete package including sidecars.
            run(['apt-get', 'update', '-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=20',
                 '-o', 'Acquire::https::Timeout=20'], timeout=120)
            run(['env', 'DEBIAN_FRONTEND=noninteractive', 'apt-get', 'install', '-y', '--no-install-recommends',
                 'runsc'], timeout=180)
        report['runsc_version'] = run(['runsc', '--version']).stdout.strip()
        runtimes = json.loads(run(DOCKER+['info', '--format', '{{json .Runtimes}}']).stdout)
        if 'runsc' not in runtimes:
            if not allow_runtime_changes:
                raise RuntimeError('Runtime unregistered; refusing Docker changes without --allow-runtime-changes and host approval')
            daemon = Path('/etc/docker/daemon.json')
            if daemon.exists():
                shutil.copyfile(daemon, STATE/'daemon.before.json')
            run(['runsc', 'install'])
            run(['systemctl', 'restart', 'docker'], timeout=60)
        if original and not reset_only:
            run(DOCKER+['start', *original], timeout=60)
        if 'runsc' not in json.loads(run(DOCKER+['info', '--format', '{{json .Runtimes}}']).stdout):
            raise RuntimeError('runsc is not registered; refusing ordinary Docker fallback')
        passed('gVisor registered on the host')
        ROOT.mkdir(mode=0o755)
        for name in ['team_access.py', 'ssh_gate.py', 'reset_source.py'] + (['storage.py'] if disk_access else []):
            save(ROOT/name, (HERE/name).read_text(), 0o755)
        (ROOT/'releases/probe').mkdir(parents=True, mode=0o755)
        save(ROOT/'releases/probe/index.html', (HERE/'index.html').read_text(), 0o644)
        CLIENT.mkdir(parents=True, mode=0o700)
        KEYS.mkdir(mode=0o755)
        save(ROOT/'access-policy.json', json.dumps(policy))
        save(STATE/'compose.yaml', json.dumps(compose))
        if disk_access:
            disk_store = bounded_storage.provision(
                bounded_storage.make_plan(policy, DISK_ROOT.name, 64, 64, 512), 384)
            report['filesystems'] = disk_store.verify()
            report['host_reboot_tested'] = False
            for team in (1, 2, 3):
                selected = policy['teams'][str(team)]['probe']
                shutil.copyfile(HERE/'index.html', DISK_ROOT/'mounts'/selected['source_volume']/'index.html')
                os.chown(DISK_ROOT/'mounts'/selected['source_volume']/'index.html', 1000, 1000)
            passed('six bounded disk filesystems provisioned; broker storage checks required')
        else:
            storage = STATE/'storage'
            storage.mkdir()
            run(['mount', '-t', 'tmpfs', '-o', 'size=64m,nosuid,nodev,mode=0755', 'tmpfs', storage])
            mounted = True
            for team in (1, 2, 3):
                selected = policy['teams'][str(team)]['probe']
                for key in ['source_volume', 'data_volume']:
                    folder = storage/selected[key]
                    folder.mkdir(mode=0o755)
                    os.chown(folder, 1000, 1000)
                    if key == 'source_volume':
                        shutil.copyfile(HERE/'index.html', folder/'index.html')
                        os.chown(folder/'index.html', 1000, 1000)
                    run(DOCKER+['volume', 'create', '--label', 'silverhill.kind=access-pilot',
                                '--driver', 'local', '--opt', 'type=none', '--opt', f'device={folder}',
                                '--opt', 'o=bind', selected[key]])
                    owned_volumes.append(selected[key])
        run(DOCKER+['network', 'create', '--internal', '--subnet', '10.180.0.0/16',
                    '--label', 'silverhill.kind=access-pilot', NETWORK])
        network_created = True
        # Track fixture names before compose so partial startup is also cleaned up.
        owned_containers = list(compose['services'])
        run(DOCKER+['compose', '-f', STATE/'compose.yaml', 'up', '-d', '--wait', '--wait-timeout', '30'], timeout=90)
        for team in (1, 2, 3):
            if fetch(team, 'index.html') != (HERE/'index.html').read_text():
                raise RuntimeError('Fixture HTTP response differs from frozen starter')
        passed('three bounded non-root containers started with runsc')
        run(['groupadd', GROUP])
        group_created = True
        for team, name in enumerate(users, 1):
            run(['useradd', '--no-create-home', '--home-dir', '/var/empty', '--shell', '/bin/sh',
                 '--gid', GROUP, '--password', '*', name])
            owned_users.append(name)
            run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', STATE/f'client{team}'])
            save(KEYS/name, (STATE/f'client{team}.pub').read_text(), 0o644)
        save(SUDOERS, (HERE/'sudoers-team-access').read_text(), 0o440)
        run(['/usr/sbin/visudo', '-cf', SUDOERS])
        run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', STATE/'host_key'])
        public = (STATE/'host_key.pub').read_text().split()
        save(STATE/'known_hosts', f'[127.0.0.1]:{PORT} {public[0]} {public[1]}\n')
        config = (f'Port {PORT}\nListenAddress 127.0.0.1\nHostKey {STATE}/host_key\n'
                  f'PidFile {STATE}/sshd.pid\nUsePAM no\nPermitRootLogin no\n'
                  'PermitUserEnvironment no\nStrictModes yes\nLogLevel ERROR\n'
                  'LoginGraceTime 10\nMaxAuthTries 2\nAllowUsers ' + ' '.join(users) + '\n' +
                  (HERE/'sshd-team-access.conf').read_text())
        save(STATE/'sshd.conf', config)
        run(['/usr/sbin/sshd', '-t', '-f', STATE/'sshd.conf'])
        effective_ssh(run(['/usr/sbin/sshd', '-T', '-f', STATE/'sshd.conf', '-C',
                           f'user={users[0]},host=localhost,addr=127.0.0.1']).stdout)
        (Path('/run/sshd')).mkdir(mode=0o755, exist_ok=True)
        diagnostic = ['-E', str(STATE/'sshd-debug.log'), '-o', 'LogLevel=DEBUG3'] if edge_only else ['-e']
        sshd = subprocess.Popen(['/usr/sbin/sshd', '-D', *diagnostic, '-f', str(STATE/'sshd.conf')],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(.5)
        for team in (1, 2, 3):
            if json.loads(ssh(team, 'status probe')) != {'service': 'probe', 'running': True}:
                raise RuntimeError('Unexpected service status')
            output = ssh(team, 'shell probe', 'id -u\nexit\n')
            if output.strip() != '1000':
                raise RuntimeError('Container shell is not UID 1000')
        passed('all three authenticated team accounts reach only their assigned broker target at UID 1000')
        if edge_only:
            from access_edges import exercise
            exercise(sys.modules[__name__], report, passed)
        else:
            if disk_access:
                terminal = ssh(1, 'shell probe', "printf '\\nSILVERHILL_TTY_UID='; id -u\nexit\n", tty=True)
                if 'SILVERHILL_TTY_UID=1000' not in terminal:
                    raise RuntimeError('Allowed terminal did not reach application UID 1000')
                passed('forced SSH terminal reaches the application shell as UID 1000')
                for options, reason in [(['-W', '127.0.0.1:22222'], 'administratively prohibited'),
                    (['-N', '-o', 'ExitOnForwardFailure=yes', '-R', '127.0.0.1:0:127.0.0.1:22222'], 'remote port forwarding failed')]:
                    result = run(ssh_options(1)+options+['silverhill-team001@127.0.0.1'], timeout=10, check=False)
                    must_refuse(report, 'SSH forwarding '+options[0], result, reason)
                passed('real direct TCP and remote TCP forwarding requests rejected')
            for request in ['shell silverhill-team002-probe', 'shell probe;id', 'sh -c id',
                            'shell probe --team 2', 'internal-sftp']:
                ssh(1, request, allowed=False)
            passed('cross-team target, command injection, team override and SFTP requests rejected')
            for team in (1, 2, 3):
                ssh(team, 'shell probe', f'printf team{team} > marker.txt\nprintf data{team} > /data/keep.txt\nexit\n')
                if fetch(team, 'marker.txt') != f'team{team}':
                    raise RuntimeError('Source edit not served by the assigned team application')
                output = ssh(team, 'shell probe', 'test ! -e /var/run/docker.sock && '
                             'test ! -e /host && test ! -w /etc && echo restricted\nexit\n')
                if output.strip() != 'restricted':
                    raise RuntimeError('Container host/socket/root restriction failed')
            passed('team source/data writes work; host path, Docker socket and root filesystem are unavailable')
            for team in (1, 2, 3):
                ssh(team, 'restart probe')
                ssh(team, 'restart probe', allowed=False)
                output = ssh(team, 'shell probe', 'cat marker.txt\ncat /data/keep.txt\nexit\n')
                if output != f'team{team}data{team}':
                    raise RuntimeError('Source or data lost on container restart')
            passed('each team retains its own source and data after restart')
            passed('repeated restart is rate-limited')
            time.sleep(16)
            if fault_access:
                from access_faults import exercise
                exercise(sys.modules[__name__], policy, compose, report, passed, ssh, fetch,tail_only=fault_tail)
            elif reset_only:
                reset_diagnostic(report, ssh, fetch, (HERE/'index.html').read_text(), passed, inspect_reset_failure)
            else:
                for team in (1, 2, 3):
                    ssh(team, 'reset-source probe')
                    output = ssh(team, 'shell probe', 'test ! -e marker.txt && test -s index.html && '
                                 'cat /data/keep.txt\nexit\n')
                    if output != f'data{team}':
                        raise RuntimeError('Source reset failed or modified application data')
                    if fetch(team, 'index.html') != (HERE/'index.html').read_text():
                        raise RuntimeError('Reset did not restore the original served source')
                    ssh(team, 'logs probe')
                    passed(f'team {team}: source reset restores starter, retains data and permits log access')
            if disk_access and not fault_access:
                saved_policy = json.dumps(policy)
                try:
                    policy['teams']['1']['probe']['image'] = 'sha256:'+'0'*64
                    save(ROOT/'access-policy.json', json.dumps(policy))
                    result = run(ssh_options(1)+['silverhill-team001@127.0.0.1', 'status probe'], check=False)
                    must_refuse(report, 'changed image policy', result, 'Container identity/image changed')
                finally:
                    policy = json.loads(saved_policy)
                    save(ROOT/'access-policy.json', saved_policy)
                passed('real broker refuses changed image identity without touching application data')
                for name in owned_containers:
                    run(DOCKER+['rm', '-f', name])
                disk_store.detach()
                result = run(ssh_options(1)+['silverhill-team001@127.0.0.1', 'status probe'], check=False)
                must_refuse(report, 'unmounted disk storage', result, 'refusing an ordinary directory')
                passed('real SSH broker refuses unmounted storage before container access')
                disk_store.attach()
                run(DOCKER+['compose', '-f', STATE/'compose.yaml', 'up', '-d', '--wait', '--wait-timeout', '30'], timeout=90)
                for team in (1, 2, 3):
                    if json.loads(ssh(team, 'status probe')) != {'service': 'probe', 'running': True}:
                        raise RuntimeError('Application status changed after disk reattachment')
                    if ssh(team, 'shell probe', 'cat /data/keep.txt\nexit\n') != f'data{team}':
                        raise RuntimeError('Data changed after disk reattachment')
                    if fetch(team, 'index.html') != (HERE/'index.html').read_text():
                        raise RuntimeError('Starter changed after disk reattachment')
                    ssh(team, 'logs probe')
                passed('all three SSH workflows recover after verified disk reattachment and container recreation')
        report['status'] = 'passed'
    except BaseException as error:
        report['status'] = 'failed'
        report['failures'].append(f'{type(error).__name__}: {error}')
        if isinstance(error, subprocess.CalledProcessError):
            report['operation_errors'].append({'stage': 'organizer command', 'exit_code': error.returncode,
                'command': [str(x) for x in error.cmd],
                'stdout': diagnostic_text(error.stdout), 'stderr': diagnostic_text(error.stderr)})
        print('PILOT FAILED:', report['failures'][-1], flush=True)
    finally:
        print('Removing only this pilot accounts, listener, containers, volumes and storage.', flush=True)
        def clean(args, timeout=45):
            try:
                run(args, timeout=timeout)
            except Exception as error:
                report['cleanup_errors'].append(f'{args[0]}: {error}')
        if sshd:
            sshd.terminate()
            try:
                sshd.wait(timeout=5)
            except subprocess.TimeoutExpired:
                sshd.kill()
                sshd.wait(timeout=5)
        SUDOERS.unlink(missing_ok=True)
        for name in reversed(owned_users):
            clean(['userdel', name])
        if group_created:
            clean(['groupdel', GROUP])
        for name in owned_containers:
            if fault_access:
                try:
                    import team_access as broker
                    broker.remove_reset_helper(policy,
                        next(value['probe'] for value in policy['teams'].values()
                             if value['probe']['container']==name),name)
                except Exception as error:
                    report['cleanup_errors'].append(f'Reset helper retained: {error}')
            # Remove only fixture names verified absent at preflight.
            clean(DOCKER+['rm', '-f', name])
        for name in owned_volumes:
            clean(DOCKER+['volume', 'rm', name])
        if network_created:
            clean(DOCKER+['network', 'rm', NETWORK])
        if mounted:
            clean(['umount', STATE/'storage'])
        if disk_access:
            try:
                if disk_store is None and (DISK_ROOT/'state.json').is_file():
                    disk_store = bounded_storage.Store.load(DISK_ROOT/'state.json')
                if disk_store:
                    clean_store(disk_store, expected_root=DISK_ROOT)
                elif DISK_ROOT.exists():
                    raise RuntimeError('Incomplete disk state retained for manual review')
            except Exception as error:
                report['cleanup_errors'].append(f'Disk storage retained: {error}')
        for path in [ROOT, KEYS, Path('/etc/silverhill'), Path('/run/silverhill-access')]:
            if path.exists():
                try:
                    shutil.rmtree(path)
                except OSError as error:
                    report['cleanup_errors'].append(f'{path}: {error}')
        for pattern in ['client*', 'host_key*', 'known_hosts']:
            for path in STATE.glob(pattern):
                path.unlink()
        if original:
            try:
                running = set(run(DOCKER+['ps', '-q', '--no-trunc']).stdout.split())
                inspected = json.loads(run(DOCKER+['inspect', *original]).stdout)
                if any(item['Id'] not in running for item in inspected):
                    raise RuntimeError('An originally running container is no longer running')
                report['original_running_containers_preserved'] = True
            except Exception as error:
                report['cleanup_errors'].append(str(error))
        report['finished_unix'] = time.time()
        if report['cleanup_errors']:
            report['status'] = 'failed-cleanup'
        save(STATE/'report.json', json.dumps(report, indent=2)+'\n')
        owner = pwd.getpwnam('ubuntu')
        report_name = ('silverhill-access-edges-20261102-1-report.json' if edge_only else FAULT_PREFIX+'-report.json' if fault_access else
                       'silverhill-disk-access-20261102-1-report.json' if disk_access else
                       'silverhill-reset-validation-20261102-1-report.json' if validate_reset else
                       'silverhill-reset-diagnostic-20261102-1-report.json' if reset_only else
                       'silverhill-access-pilot-report.json')
        output = Path(owner.pw_dir)/report_name
        save(output, json.dumps(report, indent=2)+'\n')
        os.chown(output, owner.pw_uid, owner.pw_gid)
        payload = json.dumps(report, indent=2)+'\n'
        print('SILVERHILL_REPORT_BEGIN', flush=True)
        print(payload, end='', flush=True)
        print('SILVERHILL_REPORT_END', flush=True)
        print('SILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(), flush=True)
        print(f'Report: ~/{report_name}; the scheduled shutdown remains active.', flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-runtime-changes', action='store_true',
                        help='Historical amd64 host only: separately approve package/config changes and Docker restart')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--reset-diagnostic', action='store_true',
                        help='Fresh bounded reset diagnostic; require existing runsc and do not restart Docker')
    mode.add_argument('--reset-validation', action='store_true',
                      help='Fresh two-cycle validation with corrected broker; no installation or Docker changes')
    mode.add_argument('--disk-access', action='store_true',
                      help='Fresh authenticated disk-backed pilot; existing runsc, no installation or Docker restart')
    mode.add_argument('--fault-access', action='store_true',
                      help='Fresh disk-backed refusal, interrupted reset and locking tests; no host reconfiguration')
    mode.add_argument('--fault-tail', action='store_true',
                      help='Focused remaining timeout/recovery checks; skip already-completed fault cases')
    mode.add_argument('--edge-access', action='store_true', help='Private remaining SSH forwarding and missing-runtime cases')
    args = parser.parse_args()
    def interrupted(signum, frame):
        raise InterruptedError(f'Pilot interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    try:
        raise SystemExit(main(reset_only=args.reset_diagnostic,validate_reset=args.reset_validation,disk_access=args.disk_access,
                              fault_access=args.fault_access,fault_tail=args.fault_tail,edge_only=args.edge_access,
                              allow_runtime_changes=args.allow_runtime_changes))
    except Exception as error:
        print(f'Pilot refused: {error}', file=sys.stderr)
        raise SystemExit(1)
