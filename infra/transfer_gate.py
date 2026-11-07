#!/usr/bin/python3 -I
"""Optional SSH entry: exact SFTP subsystem requests or the unchanged shell gate."""
import os
import sys

SUBSYSTEMS = {'internal-sftp', '/usr/lib/openssh/sftp-server'}


def dispatch(command):
    if command in SUBSYSTEMS:
        return '/usr/bin/sudo', ['sudo', '-n', '--', '/opt/silverhill/team_transfer.py']
    return '/opt/silverhill/ssh_gate.py', ['/opt/silverhill/ssh_gate.py']


if __name__ == '__main__':
    executable, words = dispatch(os.environ.get('SSH_ORIGINAL_COMMAND', ''))
    os.execv(executable, words)
