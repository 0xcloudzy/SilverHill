"""Targeted two-team native reset faults; no SSH/VPN/network/game acceptance.

Reuses the verified private pilot harness and existing root-helper image. A
declared diagnostic prefix before the frozen reset helper creates bounded
partial source and explicit error/wait faults. No production helper is edited.
"""
import argparse
import hashlib
import json
import os
import platform
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

BASE_HASH = '761b36006bd145a5cc780e97b7162e800ed3f4b54fe195fa91440b7ca76f156f'
RESET_IMAGE = 'sha256:ef8b7b8b6fe9000b5aa2f1182e08dc4d62a8cf65993e68ffbc18f89504f29327'
RESET_IMAGE_ATTEMPT = '5e490b34d4634a79'
CORE_HASHES = {
    'team_access.py': 'f969501581c97b9d358f81f9090ea2e615087c158ad19792c687cab39edf0953',
    'workspace_control.py': '4ba9815bde6f9c6e4b0ae7749f7592a12dceef5d3ca29495e3d9769902aa8ce4',
    'reset_source.py': 'fc3ea24b28befa5e6a41fddcd5a5319f5354d29db6aa6e9d0f5fd45f6a04012c',
}
MODES = ('error', 'timeout', 'term', 'kill')
FAULT_PREFIX = r'''
# Explicit disposable fault fixture; absent mode executes the frozen helper below.
import hashlib as _hashlib,os as _os,time as _time
from pathlib import Path as _Path
if _os.getuid()!=0:raise RuntimeError('Diagnostic reset requires verified root helper')
_mode_file=_Path('/seed/.silverhill-fault-mode')
if _mode_file.exists():
    _mode=_mode_file.read_text().strip()
    if _mode not in ('error','timeout','term','kill'):raise ValueError('Unknown diagnostic fault')
    _source=_Path('/workspace/server.py');_raw=_source.read_bytes()
    if len(_raw)>131072 or _hashlib.sha256(_raw).hexdigest()!='e5b8315b60fc235782748ba0e581a1c31ea2549dbb2b8425ec42b6696be0ba1a':
        raise ValueError('Preserve non-frozen source; no fault injected')
    _source.write_bytes(_raw+('\n# silverhill diagnostic partial reset '+_mode+'\n').encode())
    print('SILVERHILL_EXPECTED_RESET_FAULT:'+_mode,flush=True)
    if _mode=='error':raise RuntimeError('Expected diagnostic reset failure')
    _time.sleep(75)
    raise RuntimeError('Diagnostic helper wait deadline reached')
'''
WATCHDOG = r'''
import importlib.util,signal
from pathlib import Path
signal.signal(signal.SIGALRM,signal.SIG_DFL);signal.alarm(420)
path=Path(__file__).with_name('workspace_control.py')
spec=importlib.util.spec_from_file_location('bounded_native_fault_control',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.main()
'''


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_base(directory):
    path = directory / 'native_service_controls.py'
    raw = path.read_bytes()
    if digest(raw) != BASE_HASH:
        raise ValueError('Frozen pilot harness differs')
    module = types.ModuleType('native_reset_fault_base')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def diagnostic_source(raw):
    if digest(raw) != CORE_HASHES['reset_source.py']:
        raise ValueError('Frozen production reset helper differs')
    return FAULT_PREFIX.encode() + b'\n' + raw


def partial_hash(raw, mode):
    if mode not in MODES:
        raise ValueError('Unknown fault case')
    return digest(raw + ('\n# silverhill diagnostic partial reset ' + mode + '\n').encode())


def process_record(pid, proc=Path('/proc')):
    directory = proc / str(pid)
    command = (directory / 'cmdline').read_bytes()
    status = (directory / 'status').read_text().splitlines()
    parent = int(next(row.split(':', 1)[1] for row in status if row.startswith('PPid:')))
    # Field 22 is starttime. comm may contain spaces/parentheses.
    start = (directory / 'stat').read_text().rsplit(')', 1)[1].split()[19]
    return {'pid': pid, 'parent': parent, 'start': start, 'command': command}


