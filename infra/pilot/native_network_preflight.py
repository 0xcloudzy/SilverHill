"""Read network prerequisites on the shared ARM host; save a private report only."""
import argparse
import hashlib
import ipaddress
import json
import os
import platform
import secrets
import shlex
import shutil
import socket
import stat
import subprocess
import sys
from pathlib import Path

DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
ENV = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C.UTF-8'}
SUBNETS = ('10.189.0.0/16', '10.190.0.0/24')
IMAGES = (
    'sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57',
    'sha256:c5f12e3dd4a73e8954816518f6a5c8b780cc48701d6fe5ec36155a9aa864011d',
)
REPORTS = Path('/opt/silverhill-pilots/arm-network-20261108')


def call(words, check=True):
    return subprocess.run(words, check=check, capture_output=True, text=True, env=ENV, timeout=15)


def inventory():
    return sorted(call(DOCKER + ['ps', '-a', '--no-trunc', '--format', '{{.ID}} {{.State}}']).stdout.splitlines())


def collisions(values):
    result = []
    for value in values:
        if value == 'default': continue
        existing = ipaddress.ip_network(value, strict=False)
        # A default route is expected; explicit broad private routes still collide.
        if existing.prefixlen and existing.version == 4:
            for proposed in SUBNETS:
                if existing.overlaps(ipaddress.ip_network(proposed)):
                    result.append(dict(existing=str(existing), proposed=proposed))
    return result


def root_directory(path):
    for parent in (path, *path.parents):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022 or stat.S_ISLNK(info.st_mode):
            raise ValueError('Untrusted report directory')


def find_tools(names):
    commands, resolved = {}, {}
    for name in names:
        found = shutil.which(name, path=ENV['PATH'])
        if not found: raise ValueError('Missing prerequisite: ' + name)
        # Multicall programs (xtables/kmod) select their function via argv[0].
        # Invoke the named alias; record its resolved target for inspection only.
        commands[name] = found
        resolved[name] = str(Path(found).resolve(strict=True))
    return commands, resolved


