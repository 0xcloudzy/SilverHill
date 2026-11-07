"""Native controller shutdown only; no Docker mutations, service actions or volumes.

Run production main/load_broker/serve/handle with an access-disabled policy.
Only ROOT/POLICY locations and a request-entry observation marker are adapted.
"""
import argparse
import hashlib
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
from pathlib import Path

DEPLOY = Path('/opt/silverhill-pilots/arm-workspace-20261107')
HASHES = {
    'workspace_control.py': '7bf845cb4425aff27e833488cda9bf260ec0f8ca585b34c86aed5a0fa0b7feeb',
    'team_access.py': '11bbe9f62ac06e9ff196868b2055055db9b89ebcfe63089729ce1613e2e4409e',
    'workspace_shell.py': 'e3762f6b64106e45ca97b9170ce61756aba10826730df68539723d41f90f25bd',
}
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C.UTF-8'}
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
CANONICAL = tuple(map(Path, ['/opt/silverhill', '/run/silverhill-control',
    '/run/silverhill-access', '/etc/silverhill/docker-client']))

# SIGALRM has its default terminating action and is independent of the driver.
# Production main changes only SIGTERM/SIGINT. No worker can pass this policy.
LAUNCHER = r'''
import importlib.util,json,os,resource,signal,sys
from pathlib import Path
signal.signal(signal.SIGALRM,signal.SIG_DFL)
signal.alarm(8)
resource.setrlimit(resource.RLIMIT_CPU,(4,4))
resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
directory=Path(sys.argv[1]);root=Path(sys.argv[2]);marker=Path(sys.argv[3]);mode=sys.argv[4]
policy=directory/'policy.json'
document=json.loads(policy.read_text())
assert all(document[name] is False for name in
    ('participant_access_enabled','workspace_access_enabled','service_control_enabled'))
spec=importlib.util.spec_from_file_location('native_shutdown_controller',directory/'workspace_control.py')
control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
control.ROOT=root;control.POLICY=policy
if mode=='drain':
    original=control.handle
    def observed(connection,team,policy):
        marker.write_text('entered')
        return original(connection,team,policy)
    control.handle=observed
elif mode!='idle':raise ValueError('Unknown shutdown case')
sys.argv=['workspace_control.py']
os.umask(0o077)
control.main()
'''


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def trusted(path):
    for item in (path, *path.parents):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Expected root-owned non-writable path: ' + str(item))


def bundle(directory):
    raw = {name: (directory / name).read_bytes() for name in HASHES}
    if any(digest(raw[name]) != expected for name, expected in HASHES.items()):
        raise ValueError('Frozen controller/helper digest differs; preserve package')
    return raw


def policy():
    return {'participant_access_enabled': False, 'workspace_access_enabled': False,
        'service_control_enabled': False,
        'teams': {'1': {'secretbin': {}}},
        'workspaces': {'1': {'container': 'silverhill-team001-workspace',
            # Frozen workspace identifier only: no image is inspected or executed.
            'image': 'sha256:f0a15faa275ad9aa4110fe89820f8f17abf8235b80042ee8cd97bc8504ac1953',
            'control_directory': '/run/silverhill-control/team001'}}}


def inventory():
    def query(args):
        return subprocess.check_output(DOCKER + args, text=True, timeout=15, env=ENV).split()
    if query(['ps', '-q']):
        raise ValueError('Running containers found; no shutdown probe started')
    return set(query(['ps', '-aq', '--no-trunc']))


def absent(paths):
    for path in paths:
        if path.exists() or path.is_symlink():
            raise ValueError('Existing path must be preserved: ' + str(path))


def install(work, raw):
    for name, content in raw.items():
        with (work / name).open('xb') as stream:
            stream.write(content)
        (work / name).chmod(0o600)
    (work / 'policy.json').write_text(json.dumps(policy()) + '\n')
    (work / 'launcher.py').write_text(LAUNCHER)
    for name in ('policy.json', 'launcher.py'):
        (work / name).chmod(0o600)


def launch_args(work, runtime, mode):
    if mode not in ('idle', 'drain'):
        raise ValueError('Unexpected shutdown case')
    return [sys.executable, '-I', '-B', str(work / 'launcher.py'), str(work),
        str(runtime), str(work / (mode + '-entered')), mode]


def wait_for(predicate, child, message, seconds=2):
    deadline = time.monotonic() + seconds
    while not predicate():
        if child.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError(message)
        time.sleep(.01)


