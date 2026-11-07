#!/usr/bin/python3 -I
"""Opt-in SFTP inside an assigned source-only workspace; never host SFTP."""
import contextlib
import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SLOTS = Path('/run/silverhill-access')
SERVER = '/usr/local/libexec/sftp-server'
SECONDS = 300
LIMIT = 2
SUPERVISOR = 'import subprocess,sys;subprocess.run(sys.argv[1:],timeout=300,check=True)'


def trusted(path):
    for item in (path, *path.parents):
        info = item.lstat()
        if not item.is_absolute() or stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Transfer configuration/code must be root-owned and not team-writable')


def load_broker():
    path = Path(__file__).resolve().with_name('team_access.py')
    trusted(path)
    spec = importlib.util.spec_from_file_location('silverhill_transfer_broker', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def admission(team, broker):
    """Two aggregate transfer slots per team, across separate SSH connections."""
    import fcntl
    if not isinstance(team, str) or not team.isascii() or not team.isdigit() or str(int(team)) != team or not 1 <= int(team) <= 250:
        raise ValueError('Invalid transfer team identity')
    SLOTS.mkdir(mode=0o700, exist_ok=True)
    broker.trusted(SLOTS, directory=True)
    active = None
    try:
        for number in range(LIMIT):
            path = SLOTS / f'team{int(team):03}-transfer-{number}.lock'
            descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077 or info.st_nlink != 1:
                os.close(descriptor)
                raise ValueError('Untrusted transfer admission file')
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                active = descriptor
                break
            except BlockingIOError:
                os.close(descriptor)
        if active is None:
            raise ValueError('Two file transfers are already open for this team; close one and retry')
        yield active
    finally:
        if active is not None:
            os.close(active)


def command(docker, identity):
    return docker + ['exec', '-i', '--user', '1000:1000', '--workdir', '/workspace/challenges',
        '--env', 'HOME=/workspace/challenges', identity,
        'python', '-I', '-B', '-c', SUPERVISOR, SERVER,
        '-e', '-l', 'ERROR', '-u', '077', '-d', '/workspace/challenges',
        '-P', 'symlink,hardlink,copy-data,users-groups-by-id']


def execute(policy, team, broker):
    if policy.get('participant_access_enabled') is not True or policy.get('workspace_access_enabled') is not True \
            or policy.get('workspace_file_transfer_enabled') is not True:
        raise ValueError('Source file transfer is disabled pending organizer validation')
    if policy.get('storage_required') is not True:
        raise ValueError('Source transfer requires verified bounded storage')
    workspace = broker.load_workspace_module()
    item = workspace.selection(policy, team)
    workspace.verify_runtime(broker)
    broker.load_storage(Path(policy['storage_state'])).verify(set(workspace.mounts(policy, team).values()))
    workspace.verify_socket(policy, team, broker.trusted)
    with admission(team, broker) as slot:
        info = json.loads(subprocess.check_output(broker.DOCKER + ['inspect', item['container']], timeout=10))[0]
        workspace.validate(info, policy, team)
        if not info['State'].get('Running') or info['State'].get('Paused'):
            raise ValueError('Workspace unavailable or source reset in progress; reconnect after it finishes')
        # Use the validated immutable container identity. No TTY, shell or user path/command.
        # The Docker attach client also holds admission if the SSH/sudo parent dies.
        subprocess.run(command(broker.DOCKER, info['Id']), check=True, timeout=SECONDS + 15,
                       pass_fds=(slot,))


def main():
    import pwd
    if os.geteuid() != 0 or len(sys.argv) != 1 or 'SUDO_UID' not in os.environ:
        raise ValueError('Use the organizer-configured SFTP/sudo entry point without arguments')
    trusted(Path(__file__).resolve())
    broker = load_broker()
    broker.trusted(broker.POLICY)
    uid = int(os.environ['SUDO_UID'])
    account = pwd.getpwuid(uid)
    team = broker.caller_team(uid, account.pw_name)
    policy = json.loads(broker.POLICY.read_text(encoding='utf-8'))
    execute(policy, team, broker)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, KeyboardInterrupt, subprocess.SubprocessError) as error:
        print('Source transfer refused or failed: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
