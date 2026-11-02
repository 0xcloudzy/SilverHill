"""Attach a WireGuard gateway namespace to a generated rehearsal's game bridge.

The WireGuard UDP socket stays in the host namespace; forwarding, NAT and firewall
live in the new gateway namespace. No host route or firewall rule is changed.
"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from operate import project
from vpn_lab import command, ns
from roster import gateway_namespace, team_count


def policy(namespace, teams):
    team_count(teams)
    rules = ['*filter', ':INPUT DROP [0:0]', ':FORWARD DROP [0:0]', ':OUTPUT ACCEPT [0:0]',
             '-A INPUT -i lo -j ACCEPT',
             '-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT']
    for team in range(1, teams + 1):
        rules.append(f'-A FORWARD -i wg0 -o game -d 10.78.{team}.2 -p tcp --dport 9999 -j ACCEPT')
    rules.extend(['-A FORWARD -i wg0 -o game -d 10.78.0.10 -p tcp --dport 6666 -j ACCEPT',
        '-A FORWARD -i wg0 -o game -d 10.78.0.20 -p tcp --dport 8080 -j ACCEPT',
        '-A FORWARD -i game -o wg0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT',
        'COMMIT', '*nat', ':PREROUTING ACCEPT [0:0]', ':INPUT ACCEPT [0:0]',
        ':OUTPUT ACCEPT [0:0]', ':POSTROUTING ACCEPT [0:0]'])
    for team in range(1, teams + 1):
        rules.append(f'-A POSTROUTING -s 10.79.{team}.0/24 -d 10.78.0.0/16 -o game '
                     f'-j SNAT --to-source 10.78.{team}.254')
    rules.append('COMMIT')
    ns(namespace, 'iptables-restore', input=('\n'.join(rules) + '\n').encode())


def start(path, private):
    path, manifest, _ = project(path)
    roster = json.loads((private / 'roster.json').read_text())
    if roster['teams'] != manifest['teams']:
        raise ValueError('VPN roster must match rehearsal team count')
    state = private / 'runtime.json'
    if state.exists():
        raise ValueError('A runtime record already exists; inspect/stop the gateway first')
    network = json.loads(subprocess.check_output(['docker', 'network', 'inspect', manifest['project'] + '_game']))[0]
    bridge = network['Options'].get('com.docker.network.bridge.name', 'br-' + network['Id'][:12])
    namespace = 'sh-gateway-' + str(manifest['teams'])
    if namespace in subprocess.check_output(['ip', 'netns', 'list'], text=True).split():
        raise ValueError('Gateway namespace already exists')
    if 'sh-vpn-host' in subprocess.check_output(['ip', '-o', 'link'], text=True):
        raise ValueError('A rehearsal VPN link already exists')
    command(['ip', 'netns', 'add', namespace])
    try:
        command(['ip', 'link', 'add', 'sh-vpn-host', 'type', 'veth', 'peer', 'name', 'sh-vpn-game'])
        command(['ip', 'link', 'set', 'sh-vpn-host', 'master', bridge])
        command(['ip', 'link', 'set', 'sh-vpn-host', 'up'])
        command(['ip', 'link', 'set', 'sh-vpn-game', 'netns', namespace])
        command(['ip', '-n', namespace, 'link', 'set', 'sh-vpn-game', 'name', 'game'])
        command(['ip', '-n', namespace, 'link', 'set', 'game', 'up'])
        command(['ip', '-n', namespace, 'link', 'set', 'lo', 'up'])
        command(['ip', '-n', namespace, 'addr', 'add', '10.78.0.254/16', 'dev', 'game'])
        for team in range(1, manifest['teams'] + 1):
            command(['ip', '-n', namespace, 'addr', 'add', f'10.78.{team}.254/16', 'dev', 'game'])
        # Create in host namespace first: the UDP transport can use the host's existing route.
        command(['ip', 'link', 'add', 'sh-vpn-wg', 'type', 'wireguard'])
        command(['ip', 'link', 'set', 'sh-vpn-wg', 'netns', namespace])
        command(['ip', '-n', namespace, 'link', 'set', 'sh-vpn-wg', 'name', 'wg0'])
        ns(namespace, 'wg', 'setconf', 'wg0', str(private / 'server.wg.conf'))
        command(['ip', '-n', namespace, 'addr', 'add', '10.79.0.1/16', 'dev', 'wg0'])
        command(['ip', '-n', namespace, 'link', 'set', 'wg0', 'mtu', '1380'])
        ns(namespace, 'sysctl', '-qw', 'net.ipv4.ip_forward=1')
        ns(namespace, 'sysctl', '-qw', 'net.ipv6.conf.all.disable_ipv6=1')
        policy(namespace, manifest['teams'])
        command(['ip', '-n', namespace, 'link', 'set', 'wg0', 'up'])
        state.write_text(json.dumps(dict(namespace=namespace, project=manifest['project'],
            server_public_key=roster['server_public_key'], host_firewall_changed=False,
            public_cloud_ingress_configured=False), indent=2) + '\n')
        state.chmod(0o600)
    except Exception:
        subprocess.run(['ip', 'netns', 'delete', namespace], capture_output=True)
        for candidate in ['sh-vpn-host', 'sh-vpn-wg']:
            subprocess.run(['ip', 'link', 'delete', candidate], capture_output=True)
        raise
    print(json.dumps(dict(gateway_started=True, namespace=namespace,
                          public_cloud_ingress_configured=False, host_firewall_changed=False)))


def active_namespace(private):
    state = private / 'runtime.json'
    data = json.loads(state.read_text())
    namespace = data['namespace']
    gateway_namespace(namespace)
    public = ns(namespace, 'wg', 'show', 'wg0', 'public-key').stdout.decode().strip()
    if public != data['server_public_key']:
        raise ValueError('Gateway key does not match ownership record; refusing to remove it')
    return namespace


def stop(private):
    namespace = active_namespace(private)
    command(['ip', 'netns', 'delete', namespace])
    (private / 'runtime.json').unlink()
    print(json.dumps({'gateway_stopped': True, 'namespace': namespace}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['start', 'stop', 'reload-policy'])
    parser.add_argument('--project-dir', type=Path)
    parser.add_argument('--private-dir', type=Path, required=True)
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('Run with sudo on the Linux Docker host')
    private = args.private_dir.expanduser().resolve()
    if args.action == 'start':
        if args.project_dir is None:
            parser.error('--project-dir is required for start')
        start(args.project_dir, private)
    elif args.action == 'stop':
        stop(private)
    else:
        namespace = active_namespace(private)
        policy(namespace, json.loads((private / 'roster.json').read_text())['teams'])
        print(json.dumps({'policy_reloaded': True, 'namespace': namespace}))
