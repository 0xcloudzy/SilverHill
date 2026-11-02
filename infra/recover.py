"""Recover a private diagnostic backup into a fresh project and verify DB/web/static.

Does not start the game clock, engine workers or in-memory diagnostic targets.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath
from operate import counts_sql, project, run


def recover(backup, out, port):
    if not re.fullmatch(r'silverhill-rehearsal-[a-z0-9-]+', out.name) or not 1024<=port<=65535:
        raise ValueError('Use a fresh silverhill-rehearsal-<label> directory and nonprivileged port')
    allowed = {'database.dump', 'config.tar.gz', 'metadata.json'}
    verified = set()
    for line in (backup / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        if name not in allowed:
            raise ValueError('Unexpected backup member')
        with (backup / name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Checksum mismatch: {name}')
        verified.add(name)
    if verified != allowed:
        raise ValueError('Incomplete backup checksum manifest')
    metadata = json.loads((backup / 'metadata.json').read_text())
    for image in metadata['manifest']['images'].values():
        run(['docker', 'image', 'inspect', '--format', '{{.Id}}', image], stdout=subprocess.DEVNULL)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    with tarfile.open(backup / 'config.tar.gz') as archive:
        members = archive.getmembers()
        if sum(member.size for member in members) > 20*1024*1024:
            raise ValueError('Configuration archive exceeds 20 MiB')
        for member in members:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or path.parts[0] not in {'.env', 'compose.yaml', 'config'}:
                raise ValueError('Unsafe archive path')
            if not member.isfile() and not member.isdir():
                raise ValueError('Refusing links/devices in restore archive')
        archive.extractall(out, filter='data')
    manifest_path = out / 'config/manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest.update(project=out.name, port=port)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    compose_path = out / 'compose.yaml'
    compose = json.loads(compose_path.read_text())
    compose['name'] = out.name
    compose['services']['proxy']['ports'] = [f'127.0.0.1:{port}:80']
    compose_path.write_text(json.dumps(compose, indent=2) + '\n')
    (out / 'config').chmod(0o755)
    for file in (out / 'config').iterdir():
        if file.is_file():
            file.chmod(0o644)
    (out / '.env').chmod(0o600)
    _, _, dc = project(out)
    run(dc + ['config', '--quiet'])
    run(dc + ['up', '-d', '--wait', 'db'])
    with (backup / 'database.dump').open('rb') as stream:
        run(dc + ['exec', '-T', 'db', 'pg_restore', '-U', 'faustdemo', '-d', 'faustdemo',
                  '--exit-on-error', '--no-owner', '--no-acl'], stdin=stream)
    actual = json.loads(subprocess.check_output(dc + ['exec', '-T', 'db', 'psql', '-X', '-qAt',
        '-U', 'faustdemo', '-d', 'faustdemo', '-v', 'ON_ERROR_STOP=1'], input=counts_sql(), text=True))
    if actual != metadata['counts']:
        raise RuntimeError('Recovered counts differ from snapshot')
    run(dc + ['run', '--rm', 'init', 'django-admin', 'collectstatic', '--noinput', '--verbosity', '0'])
    run(dc + ['up', '-d', '--wait', 'web', 'proxy'])
    paths = ['/', '/competition/scoreboard/', '/static/admin/css/base.css']
    codes = {}
    for path in paths:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=10) as response:
            codes[path] = response.status
    result = dict(recovered=True, counts=actual, http_status=codes,
                  game_engine_started=False, real_service_data_restored=False,
                  scope='fresh diagnostic database/web/static project using already-loaded pinned images')
    (out / 'recovery-result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backup', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--port', type=int, default=19092)
    args = parser.parse_args()
    recover(args.backup.resolve(), args.out.expanduser().resolve(), args.port)
