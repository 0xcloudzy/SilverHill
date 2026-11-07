#!/usr/bin/python3 -I
"""Optional SSH entry: exact SFTP subsystem requests or the unchanged shell gate."""
import os
import sys

SUBSYSTEMS = {'internal-sftp', '/usr/lib/openssh/sftp-server'}


def dispatch(command):
    # OpenSSH 9.6 assembles an argument-free subsystem as "%s %s", leaving
    # one ASCII space; newer versions omit it. Accept only these exact forms,
    # without stripping arbitrary whitespace or allowing subsystem arguments.
    if command in SUBSYSTEMS or command in {value + ' ' for value in SUBSYSTEMS}:
        return '/usr/bin/sudo', ['sudo', '-n', '--', '/opt/silverhill/team_transfer.py']
    return '/opt/silverhill/ssh_gate.py', ['/opt/silverhill/ssh_gate.py']


if __name__ == '__main__':
    executable, words = dispatch(os.environ.get('SSH_ORIGINAL_COMMAND', ''))
    os.execv(executable, words)