def run_case(work, runtime, mode):
    absent([runtime])
    started = time.monotonic()
    forced = False
    client = None
    child = None
    try:
        with (work / (mode + '.log')).open('xb') as output:
            child = subprocess.Popen(launch_args(work, runtime, mode),
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                env=ENV, start_new_session=True)
            endpoint = runtime / 'team001/control.sock'
            wait_for(endpoint.exists, child, 'Controller socket did not become ready')
            if mode == 'drain':
                client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                client.settimeout(3)
                client.connect(str(endpoint))
                client.sendall(b'status secretbin\n')
                # Hold EOF: production handle is in flight, not a synthetic worker.
                wait_for((work / 'drain-entered').exists, child, 'Request did not enter handler')
            child.send_signal(signal.SIGTERM)
            if mode == 'drain':
                time.sleep(.05)
                child.send_signal(signal.SIGTERM)
                if child.poll() is not None:
                    raise RuntimeError('Controller exited before finishing the held request')
                client.shutdown(socket.SHUT_WR)
                data = bytearray()
                while True:
                    part = client.recv(1024)
                    if not part:
                        break
                    data.extend(part)
                    if len(data) > 4096:
                        raise ValueError('Diagnostic response exceeded bound')
                if json.loads(data) != {'ok': False, 'output': 'Workspace control is disabled'}:
                    raise ValueError('Expected explicit disabled-access refusal, not a service action')
            if child.wait(timeout=3) != 0:
                raise RuntimeError('Controller shutdown failed; see private ' + mode + '.log')
            absent([runtime])
            return {'case': mode, 'returncode': child.returncode,
                'elapsed_seconds': round(time.monotonic() - started, 3),
                'socket_tree_removed': True, 'forced_termination': False,
                'process_exited': True, 'service_action_enabled': False}
    finally:
        if client is not None:
            client.close()
        if child is not None and child.poll() is None:
            # Only this Popen child is signalled; never a discovered/shared PID.
            forced = True
            child.terminate()
            try:
                child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=2)
        if forced:
            # A force-stopped diagnostic is a failure, even if cleanup succeeded.
            print('Diagnostic child required forced termination; result is not a pass.', flush=True)
        # Do not delete residual sockets or directories on failure; retain for review.


def interrupted(signum, frame):
    raise InterruptedError('Shutdown diagnostic interrupted')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if sys.platform != 'linux' or os.geteuid() != 0 or platform.machine() not in ('aarch64', 'arm64') \
            or args.expected_host != 'hack0n2025-vm' or platform.node() != args.expected_host:
        raise ValueError('Reviewed root ARM64 session on hack0n2025-vm required')
    raw = bundle(Path(__file__).resolve().parent)
    absent(CANONICAL)
    trusted(DEPLOY / 'reports')
    trusted(Path('/run'))
    original = inventory()
    if len(original) != 46:
        raise ValueError('Original 46-container inventory differs; preserve for review')
    print('Preflight passed: frozen code, canonical paths absent, 46 originals stopped.', flush=True)
    if not args.apply:
        print('Read-only preflight. --apply runs two bounded host controller processes, no containers.')
        return 0
    token = secrets.token_hex(6)
    work = DEPLOY / 'reports' / ('native-shutdown-' + token)
    work.mkdir(mode=0o700)
    runtimes = [Path('/run') / ('sh-stop-' + token + '-' + mode) for mode in ('idle', 'drain')]
    report = {'status': 'running', 'scope': 'native host production controller shutdown; access disabled',
        'checks': [], 'failures': [], 'cleanup_errors': [], 'code_sha256': HASHES,
        'independent_child_deadline_seconds': 8, 'container_actions': False,
        'service_actions': False, 'ssh_vpn_game_tested': False,
        'runtime_paths': list(map(str, runtimes))}
    print('Private report: ' + str(work / 'report.json'), flush=True)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        signal.signal(sig, interrupted)
    signal.alarm(60)
    try:
        install(work, raw)
        for mode, runtime in zip(('idle', 'drain'), runtimes):
            result = run_case(work, runtime, mode)
            report['checks'].append(result)
            print('PASS: ' + mode + ' shutdown exits normally and removes its socket tree', flush=True)
        report['status'] = 'passed-native-controller-shutdown'
    except BaseException as error:
        report['status'] = 'failed'
        report['failures'].append(type(error).__name__ + ': ' + str(error))
    finally:
        signal.alarm(0)
        for check in (lambda: absent(runtimes), lambda: absent(CANONICAL)):
            try:
                check()
            except (ValueError, OSError) as error:
                report['cleanup_errors'].append(str(error))
        try:
            if inventory() != original:
                raise ValueError('Original stopped inventory changed during diagnostic')
            report['original_inventory_preserved'] = True
            report['stopped_inventory_count'] = len(original)
            report['zero_running_containers'] = True
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            report['cleanup_errors'].append(str(error))
        if report['cleanup_errors']:
            report['status'] = 'failed-cleanup'
        (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)
    print('Report: ' + str(work / 'report.json'))
    return 0 if report['status'] == 'passed-native-controller-shutdown' else 1


if __name__ == '__main__':
    os.umask(0o077)
    try:
        raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