def collect(report):
    original = inventory()
    report['original_container_count'] = len(original)
    if len(original) != 46 or any(row.rsplit(' ', 1)[1] not in ('exited', 'created') for row in original):
        raise ValueError('Require 46 stopped originals and no active fixture')
    try:
        tools, resolved = find_tools(('ip', 'iptables', 'ip6tables', 'iptables-save', 'ip6tables-save',
                     'modprobe', 'rmmod', 'tc', 'wg', 'runsc', 'systemd-run', 'systemctl'))
        report['tool_paths'] = tools
        report['tool_resolved_paths'] = resolved
        info = json.loads(call(DOCKER + ['info', '--format', '{{json .}}']).stdout)
        report['docker'] = {key: info.get(key) for key in (
            'ServerVersion', 'OSType', 'Architecture', 'CgroupVersion', 'CgroupDriver', 'DefaultRuntime')}
        report['docker']['runtime_names'] = sorted(info.get('Runtimes', {}))
        if info.get('OSType') != 'linux' or info.get('Architecture') not in ('arm64', 'aarch64') \
                or 'runsc' not in info.get('Runtimes', {}):
            raise ValueError('Native Linux ARM64/runsc profile differs')
        config_path = Path('/etc/docker/daemon.json')
        daemon = json.loads(config_path.read_text()) if config_path.exists() else {}
        # Never expose private runtime arguments, registry config or daemon contents.
        report['firewall_backend'] = daemon.get('firewall-backend', 'iptables')
        if report['firewall_backend'] != 'iptables' or daemon.get('iptables', True) is not True:
            raise ValueError('Existing guard requires Docker iptables backend; review without switching it')
        report['iptables_version'] = call([tools['iptables'], '--version']).stdout.strip()
        report['ip6tables_version'] = call([tools['ip6tables'], '--version']).stdout.strip()
        # Only list existing chains; never create, append, flush, restore or delete rules.
        rows = call([tools['iptables'], '-w', '5', '-S', 'FORWARD']).stdout.splitlines()
        forward = [shlex.split(row) for row in rows if row.startswith('-A ')]
        report['first_ipv4_forward_rule'] = forward[0] if forward else None
        report['ipv4_forward_rule_count'] = len(forward)
        user = call([tools['iptables'], '-w', '5', '-S', 'DOCKER-USER'])
        report['docker_user_chain_present'] = user.returncode == 0
        if not forward or forward[0] != ['-A', 'FORWARD', '-j', 'DOCKER-USER']:
            raise ValueError('Current forwarding order differs from the existing guard contract')
        report['bridge_filtering'] = dict(
            module_loaded=Path('/sys/module/br_netfilter').exists(),
            global_flags={p.name: p.read_text().strip() for p in Path('/proc/sys/net/bridge').glob('bridge-nf-*')},
            per_bridge_flags={str(p.relative_to('/sys/class/net')): p.read_text().strip()
                              for p in Path('/sys/class/net').glob('*/bridge/nf_call_*')})
        networks = call(DOCKER + ['network', 'ls', '-q']).stdout.split()
        subnets = []
        if networks:
            for row in json.loads(call(DOCKER + ['network', 'inspect', *networks]).stdout):
                subnets += [item['Subnet'] for item in row.get('IPAM', {}).get('Config') or [] if item.get('Subnet')]
        routes = json.loads(call([tools['ip'], '-j', '-4', 'route', 'show', 'table', 'all']).stdout)
        overlap = collisions(subnets + [row['dst'] for row in routes if row.get('dst')])
        report['proposed_private_subnets'] = list(SUBNETS)
        report['subnet_collisions'] = overlap
        if overlap: raise ValueError('Proposed test subnet overlaps existing routes or networks')
        report['existing_namespace_count'] = len(call([tools['ip'], 'netns', 'list']).stdout.splitlines())
        identities = json.loads(call(DOCKER + ['image', 'inspect', *IMAGES]).stdout)
        if len(identities) != len(IMAGES): raise ValueError('Missing native image identity')
        for expected, image in zip(IMAGES, identities):
            if image['Id'] != expected or image['Architecture'] != 'arm64' or image['Os'] != 'linux' \
                    or image['Config'].get('User') != '1000:1000' or image['Config'].get('Volumes'):
                raise ValueError('Accepted native image profile differs')
        report['native_image_ids_verified'] = list(IMAGES)
        available = int(next(row.split()[1] for row in Path('/proc/meminfo').read_text().splitlines()
                             if row.startswith('MemAvailable:'))) * 1024
        usage = shutil.disk_usage(info['DockerRootDir'])
        report['host_resources'] = dict(available_memory_bytes=available, docker_disk_free_bytes=usage.free)
        if available < 2 * 1024**3 or usage.free < max(2 * 1024**3, usage.total // 10) + 128 * 1024**2:
            raise ValueError('Insufficient reserve for a future small bounded network pilot')
        report['independent_cleanup_supported'] = hasattr(os, 'pidfd_open') and hasattr(__import__('signal'), 'pidfd_send_signal')
        if not report['independent_cleanup_supported']: raise ValueError('Missing kernel process-identity support')
        report['status'] = 'passed-read-only-network-preflight'
    finally:
        report['original_inventory_preserved'] = inventory() == original
        report['zero_running_containers'] = not call(DOCKER + ['ps', '-q']).stdout.strip()
        if not report['original_inventory_preserved'] or not report['zero_running_containers']:
            raise ValueError('Container inventory changed while reading prerequisites')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    args = parser.parse_args()
    if sys.platform != 'linux' or os.geteuid() != 0 or socket.gethostname() != args.expected_host \
            or args.expected_host != 'hack0n2025-vm' or platform.machine() not in ('arm64', 'aarch64'):
        raise ValueError('Require root on the reviewed native ARM host')
    root_directory(REPORTS.parent)
    if not REPORTS.exists(): REPORTS.mkdir(mode=0o700)
    root_directory(REPORTS)
    report = dict(status='failed-preflight', scope='read-only prerequisite inspection; report file only',
        failures=[], network_guard_tested=False, vpn_tested=False, public_cloud_rules_changed=False,
        host_network_settings_changed=False, containers_started=False,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    try: collect(report)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        report['status'] = 'failed-preflight';report['failures'].append(type(error).__name__ + ': ' + str(error))
        if isinstance(error, subprocess.CalledProcessError): report['operation_stderr'] = (error.stderr or '')[-1500:]
    path = REPORTS / ('preflight-' + secrets.token_hex(8) + '.json')
    with path.open('x', encoding='utf-8') as output:
        path.chmod(0o600);output.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2));print('Report: ' + str(path))
    return 0 if report['status'] == 'passed-read-only-network-preflight' else 1


if __name__ == '__main__':
    os.umask(0o077)
    try: raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + str(error), file=sys.stderr);raise SystemExit(1)
