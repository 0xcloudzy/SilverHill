"""Remove only the frozen previous-event containers; preserve SilverHill storage.

Invoked by the authenticated laptop client, never a global Docker prune.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import time

SESSION = 'legacy-20261110T143618Z-2f14698d'
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
JOURNAL = Path('/var/backups/silverhill') / SESSION


def run(*args):
    return subprocess.check_output(DOCKER + list(args), text=True, timeout=90)


def trusted(path):
    for entry in (path, *path.parents):
        info = entry.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Untrusted journal path')


def normalized(rows):
    rows = json.loads(json.dumps(rows))
    for row in rows:
        row['Mounts'] = sorted(row.get('Mounts', []), key=lambda m: json.dumps(m, sort_keys=True))
    return sorted(rows, key=lambda r: r['Id'])


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def plan(state):
    ids = run('ps', '-aq', '--no-trunc').split()
    rows = json.loads(run('inspect', '--size', *ids)) if ids else []
    frozen = {r['Id']: r for r in state['containers']}
    current = {r['Id']: r for r in rows}
    if len(frozen) != 46 or not set(frozen).issubset(current):
        raise ValueError('Frozen 46-container inventory no longer present; review required')
    selected = [current[i] for i in frozen]
    if any(r['State']['Running'] or r['State'].get('Paused') or r['State'].get('Restarting') for r in selected):
        raise ValueError('An old container is active; nothing removed')
    if normalized(selected) != normalized(list(frozen.values())):
        raise ValueError('Old container configuration/state changed since backup')
    for row in selected:
        identity = json.dumps([row['Name'], row['Config'].get('Image'), row['Config'].get('Labels'), row['Mounts']]).lower()
        if 'silverhill' in identity:
            raise ValueError('Frozen target has SilverHill identity/mount; preserved for review')
    # Explicitly retain every image, volume, network and filesystem path in this
    # first action. Images can share layers and will get a separate dependency plan.
    images = sorted(set(run('image', 'ls', '-aq', '--no-trunc').split()))
    volumes = sorted(run('volume', 'ls', '-q').split())
    networks = sorted(run('network', 'ls', '-q', '--no-trunc').split())
    remaining = normalized([r for r in rows if r['Id'] not in frozen])
    return dict(session=SESSION, remove_containers=sorted(frozen),
                remove_names=sorted(r['Name'] for r in selected),
                preserve_containers=remaining, preserve_image_ids=images,
                preserve_volumes=volumes, preserve_networks=networks,
                filesystem_deletions=[], image_deletions=[], volume_deletions=[],
                bind_data_preserved=True, silverhill_resources_preserved=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'apply'))
    parser.add_argument('--metadata-sha256', required=True)
    parser.add_argument('--plan-sha256')
    args = parser.parse_args()
    if os.geteuid() != 0 or socket.gethostname() != 'hack0n2025-vm':
        raise ValueError('Wrong host or user')
    os.umask(0o077)
    source = JOURNAL / 'state.json'
    trusted(source)
    raw = source.read_bytes()
    if signature(json.loads(raw)) != args.metadata_sha256:
        raise ValueError('Remote backup metadata differs from verified laptop copy')
    state = json.loads(raw)
    if state['session'] != SESSION or len(state.get('snapshots', [])) != 46 or set(state.get('streams', {})) != {'images', 'data'}:
        raise ValueError('Incomplete backup journal')
    selected = plan(state)
    digest = signature(selected)
    if args.action == 'plan':
        print(json.dumps(dict(plan=selected, plan_sha256=digest)))
        return
    if args.plan_sha256 != digest:
        raise ValueError('Live cleanup plan changed; nothing removed')
    receipt = JOURNAL / 'container-cleanup.json'
    record = dict(status='in-progress', plan_sha256=digest, removed=[],
                  started=time.time(), bind_data_preserved=True)
    # A partial attempt must be inspected, never replayed blindly.
    with receipt.open('x', encoding='utf-8') as handle:
        json.dump(record, handle)
    for identity in selected['remove_containers']:
        info = json.loads(run('inspect', '--size', identity))[0]
        frozen = next(r for r in state['containers'] if r['Id'] == identity)
        if normalized([info]) != normalized([frozen]) or info['State']['Running']:
            raise ValueError('Container changed immediately before removal')
        run('container', 'rm', identity)  # No force, --volumes, or global prune.
        record['removed'].append(identity)
        receipt.write_text(json.dumps(record), encoding='utf-8')
    remaining_ids = run('ps', '-aq', '--no-trunc').split()
    remaining = json.loads(run('inspect', '--size', *remaining_ids)) if remaining_ids else []
    if normalized(remaining) != selected['preserve_containers']:
        raise ValueError('Remaining container inventory differs; inspect receipt')
    if sorted(set(run('image', 'ls', '-aq', '--no-trunc').split())) != selected['preserve_image_ids']:
        raise ValueError('Image inventory changed')
    if sorted(run('volume', 'ls', '-q').split()) != selected['preserve_volumes']:
        raise ValueError('Volume inventory changed')
    if sorted(run('network', 'ls', '-q', '--no-trunc').split()) != selected['preserve_networks']:
        raise ValueError('Network inventory changed')
    record.update(status='passed-exact-legacy-container-removal', completed=time.time(),
                  all_images_preserved=True, all_volumes_preserved=True,
                  silverhill_resources_preserved=True, filesystem_deletions=[])
    receipt.write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
