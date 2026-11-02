"""Check generated peers against the real rehearsal service and FAUST submission."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from operate import project
from vpn_lab import command, ns


def metrics(dc):
    text = subprocess.check_output(dc + ['exec', '-T', 'submission', 'python', '-c',
        "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9100/').read().decode())"], text=True)
    return {int(team): float(value) for team, value in re.findall(
        r'ctf_submission_connections_total\{team_net_no="(\d+)"\} ([0-9.e+]+)', text)}


def main(path, private, output, all_devices=False, only_peer=None, check_web=False):
    _, manifest, dc = project(path)
    before = metrics(dc)
    created = []
    results = {}
    roster = json.loads((private / 'roster.json').read_text())
    peers = roster['peers'] if all_devices else [p for p in roster['peers'] if p['team'] in (1, 2) and p['device'] == 1]
    if only_peer:
        peers = [p for p in roster['peers'] if f'{p["team"]}:{p["device"]}' == only_peer]
        if len(peers) != 1:
            raise ValueError('Requested peer is not in the roster')
    expected_connections = {}
    with tempfile.TemporaryDirectory(prefix='silverhill-vpn-client-') as temporary:
        try:
            for peer in peers:
                team, device = peer['team'], peer['device']
                label = f'team_{team}_device_{device}'
                token = uuid.uuid4().hex[:8]
                namespace, interface = 'sh-client-' + token, 'shc' + token
                command(['ip', 'netns', 'add', namespace])
                created.append(namespace)
                command(['ip', 'link', 'add', interface, 'type', 'wireguard'])
                command(['ip', 'link', 'set', interface, 'netns', namespace])
                command(['ip', '-n', namespace, 'link', 'set', interface, 'name', 'wg0'])
                lines = (private / peer['file']).read_text().splitlines()
                config = Path(temporary) / f'client{team}-{device}.conf'
                config.write_text('\n'.join('Endpoint = 127.0.0.1:51820' if line.startswith('Endpoint =') else line
                    for line in lines if not line.startswith(('Address =', 'MTU ='))) + '\n')
                config.chmod(0o600)
                ns(namespace, 'wg', 'setconf', 'wg0', str(config))
                command(['ip', '-n', namespace, 'addr', 'add', f'10.79.{team}.{device}/32', 'dev', 'wg0'])
                command(['ip', '-n', namespace, 'link', 'set', 'lo', 'up'])
                command(['ip', '-n', namespace, 'link', 'set', 'wg0', 'mtu', '1380'])
                command(['ip', '-n', namespace, 'link', 'set', 'wg0', 'up'])
                command(['ip', '-n', namespace, 'route', 'add', '10.78.0.0/16', 'dev', 'wg0'])
                test = '''import json,socket,urllib.request,urllib.error
def request(host,port,data,banner=False):
    with socket.create_connection((host,port),timeout=5) as s:
        s.settimeout(5)
        with s.makefile('rwb') as f:
            if banner:
                for _ in range(10):
                    if f.readline()==b'\\n': break
                else: raise RuntimeError('No bounded submission banner')
            f.write(data+b'\\n'); f.flush()
            return f.readline().decode().strip()
team=TEAM
assert request('10.78.%d.2'%team,9999,b'SET vpn-connectivity checked')=='OK'
assert request('10.78.%d.2'%team,9999,b'GET vpn-connectivity')=='checked'
assert ' INV ' in request('10.78.0.10',6666,b'not-a-valid-flag',True)
if CHECK_WEB:
    with urllib.request.urlopen('http://10.78.0.20:8080/competition/scoreboard/',timeout=5) as response:
        assert response.status==200
    try: urllib.request.urlopen('http://10.78.0.20:8080/admin/',timeout=5)
    except urllib.error.HTTPError as error: assert error.code==403
    else: raise RuntimeError('Participant could reach organizer route')
print(json.dumps({'service':True,'submission':True,'participant_web':CHECK_WEB}))
'''.replace('TEAM', str(team)).replace('CHECK_WEB', str(check_web))
                if peer.get('revoked'):
                    try:
                        ns(namespace, sys.executable, '-c', test)
                    except subprocess.CalledProcessError:
                        results[label + '_revoked_peer_blocked'] = True
                    else:
                        results[label + '_revoked_peer_blocked'] = False
                else:
                    answer = json.loads(ns(namespace, sys.executable, '-c', test).stdout)
                    results[label + '_real_service'] = answer['service']
                    results[label + '_real_submission'] = answer['submission']
                    if check_web:
                        results[label + '_participant_web'] = answer['participant_web']
                    expected_connections[team] = expected_connections.get(team, 0) + 1
            after = metrics(dc)
            for team, count in expected_connections.items():
                results[f'team_{team}_faust_identity_metric'] = after.get(team, 0)-before.get(team, 0) == count
        finally:
            for namespace in reversed(created):
                subprocess.run(['ip', 'netns', 'delete', namespace], capture_output=True)
    results['client_namespace_cleanup'] = not any(name in subprocess.check_output(['ip', 'netns', 'list'], text=True)
                                                 for name in created)
    report = dict(passed=all(results.values()), peers_tested=len(peers), checks=results,
                  scope='sequential generated peers against real Docker services/FAUST over local WireGuard; not concurrency/Internet/venue')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, required=True)
    parser.add_argument('--private-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--all-devices', action='store_true')
    parser.add_argument('--only-peer', help='One roster device as TEAM:DEVICE, including a revoked peer')
    parser.add_argument('--check-web', action='store_true')
    args = parser.parse_args()
    main(args.project_dir.resolve(), args.private_dir.resolve(), args.output.resolve(), args.all_devices, args.only_peer, args.check_web)
