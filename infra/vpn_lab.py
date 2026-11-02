"""Test real WireGuard identity and isolation without changing host routes/firewall."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path


def command(args, **kwargs):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)


def ns(name, *args, **kwargs):
    return command(['ip', 'netns', 'exec', name, *args], **kwargs)


def link(left, lname, lip, right, rname, rip, label):
    a, b = label + 'a', label + 'b'
    command(['ip', 'link', 'add', a, 'type', 'veth', 'peer', 'name', b])
    for source, namespace, target, address in [(a, left, lname, lip), (b, right, rname, rip)]:
        command(['ip', 'link', 'set', source, 'netns', namespace])
        command(['ip', '-n', namespace, 'link', 'set', source, 'name', target])
        if address:
            command(['ip', '-n', namespace, 'addr', 'add', address, 'dev', target])
        command(['ip', '-n', namespace, 'link', 'set', target, 'up'])


def firewall(gateway):
    rules = [
        ['-P', 'INPUT', 'DROP'], ['-P', 'FORWARD', 'DROP'],
        ['-A', 'INPUT', '-i', 'lo', '-j', 'ACCEPT'],
        ['-A', 'INPUT', '-i', 'underbr', '-p', 'udp', '--dport', '51820', '-j', 'ACCEPT'],
        ['-A', 'INPUT', '-m', 'conntrack', '--ctstate', 'ESTABLISHED,RELATED', '-j', 'ACCEPT'],
        ['-A', 'FORWARD', '-i', 'wg0', '-o', 'game', '-d', '10.78.12.2', '-p', 'tcp',
         '--dport', '9999', '-j', 'ACCEPT'],
        ['-A', 'FORWARD', '-i', 'wg0', '-o', 'game', '-d', '10.78.0.10', '-p', 'tcp',
         '--dport', '6666', '-j', 'ACCEPT'],
        ['-A', 'FORWARD', '-i', 'game', '-o', 'wg0', '-m', 'conntrack',
         '--ctstate', 'ESTABLISHED,RELATED', '-j', 'ACCEPT'],
    ]
    for team in (11, 12):
        rules.append(['-t', 'nat', '-A', 'POSTROUTING', '-s', f'10.79.{team}.0/24',
            '-d', '10.78.0.0/16', '-o', 'game', '-j', 'SNAT', '--to-source', f'10.78.{team}.254'])
    for rule in rules:
        ns(gateway, 'iptables', *rule)


def probe(client, target, port, source=None):
    code = ('import socket,json; s=socket.socket(); s.settimeout(1); '
            + (f's.bind(({source!r},0)); ' if source else '')
            + f's.connect(({target!r},{port})); s.sendall(b"x"); '
            'print(s.recv(1024).decode()); s.close()')
    result = subprocess.run(['ip', 'netns', 'exec', client, sys.executable, '-c', code],
                            capture_output=True, text=True, timeout=4)
    return json.loads(result.stdout) if result.returncode == 0 else None


def main(output):
    if os.geteuid() != 0:
        raise SystemExit('Run on Linux with sudo; all rules are confined to temporary namespaces.')
    for tool in ['ip', 'wg', 'iptables']:
        if not shutil.which(tool):
            raise SystemExit(f'Missing prerequisite: {tool}')
    token = uuid.uuid4().hex[:7]
    gateway, first, second, target = [f'sh{token}-{x}' for x in ['gw', '11', '12', 'svc']]
    created, processes = [], []
    checks = {}
    with tempfile.TemporaryDirectory(prefix='silverhill-wg-') as temporary:
        directory = Path(temporary)
        directory.chmod(0o700)
        try:
            for name in [gateway, first, second, target]:
                command(['ip', 'netns', 'add', name])
                created.append(name)
                command(['ip', '-n', name, 'link', 'set', 'lo', 'up'])
            command(['ip', '-n', gateway, 'link', 'add', 'underbr', 'type', 'bridge'])
            command(['ip', '-n', gateway, 'addr', 'add', '192.0.2.1/24', 'dev', 'underbr'])
            command(['ip', '-n', gateway, 'link', 'set', 'underbr', 'up'])
            for team, client in [(11, first), (12, second)]:
                link(gateway, f'under{team}', None, client, 'under', f'192.0.2.{team}/24', f's{token}{team}')
                command(['ip', '-n', gateway, 'link', 'set', f'under{team}', 'master', 'underbr'])
            link(gateway, 'game', '10.78.0.1/16', target, 'game', '10.78.12.2/16', f's{token}g')
            command(['ip', '-n', target, 'addr', 'add', '10.78.0.10/16', 'dev', 'game'])
            command(['ip', '-n', target, 'addr', 'add', '10.80.0.2/24', 'dev', 'game'])
            command(['ip', '-n', gateway, 'route', 'add', '10.80.0.0/24', 'via', '10.78.12.2'])
            for team in (11, 12):
                command(['ip', '-n', gateway, 'addr', 'add', f'10.78.{team}.254/16', 'dev', 'game'])
            ns(gateway, 'sysctl', '-qw', 'net.ipv4.ip_forward=1')
            private, public = {}, {}
            for name in [gateway, first, second]:
                private[name] = command(['wg', 'genkey']).stdout.decode().strip()
                public[name] = command(['wg', 'pubkey'], input=(private[name] + '\n').encode()).stdout.decode().strip()
                command(['ip', '-n', name, 'link', 'add', 'wg0', 'type', 'wireguard'])
            server_config = f'[Interface]\nPrivateKey = {private[gateway]}\nListenPort = 51820\n'
            for team, client in [(11, first), (12, second)]:
                server_config += f'\n[Peer]\nPublicKey = {public[client]}\nAllowedIPs = 10.79.{team}.1/32\n'
            configs = {gateway: server_config}
            for team, client in [(11, first), (12, second)]:
                configs[client] = (f'[Interface]\nPrivateKey = {private[client]}\n\n[Peer]\n'
                    f'PublicKey = {public[gateway]}\nEndpoint = 192.0.2.1:51820\n'
                    'AllowedIPs = 0.0.0.0/0\nPersistentKeepalive = 25\n')
            for name, contents in configs.items():
                config = directory / (name + '.conf')
                config.write_text(contents)
                config.chmod(0o600)
                ns(name, 'wg', 'setconf', 'wg0', str(config))
                command(['ip', '-n', name, 'link', 'set', 'wg0', 'up'])
            command(['ip', '-n', gateway, 'addr', 'add', '10.79.0.1/16', 'dev', 'wg0'])
            for team, client in [(11, first), (12, second)]:
                command(['ip', '-n', client, 'addr', 'add', f'10.79.{team}.1/32', 'dev', 'wg0'])
                for subnet in ['10.78.0.0/16', '10.79.0.0/16', '10.80.0.0/24']:
                    command(['ip', '-n', client, 'route', 'add', subnet, 'dev', 'wg0'])
            firewall(gateway)
            server = directory / 'probe.py'
            server.write_text('''import json,socketserver,sys,threading,time
class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(2)
        self.request.recv(1)
        ip = self.client_address[0]
        self.request.sendall(json.dumps({'source':ip,'team':int(ip.split('.')[2])}).encode())
class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
for endpoint in sys.argv[1:]:
    host,port=endpoint.split(':')
    service=Server((host,int(port)),Handler)
    threading.Thread(target=service.serve_forever,daemon=True).start()
print('ready',flush=True)
while True: time.sleep(1)
''')
            for namespace, endpoints in [(target, ['10.78.12.2:9999', '10.78.12.2:2222',
                    '10.78.0.10:6666', '10.80.0.2:5432']),
                    (second, ['10.79.12.1:4444']), (gateway, ['10.79.0.1:2222'])]:
                process = subprocess.Popen(['ip', 'netns', 'exec', namespace, sys.executable,
                    str(server), *endpoints], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                processes.append(process)
                if process.stdout.readline().strip() != 'ready':
                    raise RuntimeError('Diagnostic endpoint did not start')
            for team, client in [(11, first), (12, second)]:
                answer = None
                for _ in range(5):
                    answer = probe(client, '10.78.0.10', 6666)
                    if answer:
                        break
                    time.sleep(.2)
                checks[f'team_{team}_submission_identity'] = answer == {'source': f'10.78.{team}.254', 'team': team}
            checks['opponent_service_reachable'] = probe(first, '10.78.12.2', 9999) == {
                'source': '10.78.11.254', 'team': 11}
            checks['participant_laptop_blocked'] = probe(first, '10.79.12.1', 4444) is None
            checks['gateway_management_blocked'] = probe(first, '10.79.0.1', 2222) is None
            checks['backend_database_blocked'] = probe(first, '10.80.0.2', 5432) is None
            checks['unlisted_service_port_blocked'] = probe(first, '10.78.12.2', 2222) is None
            command(['ip', '-n', first, 'addr', 'add', '10.79.12.1/32', 'dev', 'wg0'])
            checks['other_team_source_spoof_blocked'] = probe(first, '10.78.0.10', 6666, '10.79.12.1') is None
            handshakes = ns(gateway, 'wg', 'show', 'wg0', 'latest-handshakes').stdout.decode().splitlines()
            checks['two_authenticated_handshakes'] = len(handshakes) == 2 and all(int(x.split()[1]) > 0 for x in handshakes)
        finally:
            for process in processes:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            for name in reversed(created):
                subprocess.run(['ip', 'netns', 'delete', name], capture_output=True)
    checks['namespace_cleanup'] = not any(name in subprocess.check_output(['ip', 'netns', 'list'], text=True)
                                         for name in created)
    result = dict(passed=all(checks.values()), checks=checks,
                  scope='isolated kernel WireGuard/routing lab; not a public endpoint or venue test')
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    if not result['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    main(parser.parse_args().output)
