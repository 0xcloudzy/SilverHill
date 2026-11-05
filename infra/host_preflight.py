"""Read-only Linux readiness inspection. No cloud API, installs, pulls or service changes."""
import argparse
import json
import platform
import shutil
import subprocess
from pathlib import Path

from platform_images import architecture, load, verify_loaded
from workspaces import service_specs

DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']


def run(arguments):
    return subprocess.check_output(arguments, text=True, timeout=20)


def assess(facts, lock, images, services=(), service_images=None, storage_mib=0):
    blockers, review = [], []
    try:
        verify_loaded(lock, images, facts['architecture'])
    except (ValueError, KeyError, TypeError) as error:
        blockers.append(str(error))
    if facts.get('os') != 'Linux':
        blockers.append('Native Linux host required')
    if facts.get('docker_os') != 'linux' or facts.get('docker_architecture') != lock['architecture']:
        blockers.append('Local Docker engine platform differs')
    if 'runsc' not in facts.get('runtimes', []):
        blockers.append('gVisor is not registered; installation/restart requires a separate approved change')
    if facts.get('cgroup_version') != '2':
        blockers.append('This deployment requires the tested cgroup v2 setup')
    missing = [name for name, present in facts.get('tools', {}).items() if not present]
    if missing:
        blockers.append('Missing host prerequisites: '+', '.join(missing))
    reserve = max(2048 * 1024**2, facts['disk_total_bytes']//10)
    if facts['disk_free_bytes'] - storage_mib * 1024**2 < reserve:
        blockers.append('Bounded storage would consume the backing-disk reserve')
    for spec in services:
        info = (service_images or {}).get(spec['image'], {})
        if info.get('Id') != spec['image'] or info.get('Architecture') != lock['architecture'] \
                or info.get('Os') != 'linux' or info.get('Config', {}).get('User') != '1000:1000' \
                or info.get('Config', {}).get('Volumes'):
            blockers.append('Service '+spec['slug']+' image/platform/user/implicit-volume verification failed')
    if facts.get('running_containers'):
        review.append('Existing workloads present: preserve their containers, volumes, networks, firewall and Docker configuration')
    if facts.get('existing_silverhill'):
        blockers.append('Existing /opt/silverhill installation: refuse path reuse until individually reviewed')
    review.extend(['Host firewall/NSG, VPN, storage mounts and native gVisor execution still need approved verification',
                   'No capacity guarantee: measure native service/checker load before event sizing'])
    return dict(status='blocked' if blockers else 'prerequisites-present-not-deployed',
                blockers=blockers, review=review, facts=facts,
                scope='Read-only prerequisites only; not permission to deploy or proof of isolation')


def collect():
    if platform.system() != 'Linux':
        raise ValueError('Run on Linux only, after permission to access that machine')
    info = json.loads(run(DOCKER+['info', '--format', '{{json .}}']))
    usage = shutil.disk_usage('/var/lib')
    # Deliberately exclude environment, labels, command lines, keys and application data.
    running = [json.loads(line) for line in run(DOCKER+['ps', '--format',
               '{{json .ID}}']).splitlines() if line.strip()]
    facts = dict(os=platform.system(), architecture=architecture(platform.machine()),
                 kernel=platform.release(), docker_os=info.get('OSType'),
                 docker_architecture=architecture(info['Architecture']),
                 runtimes=sorted(info.get('Runtimes', {})), cgroup_version=info.get('CgroupVersion'),
                 cpu_count=info.get('NCPU'), memory_bytes=info.get('MemTotal'),
                 disk_total_bytes=usage.total, disk_free_bytes=usage.free,
                 running_containers=running,
                 existing_silverhill=Path('/opt/silverhill').exists() or Path('/opt/silverhill').is_symlink(),
                 tools={name: bool(shutil.which(name)) for name in
                        ['ip', 'iptables', 'wg', 'sshd', 'sudo', 'mkfs.ext4', 'losetup', 'mount', 'findmnt', 'runsc']})
    return facts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform-lock', type=Path, required=True)
    parser.add_argument('--services', type=Path)
    parser.add_argument('--storage-mib', type=int, default=0)
    args = parser.parse_args()
    if args.storage_mib < 0:
        parser.error('Storage allowance must be nonnegative')
    lock = load(args.platform_lock)
    services = service_specs(args.services) if args.services else []
    facts = collect()
    images, service_images, missing = {}, {}, []
    for role, identity in lock['images'].items():
        try:
            images[role] = json.loads(run(DOCKER+['image', 'inspect', identity]))[0]
        except subprocess.CalledProcessError:
            missing.append(role)
    for spec in services:
        try:
            service_images[spec['image']] = json.loads(run(DOCKER+['image', 'inspect', spec['image']]))[0]
        except subprocess.CalledProcessError:
            missing.append(spec['slug'])
    result = assess(facts, lock, images, services, service_images, args.storage_mib)
    if missing:
        result['blockers'].append('Images missing locally: '+', '.join(missing))
        result['status'] = 'blocked'
    print(json.dumps(result, indent=2))
    return 1 if result['blockers'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
