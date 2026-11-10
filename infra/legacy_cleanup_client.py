"""Authenticated, exact previous-event container removal after verified backup."""
import argparse
import base64
import getpass
import hashlib
import json
from pathlib import Path
import shlex
import time

import paramiko

BACKUP = Path('D:/SilverHill-backups/legacy-20261110T143618Z-2f14698d')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--user', required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--images', action='store_true', help='Only exact backed-up previous-event images/snapshots')
    parser.add_argument('--silverhill-only', action='store_true', help='Keep SilverHill-tagged/pinned images and all their ancestors; remove others')
    args = parser.parse_args()
    if args.silverhill_only and not args.images:
        raise ValueError('--silverhill-only requires the explicit --images mode')
    if args.host != '4.187.169.60' or args.user != 'hackon0013':
        raise ValueError('Use only the reviewed previous-event VM')
    integrity = json.loads((BACKUP / 'backup-receipt.json').read_text())
    restore = json.loads((BACKUP / 'restore-check-receipt.json').read_text())
    if integrity['status'] != 'off-host-backup-integrity-verified' or restore['status'] != 'passed-off-host-engine-and-data-restore-check':
        raise ValueError('Actual backup receipts required')
    if restore['recreated_stopped_snapshots'] != 46 or restore['restored_image_records'] != 66 or not restore['mounted_data_restored_and_hashed']:
        raise ValueError('Incomplete actual restore result')
    for kind in ('images', 'data'):
        entry = integrity['archives'][kind]
        path = BACKUP / entry['name']
        digest = hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
        if path.stat().st_size != entry['bytes'] or digest != entry['sha256']:
            raise ValueError('Backup archive bytes changed')
    frozen = json.loads((BACKUP / 'final-metadata.json').read_text())
    metadata = hashlib.sha256(json.dumps(frozen, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    helper = Path(__file__).with_name('legacy_image_cleanup_remote.py' if args.images else 'legacy_cleanup_remote.py').read_bytes()
    if args.silverhill_only:
        helper=b'SILVERHILL_ONLY=True\n'+helper
    program = 'import base64;exec(compile(base64.b64decode(' + repr(base64.b64encode(helper).decode()) + "),'<legacy-cleanup>','exec'))"
    password = getpass.getpass('VM SSH/sudo password (not saved): ')
    client = paramiko.SSHClient()
    client.load_host_keys(str(Path.home() / '.ssh/known_hosts'))
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        client.connect(args.host, username=args.user, password=password,
                       look_for_keys=False, allow_agent=False, timeout=20)
        def call(action, digest=None):
            words = ['sudo', '-S', '-p', '', '/usr/bin/python3', '-I', '-B', '-c',
                     program, action, '--metadata-sha256', metadata]
            if digest:
                words += ['--plan-sha256', digest]
            channel = client.get_transport().open_session(timeout=20)
            channel.settimeout(180)
            channel.exec_command(shlex.join(words))
            channel.sendall((password + '\n').encode())
            channel.shutdown_write()
            output = channel.makefile('rb').read()
            error = channel.makefile_stderr('rb').read()
            code = channel.recv_exit_status()
            if code:
                raise RuntimeError('Remote action refused: ' + error.decode(errors='replace')[-1800:])
            return json.loads(output)
        planned = call('plan')
        stamp = str(time.time_ns())
        prefix='silverhill-image-cleanup' if args.silverhill_only else 'image-cleanup' if args.images else 'cleanup'
        (BACKUP / (prefix+'-plan-' + stamp + '.json')).write_text(json.dumps(planned, indent=2))
        print('Verified old image candidates:' if args.images else 'Verified old containers:', len(planned['plan']['targets'] if args.images else planned['plan']['remove_containers']), flush=True)
        print('SilverHill files, protected images, mounted data, volumes and networks are preserved.', flush=True)
        if args.apply:
            result = call('apply', planned['plan_sha256'])
            (BACKUP / (prefix+'-result-' + stamp + '.json')).write_text(json.dumps(result, indent=2))
            if args.images:
                print(json.dumps({k:result[k] for k in ('status','protected_images_verified','bytes_recovered','silverhill_resources_preserved','volumes_preserved','filesystem_deletions')},indent=2))
                print('Old image IDs removed:',len(result['removed_image_ids']))
                print('Dependency refusals retained:',len(result['retained_dependency_images']))
            else:
                print(json.dumps(result, indent=2))
        else:
            print('Plan only. No resources deleted.')
    finally:
        password = None
        client.close()


if __name__ == '__main__':
    main()
