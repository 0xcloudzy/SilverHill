#!/usr/bin/python3
"""Disposable disk-limit/remount pilot. Requires Linux/root and an independent shutdown timer."""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

# The source-only bundle keeps reviewed modules beside this organizer runner.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import storage

HERE = Path(__file__).resolve().parent
HOST = 'pilot-20261102-1'
ROOT = Path(str(storage.BASE / HOST))
IMAGE = 'sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
NAMES = [f'silverhill-team{team:03}-diskprobe' for team in (1, 2, 3)]
DOCKER = storage.DOCKER
REPORT = 'silverhill-storage-pilot-20261102-1-report.json'


def fixture_plan():
    policy = {'teams': {str(team): {'diskprobe': {
        'source_volume': NAMES[team - 1] + '-source',
        'data_volume': NAMES[team - 1] + '-data'}} for team in (1, 2, 3)}}
    return storage.make_plan(policy, HOST, source_mib=64, data_mib=64, inodes=512)


def shutdown_window(text, now):
    fields = dict(line.split('=', 1) for line in text.splitlines() if '=' in line)
    remaining = int(fields.get('USEC', '0')) / 1000000 - now
    if fields.get('MODE') != 'poweroff' or not 300 <= remaining <= 900:
        raise ValueError('Expected a poweroff deadline between 5 and 15 minutes away')


def prerequisites():
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Run only as root on the reviewed Ubuntu development host')
    timer = Path('/run/systemd/shutdown/scheduled')
    if not timer.is_file():
        raise ValueError('Schedule independent shutdown before starting the pilot')
    shutdown_window(timer.read_text(), time.time())
    if ROOT.exists() or ROOT.is_symlink():
        raise ValueError('Preserve existing pilot state; refusing to reuse it')
    manifest = json.loads((HERE / 'manifest.json').read_text())
    expected = {'run_storage_pilot.py', 'storage.py', 'reset_source.py', 'storage_probe.py'}
    if set(manifest) != expected:
        raise ValueError('Unexpected bundle manifest')
    for name, digest in manifest.items():
        path = HERE / name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Storage bundle verification failed')
    storage.command(DOCKER + ['image', 'inspect', IMAGE])
    runtimes = json.loads(storage.command(DOCKER + ['info', '--format', '{{json .Runtimes}}']).stdout)
    if 'runsc' not in runtimes:
        raise ValueError('Expected installed gVisor; no installation or fallback is permitted')
    for name in NAMES:
        for candidate in (name, name + '-reset'):
            if storage.command(DOCKER + ['inspect', candidate], check=False).returncode == 0:
                raise ValueError('Refusing to reuse an existing fixture container')
    for row in fixture_plan()['volumes']:
        if storage.command(DOCKER + ['volume', 'inspect', row['name']], check=False).returncode == 0:
            raise ValueError('Refusing to reuse an existing fixture volume')


def create(team, owned, storage_id):
    name = NAMES[team - 1]
    if name not in owned:
        owned.append(name)  # Include a partial Docker create in scoped cleanup.
    storage.command(DOCKER + ['run', '-d', '--name', name, '--label', 'silverhill.storage=' + storage_id,
        '--pull', 'never', '--runtime', 'runsc',
        '--network', 'none', '--user', '1000:1000', '--read-only', '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges:true', '--memory', '128m', '--cpus', '0.25',
        '--pids-limit', '64', '--restart', 'no', '--log-driver', 'json-file',
        '--log-opt', 'max-size=1m', '--log-opt', 'max-file=1',
        '--mount', f'type=volume,src={name}-source,dst=/workspace,volume-nocopy',
        '--mount', f'type=volume,src={name}-data,dst=/data,volume-nocopy',
        IMAGE, 'python', '-I', '-B', '-c', 'import time; time.sleep(600)'])


def probe(team, action):
    result = storage.command(DOCKER + ['exec', '--user', '1000:1000', NAMES[team - 1],
        'python', '-I', '-B', '-c', (HERE / 'storage_probe.py').read_text(), action, str(team)], timeout=60)
    return json.loads(result.stdout)