def matching_child(parent_pid, expected, proc=Path('/proc')):
    found = []
    for directory in proc.iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            row = process_record(int(directory.name), proc)
        except (FileNotFoundError, ProcessLookupError):
            continue
        if row['parent'] == parent_pid and row['command'].rstrip(b'\0').split(b'\0') == expected:
            found.append(row)
    if len(found) != 1:
        raise ValueError('Expected exactly one direct diagnostic reset worker; no signal sent')
    return found[0]


def reset_worker(daemon_pid, controller, proc=Path('/proc')):
    expected = [b'/usr/bin/python3', b'-I', b'-B', controller.as_posix().encode(),
        b'--worker', b'1', b'reset-source', b'secretbin']
    return matching_child(daemon_pid, expected, proc)


def wait_process_exit(record, seconds=5):
    deadline = time.monotonic() + seconds
    while True:
        try:current = process_record(record['pid'])
        except (FileNotFoundError, ProcessLookupError):return
        if current['start'] != record['start'] or not current['command']:return
        if time.monotonic() >= deadline:
            raise ValueError('Diagnostic attach client remains active; preserve state for review')
        time.sleep(.1)


def interrupt_worker(record, daemon_pid, controller, signum):
    if signum not in (signal.SIGTERM, signal.SIGKILL):
        raise ValueError('Unexpected diagnostic signal')
    if record != reset_worker(daemon_pid, controller):
        raise ValueError('Worker identity changed; no signal sent')
    # pidfd pins the process identity; no fallback to signalling a reusable PID.
    descriptor = os.pidfd_open(record['pid'])
    try:
        if process_record(record['pid']) != record:
            raise ValueError('Worker changed after pidfd open; no signal sent')
        signal.pidfd_send_signal(descriptor, signum)
    finally:
        os.close(descriptor)


