"""Prepare a private native lifecycle trial from one checksum-frozen accepted fixture.

Offline only. No Docker/cloud/SSH calls. Original accepted bundle is never edited.
"""
import argparse
import copy
import hashlib
import json
import re
import secrets
import shutil
import tarfile
from pathlib import Path

import event_runtime


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def seal(path):
    save(path / 'bundle-lock.json', {
        p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(path.rglob('*')) if p.is_file() and p != path / 'bundle-lock.json'})


def verify(path, expected):
    raw = (path / 'bundle-lock.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Accepted source bundle seal differs')
    lock = json.loads(raw)
    if any(p.is_symlink() for p in path.rglob('*')):
        raise ValueError('Linked fixture refused')
    actual = {p.relative_to(path).as_posix() for p in path.rglob('*')
              if p.is_file() and p != path / 'bundle-lock.json'}
    if set(lock) != actual:
        raise ValueError('Missing or unlisted frozen fixture files')
    for name, digest in lock.items():
        if Path(name).is_absolute() or '..' in Path(name).parts or hashlib.sha256((path / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Frozen fixture file changed: ' + name)


def adapt_fixture(source):
    """Only the cloned test fixture gains an explicit no-RAM-platform mode."""
    old = 'def setup(r):'
    begin = '    # Hold tmpfs platform volumes across init\'s exit.'
    end = "    names=[v['container']"
    if source.count(old) != 1 or source.count(begin) != 1 or source.count(end) != 1:
        raise ValueError('Accepted fixture setup structure differs; review adapter')
    source = source.replace(old, 'def setup(r, platform_volumes=True):')
    start = source.index(begin)
    stop = source.index(end, start)
    source = source[:start] + '    if platform_volumes:\n' + ''.join(
        '    ' + line if line.strip() else line for line in source[start:stop].splitlines(keepends=True)) + source[stop:]
    old = '    plan,before=preflight(bundle,expected_host,compose_path)'
    if source.count(old) != 1:
        raise ValueError('Accepted launch preflight differs')
    source = source.replace(old, old + '\n    sys.path.insert(0,str(bundle))\n'
                            '    import native_event_lifecycle\n    native_event_lifecycle.preflight(bundle)')
    # Cleanup now also drains the separate persistent platform before removing
    # the fixture network. Its own calls have shorter individual timeouts.
    source = source.replace('--property=TimeoutStopSec=130', '--property=TimeoutStopSec=300')
    for action in ('worker', 'cleanup'):
        old = ("if" if action == 'worker' else "elif") + " a.action=='" + action + "':" + action + '(a.stage)'
        if source.count(old) != 1:
            raise ValueError('Frozen fixture CLI differs')
        source = source.replace(old, old.split(':')[0] + ':\n'
            '            sys.path.insert(0,str(a.stage))\n'
            '            import native_event_lifecycle\n'
            '            native_event_lifecycle.' + action + '(a.stage)')
    compile(source, 'native_multi_service.py', 'exec')
    return source


def build(accepted, expected_seal, out, token=None, cleanup_receipt=None, backup_metadata=None, image_cleanup_receipts=None):
    accepted, out = Path(accepted), Path(out)
    verify(accepted, expected_seal)
    plan = read(accepted / 'runtime-plan.json')
    if plan.get('teams') != [3, 4] or plan.get('services') != ['secretbin', 'archiveroom'] or not plan.get('storage_reuse'):
        raise ValueError('Require the reviewed retained two-service fixture')
    # The fixture and isolated runtime import the same helper names. Refuse
    # version drift instead of accidentally testing whichever module was cached.
    for name in ('storage.py', 'platform_images.py', 'team_access.py', 'workspace_shell.py', 'network_guard.py'):
        if (accepted / 'core' / name).read_bytes() != (Path(__file__).parent / name).read_bytes():
            raise ValueError('Fixture/runtime helper versions differ; review ' + name)
    if out.exists() or out.is_symlink():
        raise ValueError('Preserve existing package; choose a fresh directory')
    token = token or secrets.token_hex(6)
    if not re.fullmatch('[0-9a-f]{12}', token):
        raise ValueError('Invalid trial identity')
    old_project = plan['project']
    project = 'silverhill-rehearsal-multi-' + token
    event_project = 'silverhill-event-native-' + token
    stage = out / project
    out.mkdir(parents=True, mode=0o700)
    shutil.copytree(accepted, stage)
    # Rename only fixture-owned project/network references; retained store paths
    # and previous-project checksums remain exactly as accepted.
    for name in ('compose.yaml', 'access-policy.json'):
        path = stage / name
        path.write_text(path.read_text().replace(old_project, project), encoding='utf-8')
    plan['project'] = project
    plan['new_storage_mib'] = 576
    plan['native_executed'] = False
    save(stage / 'runtime-plan.json', plan)
    runner = stage / 'native_multi_service.py'
    adapted=adapt_fixture(runner.read_text())
    if (cleanup_receipt is None) != (backup_metadata is None):
        raise ValueError('Explicit cleanup receipt and actual backup metadata are both required')
    if cleanup_receipt is not None:
        import legacy_rebase
        contract=legacy_rebase.baseline(read(cleanup_receipt),read(backup_metadata),
                                        [read(p) for p in image_cleanup_receipts] if image_cleanup_receipts else None)
        adapted=legacy_rebase.adapt(adapted)
        save(stage/'post-cleanup-baseline.json',contract)
    runner.write_text(adapted, encoding='utf-8')
    shutil.copyfile(Path(__file__).parent / 'pilot/native_event_lifecycle.py', stage / 'native_event_lifecycle.py')
    trial = dict(project=event_project, platform_mib=576, database_mib=512, static_mib=64,
                 deadline_seconds=360, team_disks_reused=True, public_ports=False, event_capacity_tested=False)
    save(stage / 'lifecycle-trial.json', trial)

    config = read(stage / 'compose.yaml')
    policy = read(stage / 'access-policy.json')
    platform = copy.deepcopy(config)
    app_roles = {v['container'] for services in policy['teams'].values() for v in services.values()}
    app_roles |= {v['container'] for v in policy['workspaces'].values()}
    platform['services'] = {k: v for k, v in platform['services'].items() if k not in app_roles}
    if set(platform['services']) != {'db', 'init', 'web', 'participant-web', 'controller',
                                     'submission', 'checker-secretbin', 'checker-archiveroom'}:
        raise ValueError('Unexpected platform role set')
    platform['name'] = event_project
    platform['networks'] = {k: {'external': True, 'name': project + '_' + k} for k in ('backend', 'game')}
    platform['volumes'] = {n: {'external': True, 'name': event_project + '-' + n} for n in ('pgdata', 'staticfiles')}
    platform['services']['db']['environment']['PGDATA'] = '/var/lib/postgresql/data/pgdata'
    for spec in platform['services'].values():
        if spec.get('ports') or spec.get('restart') != 'no' or spec.get('pull_policy') != 'never':
            raise ValueError('Unexpected exposure/restart/pull in fixture')
        for index, mount in enumerate(spec.get('volumes', [])):
            if isinstance(mount, str) and mount.split(':')[0] in ('pgdata', 'staticfiles'):
                parts = mount.split(':')
                spec['volumes'][index] = dict(type='volume', source=parts[0], target=parts[1],
                    read_only=len(parts) == 3 and parts[2] == 'ro', volume={'nocopy': True})
    # Keep only team containers in the outer fixture. Platform has its own
    # isolated ownership, explicit stop routine and retained external volumes.
    config['services'] = {k: v for k, v in config['services'].items() if k in app_roles}
    config['volumes'] = {k: v for k, v in config['volumes'].items() if k not in ('pgdata', 'staticfiles')}
    save(stage / 'compose.yaml', config)
    template = stage / 'event-template' / event_project
    template.mkdir(parents=True)
    shutil.copytree(stage / 'config', template / 'config')
    shutil.copyfile(stage / '.env', template / '.env')
    shutil.copyfile(stage / 'platform-lock.json', template / 'platform-lock.json')
    save(template / 'compose.yaml', platform)
    inputs = template / 'inputs'
    inputs.mkdir()
    for name in ('access-policy.json', 'storage-plan.json'):
        shutil.copyfile(stage / name, inputs / name)
    save(inputs / 'event-plan.json', {'schedule': {'stop_deadline_unix': 1}})
    save(template / 'platform-storage.json', {'stop_must_delete_volumes': False, 'volumes': [
        dict(name=event_project + '-pgdata', role='scoring-database', limit_mib=512, persistent=True),
        dict(name=event_project + '-staticfiles', role='collected-static', limit_mib=64, persistent=True)]})
    for name in ('event_runtime.py', 'event_install.py', 'platform_storage.py', 'storage.py',
                 'platform_images.py', 'team_access.py', 'workspace_shell.py', 'network_guard.py'):
        shutil.copyfile(Path(__file__).parent / name, template / name)
    seal(template)
    seal(stage)
    archive = out / (project + '.tar.gz')
    with tarfile.open(archive, 'w:gz') as tar:
        tar.add(stage, arcname=project)
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    shell = out / 'run-native-event-lifecycle.sh'
    shell.write_text('#!/bin/bash\nset -euo pipefail\numask 077\n'
        '[[ $(hostname) == hack0n2025-vm ]] || { echo "Wrong host" >&2; exit 1; }\n'
        f'cd "$HOME/silverhill/artifacts/{out.name}"\n'
        f"printf '%s  %s\\n' '{checksum}' '{archive.name}' | sha256sum -c -\n"
        f'target="$HOME/silverhill/setup/{project}"\n'
        '[[ ! -e "$target" && ! -L "$target" ]] || { echo "Preserve previous run" >&2; exit 1; }\n'
        'sudo -v\n'
        f'tar -xzf "{archive.name}" -C "$HOME/silverhill/setup"\n'
        'sudo python3 -I -B "$target/native_multi_service.py" launch --bundle "$target" '
        '--expected-host hack0n2025-vm --compose '
        '/opt/silverhill-pilots/arm-game-20261108/rehearsal-940fabe22fea/bundle/tools/cli-plugins/docker-compose --seconds 900\n', encoding='utf-8', newline='\n')
    return dict(status='prepared-not-native-tested', project=project, event_project=event_project,
                archive_sha256=checksum, archive_bytes=archive.stat().st_size, new_disk_mib=576,
                retained_team_disk_mib=768, public_ports=False, cloud_accessed=False,
                native_approval_required=True, source_seal=expected_seal,
                compose_sha256=event_runtime.COMPOSE_SHA)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--accepted', required=True, type=Path)
    p.add_argument('--accepted-seal', required=True)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--cleanup-receipt', type=Path)
    p.add_argument('--backup-metadata', type=Path)
    p.add_argument('--image-cleanup-receipt', action='append', type=Path)
    a = p.parse_args()
    print(json.dumps(build(a.accepted, a.accepted_seal, a.out,
                          cleanup_receipt=a.cleanup_receipt, backup_metadata=a.backup_metadata,
                          image_cleanup_receipts=a.image_cleanup_receipt), indent=2))