def reset(team, storage_id):
    name = NAMES[team - 1]
    storage.command(DOCKER + ['stop', '--timeout', '5', name])
    try:
        storage.command(DOCKER + ['run', '--rm', '--pull', 'never', '--name', name + '-reset',
            '--label', 'silverhill.storage=' + storage_id,
            '--runtime', 'runsc', '--network', 'none', '--read-only', '--cap-drop', 'ALL',
            '--cap-add', 'CHOWN', '--cap-add', 'DAC_OVERRIDE', '--cap-add', 'FOWNER',
            '--security-opt', 'no-new-privileges:true', '--memory', '128m', '--cpus', '0.25',
            '--pids-limit', '64', '--log-driver', 'none',
            '--mount', f'type=volume,src={name}-source,dst=/workspace,volume-nocopy',
            '--mount', f'type=bind,src={ROOT}/release,dst=/seed,readonly',
            '--mount', f'type=bind,src={ROOT}/reset_source.py,dst=/reset_source.py,readonly',
            IMAGE, 'python', '-I', '-B', '/reset_source.py'], timeout=60)
    finally:
        storage.command(DOCKER + ['start', name])


def clean_store(store, expected_root=ROOT):
    """Delete this disposable fixture only, after identity checks and successful unmounts."""
    if store.root != expected_root or expected_root.parent != Path(str(storage.BASE)):
        raise ValueError('Unexpected cleanup target')
    storage.trusted(expected_root, directory=True)
    for row in store.plan['volumes']:
        image, folder = store.paths(row)
        existing = storage.command(DOCKER + ['volume', 'inspect', row['name']], check=False)
        if existing.returncode == 0:
            store.volume(row)
            storage.command(DOCKER + ['volume', 'rm', row['name']])
        if folder.exists() and storage.mount_record(folder):
            storage.check_mount(row, folder, image, store.state['uuids'][row['name']])
            storage.command(['/usr/bin/umount', folder])
    # No image is deleted while any matching loop device still references it.
    loops = json.loads(storage.command(['/usr/sbin/losetup', '--json', '--list',
                                       '--output', 'NAME,BACK-FILE']).stdout)['loopdevices']
    images = {str(store.paths(row)[0]) for row in store.plan['volumes']}
    if any(loop['back-file'] in images for loop in loops):
        raise ValueError('Retaining pilot images: a loop attachment remains')
    shutil.rmtree(expected_root)