def make_pilot_class(base):
    class FaultPilot(base.Pilot):
        def __init__(self, token, work, raw, store):
            super().__init__(token, work, raw, store)
            self.report.update(scope='native real broker reset faults and cooldown; private network-none fixture',
                diagnostic_reset_prefix=True, listener_flood_tested=False,
                production_reset_sha256=CORE_HASHES['reset_source.py'], fault_results=[])
            self.external_child = None
            self.external_log = None
            self.attach_client = None

        def stop_external_worker(self):
            if self.external_child is not None and self.external_child.poll() is None:
                self.external_child.terminate()
                try:self.external_child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.external_child.kill();self.external_child.wait(timeout=5)
            if self.external_log is not None:self.external_log.close()

        def cleanup(self, original):
            try:self.stop_external_worker()
            except Exception as error:self.report['cleanup_errors'].append(str(error))
            super().cleanup(original)
            if self.attach_client is not None:
                try:wait_process_exit(self.attach_client)
                except Exception as error:self.report['cleanup_errors'].append(str(error))

        def start_daemon(self):
            self.put(base.ROOT / 'controller_watchdog.py', WATCHDOG.encode())
            self.daemon_log = (self.work / 'daemon.log').open('wb')
            self.daemon = subprocess.Popen(['/usr/bin/python3', '-I', '-B', str(base.ROOT / 'controller_watchdog.py')],
                stdin=subprocess.DEVNULL, stdout=self.daemon_log, stderr=subprocess.STDOUT,
                start_new_session=True, env=base.ENV)
            deadline = time.monotonic() + 15
            while not all((base.RPC / f'team{team:03}/control.sock').is_socket() for team in (1, 2)):
                if self.daemon.poll() is not None or time.monotonic() >= deadline:
                    raise ValueError('Bounded native controller did not become ready')
                time.sleep(.1)
            self.owned[base.RPC] = base.RPC.lstat().st_ino
            for team in (1, 2):
                directory = base.RPC / f'team{team:03}'
                self.rpc_inodes[directory] = directory.lstat().st_ino
                self.rpc_inodes[directory / 'control.sock'] = (directory / 'control.sock').lstat().st_ino

        def host_rpc(self, action, ok=True):
            if action not in ('start', 'stop', 'status', 'reset-source'):
                raise ValueError('Unexpected diagnostic action')
            delay = self.last_request.get(1, 0) + 1.1 - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(125)
                client.connect(str(base.RPC / 'team001/control.sock'))
                client.sendall((action + ' secretbin\n').encode());client.shutdown(socket.SHUT_WR)
                data = bytearray()
                while True:
                    part = client.recv(4096)
                    if not part:
                        break
                    data.extend(part)
                    if len(data) > 65536:
                        raise ValueError('Control response exceeds limit')
            self.last_request[1] = time.monotonic()
            result = json.loads(data)
            if set(result) != {'ok', 'output'} or type(result['ok']) is not bool or not isinstance(result['output'], str) \
                    or result['ok'] is not ok:
                raise ValueError('Unexpected control response: ' + str(result)[-1000:])
            return result['output']

        def mode_file(self, mode):
            if mode not in MODES:
                raise ValueError('Unknown fault mode')
            path = base.ROOT / 'releases/secretbin/.silverhill-fault-mode'
            self.put(path, (mode + '\n').encode())
            return path

        def check_listener_limit(self):
            delay = self.last_request.get(1, 0) + 1.1 - time.monotonic()
            if delay > 0:time.sleep(delay)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as first:
                first.settimeout(3);first.connect(str(base.RPC / 'team001/control.sock'))
                first.sendall(b'status secretbin\n')
                # Hold exactly one harmless request open; this is not a flood.
                time.sleep(.1)
                rejected = False
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as extra:
                    extra.settimeout(.5);extra.connect(str(base.RPC / 'team001/control.sock'))
                    try:
                        extra.sendall(b'status secretbin\n');extra.shutdown(socket.SHUT_WR)
                        rejected = extra.recv(4096) == b''
                    except (ConnectionResetError, BrokenPipeError):
                        rejected = True
                first.shutdown(socket.SHUT_WR)
                data = bytearray()
                while True:
                    part = first.recv(4096)
                    if not part:break
                    data.extend(part)
                    if len(data) > 65536:raise ValueError('Diagnostic response exceeded bound')
                result = json.loads(data)
                if not rejected or result.get('ok') is not True or \
                        json.loads(result['output']) != {'service': 'secretbin', 'running': True}:
                    raise ValueError('Listener did not reject only the excess request')
            self.last_request[1] = time.monotonic()
            self.host_rpc('status')
            self.report['listener_excess_request_rejection_tested'] = True
            self.passed('listener rejects one excess same-team request and serves the valid request and next status normally')

        def clear_mode(self, path):
            if path.is_symlink() or path.read_bytes() != self.owned_files[path]:
                raise ValueError('Diagnostic mode changed; preserve')
            path.unlink();del self.owned_files[path]

        def helper_info(self):
            name = self.broker.reset_helper_name('silverhill-team001-secretbin')
            found = self.command(['inspect', name], check=False)
            if found.returncode:
                self.command(['info', '--format', '{{.ServerVersion}}'])
                return None
            info = json.loads(found.stdout)[0]
            base.ownership(info, name, self.reset_image, self.token, True)
            return info

        def wait_for_fault(self, mode, thread):
            deadline = time.monotonic() + 25
            while thread.is_alive() and time.monotonic() < deadline:
                helper = self.helper_info()
                if helper is not None and helper['State']['Running']:
                    text = self.command(['logs', '--tail', '5', helper['Id']], check=True).stdout
                    if 'SILVERHILL_EXPECTED_RESET_FAULT:' + mode in text:
                        if not self.info('silverhill-team001-workspace')['State']['Paused']:
                            raise ValueError('Workspace was not paused during reset fault')
                        return
                thread.join(.1)
            raise ValueError('Fault helper/pause was not observed; no interrupt sent')

        def check_fault(self, mode, raw, apps, records):
            self.wait_cooldown(1)
            path = self.mode_file(mode)
            result = {}
            def request():
                try:result['output'] = self.host_rpc('reset-source', ok=False)
                except BaseException as error:result['error'] = error
            if mode == 'kill':
                # Direct production worker, with a private log rather than an RPC
                # pipe inherited by docker attach. This allows immediate recovery
                # of the still-running helper after its owning worker is killed.
                self.external_log = (self.work / 'kill-worker.log').open('xb')
                self.external_child = subprocess.Popen(['/usr/bin/python3', '-I', '-B',
                    str(base.ROOT / 'workspace_control.py'), '--worker', '1', 'reset-source', 'secretbin'],
                    stdin=subprocess.DEVNULL, stdout=self.external_log, stderr=subprocess.STDOUT,
                    start_new_session=True, env=base.ENV)
                observer = types.SimpleNamespace(is_alive=lambda:self.external_child.poll() is None,
                    join=lambda seconds:time.sleep(seconds))
                self.wait_for_fault(mode, observer)
                record = reset_worker(os.getpid(), base.ROOT / 'workspace_control.py')
                if record['pid'] != self.external_child.pid:
                    raise ValueError('Direct diagnostic worker differs; no signal sent')
                self.attach_client = matching_child(record['pid'],
                    [word.encode() for word in self.broker.DOCKER + ['start', '--attach',
                        self.broker.reset_helper_name(apps[1])]])
                interrupt_worker(record, os.getpid(), base.ROOT / 'workspace_control.py', signal.SIGKILL)
                if self.external_child.wait(timeout=5) != -signal.SIGKILL:
                    raise ValueError('Direct worker SIGKILL was not observed')
                result['output'] = 'Direct owned production reset worker exited with status -9'
                self.stop_external_worker()
                thread = None
            else:
                thread = threading.Thread(target=request, daemon=True);thread.start()
            if mode != 'error':
                if mode != 'kill':self.wait_for_fault(mode, thread)
            if mode == 'term':
                record = reset_worker(self.daemon.pid, base.ROOT / 'workspace_control.py')
                interrupt_worker(record, self.daemon.pid, base.ROOT / 'workspace_control.py', signal.SIGTERM)
            if thread is not None:
                thread.join(125)
                if thread.is_alive():raise ValueError('Reset RPC did not return within diagnostic deadline')
            if 'error' in result:raise result['error']
            if mode == 'error' and 'Expected diagnostic reset failure' not in result['output']:
                raise ValueError('Expected helper failure was not visible')
            if mode == 'timeout' and 'timed out' not in result['output']:
                raise ValueError('Expected helper timeout was not visible')
            if mode == 'term' and 'Operation interrupted' not in result['output']:
                raise ValueError('Expected worker interruption was not visible')
            if self.info(apps[1])['State']['Running']:
                raise ValueError('Failed reset automatically restarted the application')
            paused = self.info('silverhill-team001-workspace')['State']['Paused']
            helper = self.helper_info()
            journal = base.LOCKS / 'team001-workspace-pause.json'
            if mode == 'kill':
                if helper is None or not helper['State']['Running'] or not paused or not journal.exists():
                    raise ValueError('Hard-kill leftover state was not observed; do not claim recovery')
            else:
                if helper is not None or paused or journal.exists():
                    raise ValueError('Normal error/timeout/TERM cleanup did not finish')
                if self.source_hash('silverhill-team001-workspace', '/workspace/challenges/secretbin/server.py') != partial_hash(raw, mode):
                    raise ValueError('Expected partial source was not retained visibly')
            self.api(apps[2], records[2], 'read')
            if self.source_hash(apps[2], '/workspace/server.py') != base.SOURCE_HASH:
                raise ValueError('Neighbor source changed during fault')
            self.clear_mode(path)
            self.wait_cooldown(1)
            self.host_rpc('reset-source')
            if mode == 'kill':wait_process_exit(self.attach_client)
            if self.info(apps[1])['State']['Running']:
                raise ValueError('Recovery reset started an originally stopped app')
            if self.helper_info() is not None or self.info('silverhill-team001-workspace')['State']['Paused'] or journal.exists():
                raise ValueError('Recovery left a helper or paused workspace')
            if self.source_hash('silverhill-team001-workspace', '/workspace/challenges/secretbin/server.py') != base.SOURCE_HASH:
                raise ValueError('Recovery reset did not restore frozen source')
            self.wait_cooldown(1);self.host_rpc('start')
            for team in (1, 2):self.api(apps[team], records[team], 'read')
            self.report['fault_results'].append({'mode': mode, 'failed_app_stayed_stopped': True,
                'partial_source_injected': True, 'own_data_and_neighbor_verified_after_recovery': True,
                'explicit_recovery_restored_source': True, 'hard_kill_leftovers_observed': mode == 'kill',
                'orphan_attach_exit_verified': mode == 'kill'})
            self.passed('native ' + mode + ' fault stays visible/stopped; explicit reset/start restores source and retains both teams data')

        def run(self):
            self.reset_image = RESET_IMAGE
            self.report.update(reset_image=RESET_IMAGE, reset_image_retained=True, image_builds=0,
                controller_hard_deadline_seconds=420, fixture_lifetime_seconds=600)
            self.install()
            raw = None
            for team in (1, 2):
                found = self.one_shot(self.create('seed', team), binary=True)
                if digest(found) != base.SOURCE_HASH or raw is not None and found != raw:
                    raise ValueError('Frozen source differs')
                raw = found
            self.put(base.ROOT / 'releases/secretbin/server.py', raw)
            self.start_daemon()
            apps = {team: self.create('app', team) for team in (1, 2)}
            records = {team: {'username': 'faults_' + self.token, 'password': secrets.token_hex(16),
                'marker': f'fault-team{team}-' + self.token} for team in (1, 2)}
            for team in (1, 2):
                self.command(['start', self.create('workspace', team)])
                self.expected[self.broker.reset_helper_name(apps[team])] = (RESET_IMAGE, True)
                self.rpc(team, 'start');self.api(apps[team], records[team], 'seed')
            self.wait_cooldown(1);self.host_rpc('start')
            output = self.host_rpc('stop', ok=False)
            if 'Please wait 15 seconds' not in output or not self.info(apps[1])['State']['Running']:
                raise ValueError('Real mutation cooldown rejection failed or changed application state')
            self.passed('real broker rejects a second mutation inside its unchanged 15-second cooldown without stopping the app')
            self.check_listener_limit()
            for mode in MODES:self.check_fault(mode, raw, apps, records)
            self.store.verify()
            self.report['interrupted_reset_recovery_tested'] = True

    return FaultPilot


