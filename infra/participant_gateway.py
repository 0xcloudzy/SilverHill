"""WireGuard namespace gateway for declared challenge endpoints and team SSH.

Uses an existing owned game bridge. No public cloud rule, host route, global
firewall policy or persistent boot configuration is installed by this module.
"""
import ipaddress
import json
import re
import socket
import stat
import subprocess
from pathlib import Path

import network_guard

HOST_LINK = 'sh-vpn-host'
GAME_LINK = 'sh-vpn-game'
WG_LINK = 'sh-vpn-wg'


def layout(policy, subnet, namespace='sh-participant-vpn'):
    if not re.fullmatch(r'sh-[a-z0-9-]{1,24}', namespace):
        raise ValueError('Use an owned simple gateway namespace')
    network = ipaddress.IPv4Network(subnet)
    if network.prefixlen != 16 or not network.subnet_of(ipaddress.IPv4Network('10.0.0.0/8')):
        raise ValueError('Expected one private /16 game subnet')
    if network.overlaps(ipaddress.IPv4Network('10.79.0.0/16')):
        raise ValueError('Game and participant address ranges overlap')
    endpoints = network_guard.endpoints(policy)
    base = str(network.network_address).rsplit('.', 2)[0]
    teams = sorted(int(team) for team in policy['teams'])
    reserved = {f'{base}.0.254', *(f'{base}.{team}.254' for team in teams)}
    if any(ipaddress.IPv4Address(ip) not in network or ip in reserved for ip, _ in endpoints):
        raise ValueError('Challenge address is outside the subnet or reserved for the gateway')
    result=dict(namespace=namespace, subnet=str(network), control_address=f'{base}.0.254',
                ssh_port=2222, endpoints=endpoints,
                team_sources={str(team):f'{base}.{team}.254' for team in teams})
    controls=network_guard.participant_endpoints(policy,network,endpoints)
    if controls:result['participant_endpoints']=controls
    return result


def filter_text(config):
    rules = ['*filter', ':INPUT DROP [0:0]', ':FORWARD DROP [0:0]', ':OUTPUT ACCEPT [0:0]',
        '-A INPUT -i lo -j ACCEPT',
        '-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT',
        f'-A INPUT -i wg0 -s 10.79.0.0/16 -d {config["control_address"]}/32 '
        f'-p tcp --dport {config["ssh_port"]} -j ACCEPT']
    for address, port in config['endpoints']+config.get('participant_endpoints',[]):
        rules.append(f'-A FORWARD -i wg0 -o game -d {address}/32 -p tcp --dport {port} -j ACCEPT')
    rules.extend(['-A FORWARD -i game -o wg0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT',
        'COMMIT', '*nat', ':PREROUTING ACCEPT [0:0]', ':INPUT ACCEPT [0:0]',
        ':OUTPUT ACCEPT [0:0]', ':POSTROUTING ACCEPT [0:0]'])
    for team, address in config['team_sources'].items():
        rules.append(f'-A POSTROUTING -s 10.79.{team}.0/24 -d {config["subnet"]} '
                     f'-o game -j SNAT --to-source {address}')
    return '\n'.join(rules + ['COMMIT', ''])


def command(args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, capture_output=True,
                          text=True, timeout=10, **kwargs)


