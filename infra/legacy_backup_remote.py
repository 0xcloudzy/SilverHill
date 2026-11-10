"""Backup-only helper: never removes/starts old containers, images or data.

Executed in memory through an authenticated SSH connection. Private metadata
stays in one fresh root-owned backup journal; archive bytes stream off-host.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
BASE = Path('/var/backups/silverhill')
ALLOWED = {
    '/home/hackon0013/CTFd', '/home/hackon0013/CTFd/.data/CTFd/logs',
    '/home/hackon0013/CTFd/.data/CTFd/uploads', '/home/hackon0013/CTFd/.data/mysql',
    '/home/hackon0013/CTFd/.data/redis', '/home/hackon0013/CTFd/certs',
    '/home/hackon0013/CTFd/conf/nginx', '/home/hackon0013/CTFd/conf/nginx/fullchain.pem',
    '/home/hackon0013/CTFd/conf/nginx/http.conf', '/home/hackon0013/CTFd/conf/nginx/privkey.pem',
    '/home/hackon0013/hack0n-2025/Web/best-cybersec-resources/ques/app',
    '/var/lib/docker/volumes/cc8eac25305cf543df05ca99bee0a00c299152698cb2a5be7dc68151e5b2889a/_data',
}


def command(words, timeout=60):
    return subprocess.check_output(list(map(str, words)), text=True, timeout=timeout)


def save(folder, state):
    tmp = folder / 'state.next'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as handle:
        json.dump(state, handle); handle.flush(); os.fsync(handle.fileno())
    os.replace(tmp, folder / 'state.json')


def trusted(path):
    for p in (path, *path.parents):
        info = p.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Untrusted backup journal path')


def normalized(rows):
    rows = json.loads(json.dumps(rows))
    for row in rows:
        row['Mounts'] = sorted(row.get('Mounts', []), key=lambda x: json.dumps(x, sort_keys=True))
    return sorted(rows, key=lambda x: x['Id'])


def normalized_images(rows):
    rows = json.loads(json.dumps(rows))
    for row in rows:
        for key in ('RepoTags', 'RepoDigests'):
            if isinstance(row.get(key), list): row[key].sort()
    return sorted(rows, key=lambda x: x['Id'])


def inventory():
    ids = sorted(command(DOCKER + ['ps', '-aq', '--no-trunc']).split())
    if len(ids) != 46:
        raise ValueError('Expected exactly the 46 reviewed old containers')
    rows = json.loads(command(DOCKER + ['inspect', '--size', *ids]))
    if any(r['State']['Running'] or r['State'].get('Paused') or r['State'].get('Restarting') for r in rows):
        raise ValueError('All old containers must remain stopped')
    return normalized(rows)


def mount_roots(rows):
    found = {m['Source'] for r in rows for m in r['Mounts']}
    if found - (ALLOWED | {'/var/run/docker.sock'}):
        raise ValueError('Unreviewed container mount source')
    paths = []
    for name in sorted(found - {'/var/run/docker.sock'}, key=lambda x: (len(Path(x).parts), x)):
        path = Path(name)
        if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.resolve() != path:
            raise ValueError('Mount source changed type/resolution; review before backup')
        if not any(path.is_relative_to(parent) for parent in paths):
            paths.append(path)
    return [str(p) for p in paths]


def fresh(folder):
    rows = inventory()
    images = sorted({r['Image'] for r in rows})
    if len(images) != 20:
        raise ValueError('Expected the reviewed 20 original images')
    details = json.loads(command(DOCKER + ['image', 'inspect', *images]))
    roots = mount_roots(rows)
    disk = shutil.disk_usage('/var/lib/docker')
    needed = 2 * sum(r.get('SizeRw', 0) for r in rows)
    if disk.free - needed < max(2 * 1024**3, disk.total // 10):
        raise ValueError('Insufficient VM reserve for small writable-layer snapshots')
    for parent in (BASE.parent, *BASE.parent.parents):
        trusted(parent)
    BASE.mkdir(mode=0o700, exist_ok=True); trusted(BASE)
    folder.mkdir(mode=0o700)
    nets = sorted({name for r in rows for name in r['NetworkSettings']['Networks']})
    volumes = sorted({m['Name'] for r in rows for m in r['Mounts'] if m['Type'] == 'volume'})
    state = dict(session=folder.name, phase='inventoried', containers=rows,
                 original_images=details, data_roots=roots,
                 runtime_dependencies=['/var/run/docker.sock'] if '/var/run/docker.sock' in {m['Source'] for r in rows for m in r['Mounts']} else [],
                 networks=json.loads(command(DOCKER + ['network', 'inspect', *nets])) if nets else [],
                 volumes=json.loads(command(DOCKER + ['volume', 'inspect', *volumes])) if volumes else [],
                 snapshots=[], streams={}, docker_version=command(DOCKER + ['version']),
                 daemon_config=Path('/etc/docker/daemon.json').read_text() if Path('/etc/docker/daemon.json').exists() else None)
    save(folder, state)
    return state


def unchanged(state):
    if inventory() != state['containers'] or mount_roots(state['containers']) != state['data_roots']:
        raise ValueError('Original containers or mount roots changed; preserve all backup state')
    current = json.loads(command(DOCKER + ['image', 'inspect', *[r['Id'] for r in state['original_images']]]))
    if normalized_images(current) != normalized_images(state['original_images']):
        raise ValueError('Original image identity/configuration changed')


def snapshots(folder, state):
    unchanged(state)
    if state['snapshots'] or state['phase'] != 'inventoried':
        raise ValueError('Snapshot attempt exists; inspect rather than blindly rerun')
    for index, row in enumerate(state['containers']):
        tag = 'silverhill-legacy-backup:' + folder.name + '-%03d' % index
        check = subprocess.run(DOCKER + ['image', 'inspect', tag], capture_output=True, timeout=30)
        if check.returncode == 0:
            raise ValueError('Snapshot tag already exists; preserve')
        command(DOCKER + ['info', '--format', '{{.ServerVersion}}'])
        # A commit preserves writable filesystem changes and image configuration.
        # It never starts the stopped container and does not include mount data.
        state['pending_snapshot'] = dict(container=row['Id'], tag=tag); save(folder, state)
        command(DOCKER + ['commit', '--change',
            'LABEL silverhill.legacy-backup=' + folder.name, row['Id'], tag], timeout=180)
        # Read structured metadata by the unique recorded tag. Human CLI stdout
        # may include version-dependent notices alongside an image ID.
        info = json.loads(command(DOCKER + ['image', 'inspect', tag]))[0]
        identity = info['Id']
        if not re.fullmatch('sha256:[0-9a-f]{64}', identity) or info['Config'].get('Labels', {}).get('silverhill.legacy-backup') != folder.name:
            raise ValueError('Snapshot image identity differs')
        state['snapshots'].append(dict(container=row['Id'], image=identity, tag=tag, inspection=info))
        state.pop('pending_snapshot')
        save(folder, state)
    unchanged(state)
    state['phase'] = 'snapshotted'; save(folder, state)


class HashedOutput:
    def __init__(self):
        self.digest = hashlib.sha256(); self.count = 0

    def write(self, data):
        sys.stdout.buffer.write(data); self.digest.update(data); self.count += len(data)
        return len(data)

    def flush(self):
        sys.stdout.buffer.flush()


def stream(folder, state, kind):
    unchanged(state)
    if len(state['snapshots']) != 46:
        raise ValueError('Complete snapshot inventory required')
    if kind == 'images':
        refs = {r['Id'] for r in state['original_images']} | {r['image'] for r in state['snapshots']}
        words = DOCKER + ['image', 'save', *sorted(refs)]
    else:
        words = ['/usr/bin/tar', '--create', '--file=-', '--numeric-owner', '--acls', '--xattrs',
                 '--sparse', '--one-file-system', '--directory=/', '--', *[p.lstrip('/') for p in state['data_roots']]]
    target = HashedOutput()
    with tempfile.TemporaryFile() as errors:
        child = subprocess.Popen(words, stdout=subprocess.PIPE, stderr=errors)
        try:
            with gzip.GzipFile(fileobj=target, mode='wb', compresslevel=1, mtime=0) as zipped:
                while True:
                    chunk = child.stdout.read(1024 * 1024)
                    if not chunk: break
                    zipped.write(chunk)
            if child.wait(timeout=60) != 0:
                raise ValueError(kind + ' exporter failed; preserve partial backup and inspect privately')
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    child.kill(); child.wait(timeout=5)
    target.flush()
    receipt = dict(name=kind + '.tar.gz', sha256=target.digest.hexdigest(), bytes=target.count)
    state['streams'][kind] = receipt; save(folder, state)
    print('SILVERHILL_STREAM ' + json.dumps(receipt), file=sys.stderr, flush=True)


def main():
    p = argparse.ArgumentParser(); p.add_argument('action', choices=('inventory', 'snapshots', 'images', 'data', 'metadata', 'verify'))
    p.add_argument('session'); a = p.parse_args()
    if not re.fullmatch(r'legacy-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}', a.session):
        raise ValueError('Invalid backup session')
    if os.geteuid() != 0 or socket.gethostname() != 'hack0n2025-vm':
        raise ValueError('Use root only on the reviewed VM')
    def expired(signum, frame):
        raise TimeoutError('Backup action deadline exceeded; preserve state')
    signal.signal(signal.SIGALRM, expired); signal.alarm(7200)
    os.umask(0o077); os.nice(10)
    folder = BASE / a.session
    if a.action == 'inventory':
        if folder.exists() or folder.is_symlink(): raise ValueError('Existing backup journal preserved')
        state = fresh(folder)
    else:
        trusted(folder); trusted(folder / 'state.json')
        state = json.loads((folder / 'state.json').read_text())
        if state['session'] != a.session: raise ValueError('Journal session differs')
        if a.action == 'snapshots': snapshots(folder, state)
        elif a.action in ('images', 'data'): stream(folder, state, a.action); return
        elif a.action == 'verify': unchanged(state)
    print(json.dumps(state))


if __name__ == '__main__':
    main()
