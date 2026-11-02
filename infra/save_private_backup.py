"""Copy a rehearsal backup and private VPN bundle into a pre-restricted local folder.

Run on the organizer laptop. The SSH identity is used by OpenSSH, never printed/read here.
"""
import argparse
import hashlib
import json
import re
import shlex
import subprocess
import tarfile
from pathlib import Path, PurePosixPath


def save(args):
    folder = args.private_dir.expanduser().resolve()
    if not folder.is_dir() or any('onedrive' in part.lower() for part in folder.parts):
        raise ValueError('Use an existing access-restricted private folder outside OneDrive')
    if not re.fullmatch(r'/home/ubuntu/ad-ctf/silverhill-rehearsal-[a-z0-9-]+/backups/[0-9TZ]+', args.backup):
        raise ValueError('Unexpected remote backup path')
    if not re.fullmatch(r'/home/ubuntu/ad-ctf/silverhill-vpn-private-[0-9]+', args.peers):
        raise ValueError('Unexpected private peer path')
    backup, peers = PurePosixPath(args.backup), PurePosixPath(args.peers)
    destination = folder / (backup.parent.parent.name + '-' + backup.name + '.tar.gz')
    command = 'sudo -n tar -czf - -C ' + shlex.quote(str(backup.parent)) + ' ' + shlex.quote(backup.name)
    command += ' -C ' + shlex.quote(str(peers.parent)) + ' ' + shlex.quote(peers.name)
    with destination.open('xb') as stream:
        subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'ConnectTimeout=10', '-i', str(args.key.resolve()), 'ubuntu@' + args.host, command],
            check=True, stdout=stream)
    verified = []
    with tarfile.open(destination) as archive:
        lines = archive.extractfile(backup.name + '/SHA256SUMS').read().decode().splitlines()
        for line in lines:
            digest, name = line.split('  ', 1)
            if name not in {'database.dump', 'config.tar.gz', 'metadata.json'}:
                raise ValueError('Unexpected manifest entry')
            if hashlib.file_digest(archive.extractfile(backup.name + '/' + name), 'sha256').hexdigest() != digest:
                raise ValueError('Off-host backup checksum mismatch')
            verified.append(name)
        if set(verified) != {'database.dump', 'config.tar.gz', 'metadata.json'}:
            raise ValueError('Incomplete off-host backup')
        roster = json.load(archive.extractfile(peers.name + '/roster.json'))
    with destination.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    destination.with_suffix(destination.suffix + '.sha256').write_text(digest + '\n')
    report = dict(private_archive=str(destination), off_host_checksums_verified=len(verified),
                  vpn_peer_records=len(roster['peers']), revoked_peer_records=sum(bool(p.get('revoked')) for p in roster['peers']),
                  private_contents_printed=False)
    (folder / 'verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--key', type=Path, required=True)
    parser.add_argument('--backup', required=True)
    parser.add_argument('--peers', required=True)
    parser.add_argument('--private-dir', type=Path, required=True)
    save(parser.parse_args())