def main(*, pilot_factory=None, report_prefix='native-reset-faults',
        success_status='passed-native-reset-faults-and-cooldown', entry_path=None,
        diagnostic_reset=True):
    if (report_prefix,success_status) not in {
            ('native-reset-faults','passed-native-reset-faults-and-cooldown'),
            ('native-rpc-pipe','passed-native-rpc-pipe-recovery'),
            ('native-common-ssh','passed-native-common-ssh')}:
        raise ValueError('Unexpected fixed native acceptance mode')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if sys.platform != 'linux' or os.geteuid() != 0 or platform.machine() not in ('aarch64', 'arm64') \
            or args.expected_host != 'hack0n2025-vm' or socket.gethostname() != args.expected_host:
        raise ValueError('Reviewed root ARM64 host hack0n2025-vm required')
    if not hasattr(os, 'pidfd_open') or not hasattr(signal, 'pidfd_send_signal'):
        raise ValueError('pidfd signalling is required; no reusable-PID fallback')
    directory = Path(__file__).resolve().parent
    base = load_base(directory);raw = base.bundle(directory)
    if any(digest(raw[name]) != expected for name, expected in CORE_HASHES.items()):
        raise ValueError('Frozen production core differs')
    controller = base.load('workspace_control.py', raw['workspace_control.py'], directory / 'workspace_control.py')
    controller.require_worker_wait()
    runtime = base.load('workspace_runtime.py', raw['workspace_runtime.py'], directory / 'workspace_runtime.py')
    runtime.verify()
    for path in (base.DEPLOY, base.DEPLOY / 'reports', base.DEPLOY / 'storage.py'):base.trusted(path)
    storage_raw = (base.DEPLOY / 'storage.py').read_bytes()
    if digest(storage_raw) != base.STORAGE_HASH:raise ValueError('Storage helper differs')
    storage = base.load('storage.py', storage_raw, base.DEPLOY / 'storage.py')
    store = storage.Store.load(base.STATE)
    if store.plan['host'] != 'azure-ws-pilot' or {row['name'] for row in store.plan['volumes']} != \
            {base.volume(t, r) for t in (1, 2) for r in ('source', 'data')} or any(row['size_mib'] != 64 for row in store.plan['volumes']):
        raise ValueError('Existing bounded two-team pilot storage differs')
    store.verify();store.no_containers()
    FaultPilot = make_pilot_class(base) if pilot_factory is None else pilot_factory(base)
    if diagnostic_reset:raw['reset_source.py'] = diagnostic_source(raw['reset_source.py'])
    probe = FaultPilot('preflight', base.DEPLOY, raw, store)
    original = set(probe.command(['ps', '-aq', '--no-trunc']).stdout.split())
    if len(original) != 46 or probe.command(['ps', '-q']).stdout.strip():
        raise ValueError('Expected 46 stopped originals and no running containers')
    for path in (base.ROOT, base.CLIENT, base.RPC, base.LOCKS):
        if path.exists() or path.is_symlink():raise ValueError('Existing deployment/control state; preserve: ' + str(path))
    for path in (base.ROOT.parent, base.CLIENT.parent, base.RPC.parent):base.trusted(path)
    for team in (1, 2):
        for suffix in ('secretbin', 'workspace', 'secretbin-reset-helper'):
            name = f'silverhill-team{team:03}-' + suffix
            if probe.command(['inspect', name], check=False).returncode == 0:
                raise ValueError('Existing canonical fixture container; preserve: ' + name)
    for image in (base.APP, base.SHELL, RESET_IMAGE):
        info = json.loads(probe.command(['image', 'inspect', image]).stdout)[0]
        if info['Id'] != image or info['Architecture'] != 'arm64' or info['Os'] != 'linux':
            raise ValueError('Existing frozen native image differs')
        if image != RESET_IMAGE and (info['Config'].get('User') != '1000:1000' or info['Config'].get('Volumes')):
            raise ValueError('Application/workspace image restrictions differ')
    base.verify_reset(json.loads(probe.command(['image', 'inspect', RESET_IMAGE]).stdout)[0],
        json.loads(probe.command(['image', 'inspect', base.APP]).stdout)[0], RESET_IMAGE_ATTEMPT)
    print('Preflight passed: native frozen images/runtime, bounded storage, no active fixture, 46 stopped originals.', flush=True)
    if not args.apply:
        print('Read-only preflight. --apply runs private reset faults and cooldown checks.');return 0
    token = secrets.token_hex(8);work = base.DEPLOY / 'reports' / (report_prefix + '-' + token)
    work.mkdir(mode=0o700)
    (work / 'runner.py').write_bytes(Path(entry_path or __file__).resolve().read_bytes())
    (work / 'manifest.json').write_text(json.dumps({name: digest(value) for name, value in raw.items()}, indent=2) + '\n')
    pilot = FaultPilot(token, work, raw, store)
    print('Private report: ' + str(work / 'report.json'), flush=True)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):signal.signal(sig, base.interrupted)
    signal.alarm(480)
    try:
        pilot.run();pilot.report['status'] = success_status
    except BaseException as error:
        pilot.report['status'] = 'failed';pilot.report['failures'].append(type(error).__name__ + ': ' + str(error))
        if isinstance(error, subprocess.CalledProcessError):pilot.report['operation_stderr'] = (error.stderr or '')[-2000:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        if pilot.report['cleanup_errors']:pilot.report['status'] = 'failed-cleanup'
        (work / 'report.json').write_text(json.dumps(pilot.report, indent=2) + '\n')
    print(json.dumps(pilot.report, indent=2), flush=True);print('Report: ' + str(work / 'report.json'))
    return 0 if pilot.report['status'] == success_status else 1


if __name__ == '__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + str(error), file=sys.stderr);raise SystemExit(1)
