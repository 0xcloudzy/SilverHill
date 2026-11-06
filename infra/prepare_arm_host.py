"""Explicit, backed-up ARM64 prerequisite installation; no game or VPN deployment.

Run only in an approved Linux root session. Installs signed release-channel runsc
and Ubuntu WireGuard tools; retains old containers, images, volumes and files.
"""
import argparse
import json
import os
import platform
import shutil
import socket
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
ENV = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
       'LANG': 'C.UTF-8', 'DEBIAN_FRONTEND': 'noninteractive', 'NEEDRESTART_MODE': 'l'}
DAEMON = Path('/etc/docker/daemon.json')
KEY = Path('/usr/share/keyrings/gvisor-archive-keyring.gpg')
REPO = Path('/etc/apt/sources.list.d/gvisor.list')


def run(words, capture=False, timeout=60):
    return subprocess.run(words, check=True, text=True, env=ENV,
                          stdout=subprocess.PIPE if capture else None, timeout=timeout).stdout


def trusted_parent(path):
    for parent in (path, *path.parents):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Expected root-owned, non-writable directory: '+str(parent))


def container_rows():
    # Deliberately omit environment, commands, labels, credentials and app data.
    output = run(DOCKER + ['ps', '-a', '--no-trunc', '--format', '{{.ID}}'], True)
    rows = []
    for identity in output.split():
        row = json.loads(run(DOCKER + ['inspect', '--format',
            '{"id":{{json .Id}},"name":{{json .Name}},"running":{{json .State.Running}},'
            '"restart":{{json .HostConfig.RestartPolicy}}}', identity], True))
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--apply', action='store_true', help='Actually install and suspend old auto-start policies')
    args = parser.parse_args()
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Use an approved Linux sudo session')
    if socket.gethostname() != args.expected_host or platform.machine() not in ('aarch64', 'arm64'):
        raise ValueError('Host name or ARM64 architecture differs; no changes made')
    os_release = platform.freedesktop_os_release()
    if os_release.get('ID') != 'ubuntu' or os_release.get('VERSION_ID') != '24.04':
        raise ValueError('This installer targets Ubuntu 24.04 only')
    if run(['/usr/bin/dpkg', '--print-architecture'], True).strip() != 'arm64':
        raise ValueError('Package architecture differs')
    for path in (DAEMON.parent, KEY.parent, REPO.parent):
        trusted_parent(path)
    for path in (DAEMON, KEY, REPO):
        if path.is_symlink():
            raise ValueError('Preserve symlinked configuration for manual review: '+str(path))
    if KEY.exists() or REPO.exists() or shutil.which('runsc', path=ENV['PATH']):
        raise ValueError('Existing/partial gVisor installation: review instead of overwriting')
    if DAEMON.exists() and json.loads(DAEMON.read_text()) != {}:
        raise ValueError('Docker settings changed since review; preserve and inspect them first')
    if shutil.disk_usage('/var/lib').free < 3 * 1024**3:
        raise ValueError('Less than 3 GiB free; review disk before installing')
    info = json.loads(run(DOCKER + ['info', '--format', '{{json .}}'], True))
    if info.get('CgroupVersion') != '2' or info.get('DefaultRuntime') != 'runc' \
            or set(info.get('Runtimes', {})) - {'runc', 'io.containerd.runc.v2'}:
        raise ValueError('Runtime/cgroup configuration differs from reviewed host')
    rows = container_rows()
    if any(row['running'] for row in rows):
        raise ValueError('Containers are running; nothing was stopped or changed')
    print('Preflight passed:', len(rows), 'stopped containers; ARM64/Ubuntu24.04/cgroup2.', flush=True)
    if not args.apply:
        print('Read-only check only. --apply installs prerequisites and suspends old container auto-start.'); return

    backup_parent = Path('/var/backups/silverhill')
    trusted_parent(backup_parent.parent)
    backup_parent.mkdir(mode=0o700, exist_ok=True)
    trusted_parent(backup_parent)
    backup = backup_parent / ('arm-prerequisites-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    backup.mkdir(mode=0o700)
    (backup/'containers-before.json').write_text(json.dumps(rows, indent=2)+'\n')
    if DAEMON.exists():
        shutil.copy2(DAEMON, backup/'daemon.before.json')
    else:
        (backup/'daemon.was-absent').touch()
    shutil.copy2(Path(__file__).resolve(), backup/'installer.py')
    print('Private backup:', backup, flush=True)
    print('Keeping all existing containers stopped; suspending their saved auto-start policies.', flush=True)
    for row in rows:
        if row['restart']['Name'] != 'no':
            run(DOCKER + ['update', '--restart=no', row['id']])
    # This is a narrow install, never apt upgrade/dist-upgrade or a Docker reinstall.
    run(['apt-get', 'update', '-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=30',
         '-o', 'Acquire::https::Timeout=30'], timeout=240)
    run(['apt-get', 'install', '-y', '--no-upgrade', '--no-remove', '--no-install-recommends',
         'ca-certificates', 'curl', 'gnupg', 'wireguard-tools'], timeout=300)
    run(['curl', '--fail', '--silent', '--show-error', '--max-time', '45',
         'https://gvisor.dev/archive.key', '--output', str(backup/'archive.key')])
    run(['gpg', '--batch', '--dearmor', '--output', str(KEY), str(backup/'archive.key')])
    KEY.chmod(0o644)
    with REPO.open('x') as output:
        output.write('deb [arch=arm64 signed-by='+str(KEY)+'] '
                     'https://storage.googleapis.com/gvisor/releases release main\n')
    REPO.chmod(0o644)
    run(['apt-get', 'update', '-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=30',
         '-o', 'Acquire::https::Timeout=30'], timeout=240)
    run(['apt-get', 'install', '-y', '--no-upgrade', '--no-remove', '--no-install-recommends', 'runsc'], timeout=300)
    runtime = shutil.which('runsc', path=ENV['PATH'])
    if not runtime:
        raise ValueError('Installed runsc not found; preserve backup and inspect')
    configured = json.loads(DAEMON.read_text()) if DAEMON.exists() else {}
    if 'runsc' not in configured.get('runtimes', {}):
        run([runtime, 'install'])
    # Registration only. No global host-UDS option and no change of default runtime.
    configured = json.loads(DAEMON.read_text())
    if set(configured) - {'runtimes', 'default-runtime'} or configured.get('default-runtime', 'runc') != 'runc':
        raise ValueError('Unexpected Docker settings after installation; review before reload')
    run(['systemctl', 'reload', 'docker'])
    info = json.loads(run(DOCKER + ['info', '--format', '{{json .}}'], True))
    if 'runsc' not in info.get('Runtimes', {}) or info.get('DefaultRuntime') != 'runc':
        raise ValueError('Runtime registration/default verification failed')
    after = container_rows()
    if {row['id'] for row in after} != {row['id'] for row in rows} or any(row['running'] for row in after):
        raise ValueError('Container state changed unexpectedly; review before proceeding')
    run([runtime, '--version'])
    run(['wg', '--version'])
    versions = run(['dpkg-query', '-W', '-f=${Package} ${Version}\n', 'runsc', 'wireguard-tools'], True)
    (backup/'installed-versions.txt').write_text(versions)
    shutil.copy2(DAEMON, backup/'daemon.after.json')
    print(versions, end='')
    print('PASS: prerequisites installed; runsc registered; default runc; zero running containers.')
    print('This installer did not configure/activate a VPN, create game containers, pull images or change cloud rules.')
    print('Backup:', backup)


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print('STOPPED:', str(error), file=sys.stderr)
        print('Preserve the backup and share this output; do not blindly rerun after a partial install.', file=sys.stderr)
        raise SystemExit(1)