def main():
    prerequisites()
    import pwd
    owner = pwd.getpwnam('ubuntu')
    destination = Path(owner.pw_dir) / REPORT
    if destination.exists() or destination.is_symlink():
        raise ValueError('Refusing to overwrite an existing pilot report')
    original = storage.command(DOCKER + ['ps', '-q', '--no-trunc']).stdout.split()
    report = dict(schema_version=1, mode='bounded-storage-remount', status='running',
                  checks=[], failures=[], operation_errors=[], cleanup_errors=[],
                  allocation_mib=384, host_reboot_tested=False, automatic_boot_recovery_tested=False,
                  original_running_containers=len(original), started_unix=time.time())
    store, owned = None, []
    def passed(message):
        report['checks'].append(message); print('PASS:', message, flush=True)
    try:
        store = storage.provision(fixture_plan(), max_total_mib=384)
        report['filesystems'] = store.verify()
        passed('six separate fully allocated ext4 source/data filesystems with finite inode limits')
        (ROOT / 'release').mkdir(mode=0o755)
        (ROOT / 'release/index.html').write_text('SilverHill bounded-storage fixture\n')
        shutil.copyfile(HERE / 'reset_source.py', ROOT / 'reset_source.py')
        (ROOT / 'reset_source.py').chmod(0o600)
        for team in (1, 2, 3):
            create(team, owned, store.state['id']); probe(team, 'seed')
        passed('three non-root gVisor containers write only their own source/data markers')
        for team in (1, 2, 3):
            probe(team, 'fill-blocks')
            probe(team, 'write-source')
            for neighbor in (1, 2, 3):
                if neighbor != team:
                    probe(neighbor, 'write-neighbor')
            probe(team, 'clean-blocks')
        passed('each team reaches data ENOSPC while other teams remain writable; markers survive cleanup')
        report['inode_probe'] = probe(1, 'fill-inodes')
        probe(2, 'write-neighbor'); probe(3, 'write-neighbor')
        probe(1, 'clean-inodes')
        passed('inode exhaustion is enforced independently of blocks; neighboring teams remain writable')
        for team in (1, 2, 3):
            storage.command(DOCKER + ['restart', '--timeout', '5', NAMES[team - 1]])
            probe(team, 'markers')
        passed('all three teams retain edited source and data after container restart')
        for team in (1, 2, 3):
            reset(team, store.state['id']); probe(team, 'reset-markers')
        passed('source-only reset restores starter and preserves all three data markers on disk')
        for name in owned:
            storage.command(DOCKER + ['rm', '-f', name])
        store.detach()
        try:
            store.verify()
        except ValueError:
            pass
        else:
            raise RuntimeError('Unmounted directories incorrectly passed storage verification')
        passed('verification refuses unmounted backing directories')
        store = storage.Store.load(ROOT / 'state.json')
        store.attach()
        for team in (1, 2, 3):
            create(team, owned, store.state['id']); probe(team, 'reset-markers')
        passed('state reload, filesystem detach/reattach and container recreation preserve source/data')
        report['status'] = 'passed'
    except BaseException as error:
        report['status'] = 'failed'; report['failures'].append(f'{type(error).__name__}: {error}')
        if isinstance(error, subprocess.CalledProcessError):
            report['operation_errors'].append(dict(exit_code=error.returncode,
                command=[str(arg) for arg in error.cmd], stdout=(error.stdout or '')[:16384],
                stderr=(error.stderr or '')[:16384]))
    finally:
        for name in reversed(owned):
            for candidate in (name + '-reset', name):
                try:
                    existing = storage.command(DOCKER + ['inspect', candidate], check=False)
                    if existing.returncode == 0:
                        labels = json.loads(existing.stdout)[0]['Config'].get('Labels') or {}
                        if not store or labels.get('silverhill.storage') != store.state['id']:
                            raise ValueError('Refusing cleanup of a container with unexpected ownership')
                        storage.command(DOCKER + ['rm', '-f', candidate])
                except Exception as error:
                    report['cleanup_errors'].append(f'container {candidate}: {error}')
        try:
            if store is None and (ROOT / 'state.json').is_file():
                store = storage.Store.load(ROOT / 'state.json')
            if store:
                clean_store(store)
            elif ROOT.exists():
                raise ValueError('Incomplete storage without a readable journal is retained')
        except Exception as error:
            report['cleanup_errors'].append(f'storage retained for review: {error}')
        try:
            running = set(storage.command(DOCKER + ['ps', '-q', '--no-trunc']).stdout.split())
            report['original_running_containers_preserved'] = set(original) <= running
            if not report['original_running_containers_preserved']:
                report['cleanup_errors'].append('An original container is no longer running')
        except Exception as error:
            report['cleanup_errors'].append(str(error))
        if report['cleanup_errors']:
            report['status'] = 'failed-cleanup'
        report['finished_unix'] = time.time()
        with destination.open('x', encoding='utf-8') as output:
            os.chmod(destination, 0o600); json.dump(report, output, indent=2); output.write('\n')
            output.flush(); os.fsync(output.fileno())
        os.chown(destination, owner.pw_uid, owner.pw_gid)
        print(json.dumps(report, indent=2), flush=True)
        print(f'Report: ~/{REPORT}; independent shutdown timer remains active.', flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    def interrupted(signum, frame):
        raise InterruptedError(f'Storage pilot interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted); signal.signal(signal.SIGINT, interrupted)
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f'Storage pilot refused: {error}', file=sys.stderr)
        raise SystemExit(1)