class Gateway:
    def __init__(self, config, private):
        self.config, self.private = config, Path(private)

    def ns(self, *args, **kwargs):
        return command(['ip','netns','exec',self.config['namespace'],*args], **kwargs)

    def start(self, policy, guard, *, transport_namespace=None):
        guard.verify(policy)
        config = self.config
        if config != layout(policy, guard.state['subnet'], config['namespace']):
            raise ValueError('Gateway layout differs from guarded services')
        if (self.private/'gateway-runtime.json').exists():
            raise ValueError('Gateway ownership record already exists')
        if config['namespace'] in command(['ip','netns','list']).stdout.split():
            raise ValueError('Gateway namespace already exists')
        links = json.loads(command(['ip','-j','link']).stdout)
        if any(item['ifname'] in (HOST_LINK, GAME_LINK, WG_LINK) for item in links):
            raise ValueError('Gateway interface already exists')
        # Explicit organizer-only private transport placement allows an actual
        # gateway lifecycle test without ever binding UDP in the host namespace.
        # The default public deployment transport remains the host namespace.
        transport=None
        if transport_namespace is not None:
            if not isinstance(transport_namespace,str) or not re.fullmatch(r'sh-[a-z0-9-]{1,24}',transport_namespace) \
                    or transport_namespace==config['namespace']:
                raise ValueError('Invalid private transport namespace')
            parent=Path('/run/netns');network_guard.trusted(parent)
            path=parent/transport_namespace;info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
                raise ValueError('Untrusted private transport namespace')
            transport=dict(namespace=transport_namespace,inode=path.stat().st_ino)
            entries=json.loads(command(['ip','-n',transport_namespace,'-j','link']).stdout)
            if any(item['ifname']==WG_LINK for item in entries):
                raise ValueError('Private transport WireGuard interface already exists')
            command(['ip','netns','exec',transport_namespace,'/usr/bin/python3','-I','-B','-c',
                "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('0.0.0.0',51820));s.close()"])
        else:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                probe.bind(('0.0.0.0', 51820))
        keyfile = self.private/'server.wg.conf'
        network_guard.trusted(keyfile)
        created = False;host_index=None;namespace_inode=None;wg_index=None
        try:
            command(['ip','netns','add',config['namespace']]); created=True
            namespace_inode=Path('/var/run/netns',config['namespace']).stat().st_ino
            command(['ip','link','add',HOST_LINK,'type','veth','peer','name',GAME_LINK])
            host_index=json.loads(command(['ip','-j','link','show',HOST_LINK]).stdout)[0]['ifindex']
            command(['ip','link','set',HOST_LINK,'master',guard.state['bridge']])
            command(['ip','link','set',HOST_LINK,'up'])
            command(['ip','link','set',GAME_LINK,'netns',config['namespace']])
            command(['ip','-n',config['namespace'],'link','set',GAME_LINK,'name','game'])
            for interface in ('lo','game'):
                command(['ip','-n',config['namespace'],'link','set',interface,'up'])
            for address in [config['control_address'], *config['team_sources'].values()]:
                command(['ip','-n',config['namespace'],'addr','add',address+'/16','dev','game'])
            # A WireGuard UDP socket retains the route of its creation namespace.
            birth=['ip','-n',transport_namespace] if transport else ['ip']
            if transport and Path('/run/netns',transport_namespace).stat().st_ino!=transport['inode']:
                raise ValueError('Private transport namespace identity changed')
            command([*birth,'link','add',WG_LINK,'type','wireguard'])
            wg_index=json.loads(command([*birth,'-j','link','show',WG_LINK]).stdout)[0]['ifindex']
            command([*birth,'link','set',WG_LINK,'netns',config['namespace']])
            command(['ip','-n',config['namespace'],'link','set',WG_LINK,'name','wg0'])
            self.ns('wg','setconf','wg0',keyfile)
            command(['ip','-n',config['namespace'],'addr','add','10.79.0.1/16','dev','wg0'])
            command(['ip','-n',config['namespace'],'link','set','wg0','mtu','1380'])
            self.ns('sysctl','-qw','net.ipv4.ip_forward=1')
            self.ns('sysctl','-qw','net.ipv6.conf.all.disable_ipv6=1')
            self.ns('iptables-restore',input=filter_text(config))
            command(['ip','-n',config['namespace'],'link','set','wg0','up'])
            public = self.ns('wg','show','wg0','public-key').stdout.strip()
            state = dict(config=config, server_public_key=public,
                namespace_inode=Path('/var/run/netns',config['namespace']).stat().st_ino,
                host_link_ifindex=host_index,transport=transport,
                public_cloud_ingress_configured=False, host_routes_or_firewall_changed=False,
                host_udp_transport=transport is None)
            path=self.private/'gateway-runtime.json'
            with path.open('x',encoding='utf-8') as out:
                path.chmod(0o600); json.dump(state,out,indent=2)
            return state
        except BaseException as original:
            cleanup_errors=[]
            try:
                if created:
                    path=Path('/var/run/netns',config['namespace'])
                    if path.stat().st_ino!=namespace_inode:raise ValueError('Gateway inode changed; preserve namespace')
                    command(['ip','netns','delete',config['namespace']])
                # Only recorded ifindices; a reused fixed name is never enough.
                for candidate,index,scope in ((HOST_LINK,host_index,['ip']),
                        (WG_LINK,wg_index,['ip','-n',transport_namespace] if transport else ['ip'])):
                    if index is None:continue
                    if len(scope)>1 and Path('/run/netns',transport_namespace).stat().st_ino!=transport['inode']:
                        raise ValueError('Transport inode changed; preserve interface')
                    found=subprocess.run([*scope,'-j','link','show',candidate],capture_output=True,text=True,timeout=10)
                    if found.returncode==1:continue  # Peer deletion normally removes this device.
                    if found.returncode or json.loads(found.stdout)[0]['ifindex']!=index:
                        raise ValueError('Interface identity changed; preserve '+candidate)
                    command([*scope,'link','delete',candidate])
            except Exception as error:cleanup_errors.append(str(error))
            if cleanup_errors:raise RuntimeError(str(original)+'; gateway rollback refused: '+'; '.join(cleanup_errors)) from original
            raise

    def stop(self):
        path=self.private/'gateway-runtime.json'
        network_guard.trusted(path)
        state=json.loads(path.read_text(encoding='utf-8'))
        namespace=self.config['namespace']
        if state['config']!=self.config or Path('/var/run/netns',namespace).stat().st_ino!=state['namespace_inode']:
            raise ValueError('Gateway namespace ownership changed')
        link=json.loads(command(['ip','-j','link','show',HOST_LINK]).stdout)[0]
        if link['ifindex']!=state['host_link_ifindex']:
            raise ValueError('Gateway host veth identity changed')
        if self.ns('wg','show','wg0','public-key').stdout.strip()!=state['server_public_key']:
            raise ValueError('Gateway key changed; refusing removal')
        # Stop the SSH relay before deletion; no process may retain this namespace.
        if command(['ip','netns','pids',namespace]).stdout.strip():
            raise ValueError('Stop owned gateway listener processes before namespace removal')
        command(['ip','netns','delete',namespace]);path.unlink()
