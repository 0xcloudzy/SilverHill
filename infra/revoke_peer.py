"""Persistently revoke one generated device key, optionally removing it from the live gateway."""
import argparse
import datetime
import json
import os
import re
from pathlib import Path
from vpn_lab import ns
from roster import gateway_namespace


def atomic_write(path, contents):
    temporary = path.with_suffix(path.suffix + '.new')
    with temporary.open('x') as stream:
        stream.write(contents)
    temporary.chmod(0o600)
    os.replace(temporary, path)


def revoke(private, team, device):
    roster_path = private / 'roster.json'
    roster = json.loads(roster_path.read_text())
    matches = [peer for peer in roster['peers'] if peer['team'] == team and peer['device'] == device]
    if len(matches) != 1 or matches[0].get('revoked'):
        raise ValueError('Select one currently active generated device')
    peer = matches[0]
    server_path = private / 'server.wg.conf'
    blocks = re.split(r'(?m)^\[Peer\]\s*$', server_path.read_text())
    remaining = [blocks[0]]
    removed = 0
    for block in blocks[1:]:
        public = re.search(r'(?m)^PublicKey\s*=\s*(\S+)\s*$', block)
        if public and public.group(1) == peer['public_key']:
            removed += 1
        else:
            remaining.append('[Peer]\n' + block)
    if removed != 1:
        raise ValueError('Server configuration does not contain exactly one matching peer')
    runtime = private / 'runtime.json'
    data = json.loads(runtime.read_text()) if runtime.exists() else None
    if data:
        namespace = data['namespace']
        gateway_namespace(namespace)
        public = ns(namespace, 'wg', 'show', 'wg0', 'public-key').stdout.decode().strip()
        if public != roster['server_public_key']:
            raise ValueError('Gateway does not match roster ownership')
    # Persist first: a later restart must not re-authorize the revoked credential.
    atomic_write(server_path, '\n'.join(remaining).rstrip() + '\n')
    peer.update(revoked=True, revoked_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    atomic_write(roster_path, json.dumps(roster, indent=2) + '\n')
    if data:
        ns(data['namespace'], 'wg', 'set', 'wg0', 'peer', peer['public_key'], 'remove')
    print(json.dumps(dict(team=team, device=device, revoked=True, persisted=True,
                          live_gateway_updated=bool(data), private_keys_printed=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private-dir', type=Path, required=True)
    parser.add_argument('--team', type=int, required=True)
    parser.add_argument('--device', type=int, required=True)
    args = parser.parse_args()
    revoke(args.private_dir.expanduser().resolve(), args.team, args.device)
