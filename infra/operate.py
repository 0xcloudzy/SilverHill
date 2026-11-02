"""Bounded organizer operations for generated rehearsal projects; Linux/Docker host only."""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import tarfile
import time
import uuid
from pathlib import Path

TABLES = ['registration_team', 'scoring_capture', 'scoring_flag', 'scoring_statuscheck', 'scoring_checkertask']


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def project(path):
    path = path.resolve()
    manifest = json.loads((path / 'config/manifest.json').read_text())
    if manifest.get('purpose') != 'diagnostic-only' or manifest['project'] != path.name:
        raise ValueError('This operation accepts generated diagnostic projects only.')
    if not re.fullmatch(r'silverhill-rehearsal-[a-z0-9-]+', path.name):
        raise ValueError('Unexpected project name')
    return path, manifest, ['docker', 'compose', '--project-directory', str(path),
                            '--project-name', manifest['project'], '-f', str(path / 'compose.yaml')]


def status(dc):
    return json.loads(subprocess.check_output(dc + ['exec', '-T', 'web', 'python', '/demo/status.py']))


def counts_sql():
    return 'SELECT json_build_object(' + ','.join(
        f"'{table}', (SELECT count(*) FROM {table})" for table in TABLES) + ');\n'


def backup(path, manifest, dc):
    destination = path / 'backups' / datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination.mkdir(parents=True, mode=0o700)
    snapshot = subprocess.Popen(dc + ['exec', '-T', 'db', 'psql', '-X', '-qAt', '-U', 'faustdemo',
        '-d', 'faustdemo', '-v', 'ON_ERROR_STOP=1'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        snapshot.stdin.write('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;\nSELECT pg_export_snapshot();\n')
        snapshot.stdin.flush()
        snapshot_id = snapshot.stdout.readline().strip()
        if not re.fullmatch(r'[0-9A-Fa-f]+-[0-9A-Fa-f]+-[0-9]+', snapshot_id):
            raise RuntimeError('No valid PostgreSQL snapshot ID received')
        snapshot.stdin.write(counts_sql())
        snapshot.stdin.flush()
        counts = json.loads(snapshot.stdout.readline())
        with (destination / 'database.dump').open('wb') as output:
            run(dc + ['exec', '-T', 'db', 'pg_dump', '-U', 'faustdemo', '-d', 'faustdemo',
                      '-Fc', '--no-owner', '--no-acl', f'--snapshot={snapshot_id}'],
                stdin=subprocess.DEVNULL, stdout=output)
    finally:
        if snapshot.poll() is None:
            try:
                snapshot.communicate('ROLLBACK;\n', timeout=15)
            except subprocess.TimeoutExpired:
                snapshot.kill()
                snapshot.wait()
    with tarfile.open(destination / 'config.tar.gz', 'w:gz') as archive:
        for name in ['.env', 'compose.yaml', 'config']:
            for candidate in [path / name] + (list((path / name).rglob('*')) if (path / name).is_dir() else []):
                if candidate.is_symlink():
                    raise ValueError('Refusing symlinks in deployment backup')
            archive.add(path / name, arcname=name)
    (destination / 'metadata.json').write_text(json.dumps(dict(manifest=manifest, counts=counts,
        snapshot_consistent=True, images_exported=False), indent=2) + '\n')
    names = ['database.dump', 'config.tar.gz', 'metadata.json']
    (destination / 'SHA256SUMS').write_text(''.join(
        f'{hashlib.file_digest((destination / name).open("rb"), "sha256").hexdigest()}  {name}\n'
        for name in names))
    for candidate in destination.iterdir():
        candidate.chmod(0o600)
    print(json.dumps({'backup': str(destination), 'snapshot_consistent': True, 'counts': counts}))
    return destination


def restore_check(destination):
    for line in (destination / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        if name not in {'database.dump', 'config.tar.gz', 'metadata.json'}:
            raise ValueError('Unexpected backup filename')
        with (destination / name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Backup checksum mismatch: {name}')
    metadata = json.loads((destination / 'metadata.json').read_text())
    scratch = 'silverhill-restore-' + uuid.uuid4().hex[:12]
    container = subprocess.check_output(['docker', 'run', '-d', '--name', scratch,
        '--label', 'silverhill.purpose=restore-check', '--network', 'none', '--memory', '512m',
        '--pids-limit', '128', '--tmpfs', '/var/lib/postgresql/data:rw,size=512m',
        '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', metadata['manifest']['images']['postgres']], text=True).strip()
    try:
        for _ in range(60):
            ready = subprocess.run(['docker', 'exec', container, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres'],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if ready.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError('Scratch PostgreSQL did not become ready')
        run(['docker', 'exec', container, 'createdb', '-U', 'postgres', 'restore_check'])
        with (destination / 'database.dump').open('rb') as stream:
            run(['docker', 'exec', '-i', container, 'pg_restore', '-U', 'postgres', '-d', 'restore_check',
                 '--exit-on-error', '--no-owner', '--no-acl'], stdin=stream)
        actual = json.loads(subprocess.check_output(['docker', 'exec', '-i', container, 'psql',
            '-X', '-qAt', '-U', 'postgres', '-d', 'restore_check', '-v', 'ON_ERROR_STOP=1'],
            input=counts_sql(), text=True))
        if actual != metadata['counts']:
            raise RuntimeError(f'Restored row counts differ: {actual}')
        result = dict(restore_verified=True, network='none', counts=actual)
        (destination / 'restore-result.json').write_text(json.dumps(result, indent=2) + '\n')
        (destination / 'restore-result.json').chmod(0o600)
        print(json.dumps(result))
    finally:
        run(['docker', 'rm', '-f', container], stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, required=True)
    parser.add_argument('action', choices=['status', 'backup', 'restore-check', 'stop'])
    args = parser.parse_args()
    path, manifest, dc = project(args.project_dir)
    if args.action == 'status':
        print(json.dumps(status(dc), indent=2))
    elif args.action == 'stop':
        run(dc + ['stop', '--timeout', '20'])
    else:
        destination = backup(path, manifest, dc)
        if args.action == 'restore-check':
            restore_check(destination)
