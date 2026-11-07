"""Generate private WireGuard device bundles; never print private keys."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from roster import load, normalize, uniform


def keypair():
    private = subprocess.check_output(['wg', 'genkey'], text=True).strip()
    public = subprocess.check_output(['wg', 'pubkey'], input=private + '\n', text=True).strip()
    return private, public


def generate(out, endpoint, teams=None, devices=4, counts=None):
    if not re.fullmatch(r'[a-zA-Z0-9.-]+:[0-9]{1,5}', endpoint):
        raise ValueError('Use an IPv4/DNS endpoint:port')
    if not 1 <= int(endpoint.rsplit(':', 1)[1]) <= 65535:
        raise ValueError('Invalid endpoint port')
    counts = uniform(teams, devices) if counts is None else normalize(
        [{'team': number, 'devices': count} for number, count in counts.items()])
    teams = len(counts)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    private, public = keypair()
    server = f'[Interface]\nPrivateKey = {private}\nListenPort = 51820\n'
    roster = []
    for team, count in counts.items():
        folder = out / f'team{team:02}'
        folder.mkdir(mode=0o700)
        for device in range(1, count + 1):
            client_private, client_public = keypair()
            psk = subprocess.check_output(['wg', 'genpsk'], text=True).strip()
            address = f'10.79.{team}.{device}'
            server += (f'\n[Peer]\nPublicKey = {client_public}\nPresharedKey = {psk}\n'
                       f'AllowedIPs = {address}/32\n')
            config = folder / f'device{device:02}.conf'
            config.write_text(f'[Interface]\nPrivateKey = {client_private}\nAddress = {address}/32\n'
                f'MTU = 1380\n\n[Peer]\nPublicKey = {public}\nPresharedKey = {psk}\n'
                f'Endpoint = {endpoint}\nAllowedIPs = 10.78.0.0/16\nPersistentKeepalive = 25\n')
            config.chmod(0o600)
            roster.append(dict(team=team, device=device, address=address,
                               public_key=client_public, file=config.relative_to(out).as_posix()))
    (out / 'server.wg.conf').write_text(server)
    (out / 'server.wg.conf').chmod(0o600)
    (out / 'roster.json').write_text(json.dumps(dict(teams=teams,
        devices=next(iter(counts.values())) if len(set(counts.values())) == 1 else None,
        enrollment=[{'team': number, 'devices': count} for number, count in counts.items()],
        endpoint=endpoint, server_public_key=public, peers=roster), indent=2) + '\n')
    (out / 'roster.json').chmod(0o600)
    print(json.dumps(dict(private_bundle=str(out), teams=teams,
                          peer_count=len(roster), keys_printed=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--endpoint', required=True)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--teams', type=int, help='Uniform diagnostic enrollment, 2..250 teams')
    source.add_argument('--roster', type=Path, help='Actual variable-device enrollment JSON')
    parser.add_argument('--devices', type=int, help='Uniform devices per team, 1..6')
    args = parser.parse_args()
    if args.roster and args.devices is not None:
        parser.error('--devices is for uniform enrollment; use the counts in --roster')
    generate(args.out.expanduser().resolve(), args.endpoint, args.teams if args.teams is not None else 50,
             args.devices if args.devices is not None else 4, load(args.roster) if args.roster else None)
