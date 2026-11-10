"""Verify already downloaded backup archives locally. No SSH, Docker or deletion."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from legacy_backup_client import archive_contents, dump


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify(folder):
    folder = Path(folder).resolve(strict=True)
    receipt_path = folder / 'backup-receipt.json'
    checksums_path = folder / 'SHA256SUMS'
    if receipt_path.exists() or checksums_path.exists():
        raise ValueError('Existing verification receipt preserved; do not overwrite it')
    initial = read(folder / 'inventory.json')
    snapshots = read(folder / 'snapshot-map.json')
    final = read(folder / 'final-metadata.json')
    if initial['session'] != folder.name or final['session'] != folder.name or snapshots['session'] != folder.name:
        raise ValueError('Metadata belongs to a different backup session')
    if len(final['containers']) != 46 or len(final['original_images']) != 20 or len(final['snapshots']) != 46:
        raise ValueError('Require the complete reviewed old-container inventory')
    if initial['containers'] != final['containers'] or initial['original_images'] != final['original_images'] \
            or snapshots['snapshots'] != final['snapshots']:
        raise ValueError('Frozen source/snapshot inventories differ')
    original_ids = {r['Id'] for r in final['containers']}
    if len(original_ids) != 46 or {r['container'] for r in final['snapshots']} != original_ids:
        raise ValueError('Incomplete container-to-snapshot mapping')
    if any(r['State']['Running'] for r in final['containers']):
        raise ValueError('Stored source inventory was not stopped')
    sources = {PurePosixPath(m['Source']) for row in final['containers'] for m in row['Mounts']
               if m['Source'] != '/var/run/docker.sock'}
    roots = [p for p in sources if not any(other != p and p.is_relative_to(other) for other in sources)]
    if set(map(str, roots)) != set(final['data_roots']) or any(not p.is_absolute() or '..' in p.parts or p == PurePosixPath('/') for p in roots):
        raise ValueError('Data roots do not cover the frozen mount inventory exactly')
    if set(final['streams']) != {'images', 'data'}:
        raise ValueError('Both sender archive receipts are required')
    for kind in ('images', 'data'):
        path = folder / (kind + '.tar.gz')
        if path.is_symlink() or not path.is_file(): raise ValueError('Missing archive or linked path')
        print('Checking transferred checksum:', path.name, flush=True)
        with path.open('rb') as handle:
            digest = hashlib.file_digest(handle, 'sha256').hexdigest()
        expected = dict(name=path.name, sha256=digest, bytes=path.stat().st_size)
        if expected != final['streams'][kind]:
            raise ValueError('Saved archive differs from its remote sender receipt')
    expected_images = final['original_images'] + [r['inspection'] for r in final['snapshots']]
    print('Checking all saved image configurations and filesystem layers locally.', flush=True)
    images = archive_contents(folder / 'images.tar.gz', expected_images=expected_images)
    print('Checking mounted-data archive coverage and gzip integrity locally.', flush=True)
    data = archive_contents(folder / 'data.tar.gz', roots=[str(p).lstrip('/') for p in roots])
    result = dict(status='off-host-backup-integrity-verified', session=folder.name, directory=str(folder),
                  containers=46, original_images=20, writable_snapshots=46, archives=final['streams'],
                  archive_checks=dict(images=images, data=data), engine_restore_tested=False,
                  old_containers_removed=False, old_images_removed=False, mounted_data_removed=False,
                  temporary_snapshot_images_retained=True, network_accessed=False,
                  next_step='isolated restoration check against this real backup before old-resource deletion')
    checksums_path.write_text(''.join(r['sha256'] + '  ' + r['name'] + '\n' for r in final['streams'].values()), encoding='ascii')
    dump(receipt_path, result)
    return {k: result[k] for k in ('status', 'directory', 'containers', 'original_images', 'writable_snapshots',
                                  'engine_restore_tested', 'old_containers_removed')}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--folder', required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.folder), indent=2))
