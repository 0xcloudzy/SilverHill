#!/usr/bin/python3 -I
"""Unprivileged SSH forced-command parser. Never passes a participant command to a host shell."""
import os
import re
import shlex
import sys


def request(value):
    words = shlex.split(value)
    if not words or words == ['workspace']:
        return ['workspace']
    if len(words)!=2 or words[0] not in {'shell','status','logs','start','stop','restart','reset-source'} \
            or not re.fullmatch(r'[a-z][a-z0-9-]{0,29}',words[1]):
        raise ValueError('Use: shell|status|logs|start|stop|restart|reset-source SERVICE; no host shell or forwarding')
    return words


if __name__=='__main__':
    try:
        words = request(os.environ.get('SSH_ORIGINAL_COMMAND',''))
    except ValueError as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(1)
    os.execv('/usr/bin/sudo',['sudo','-n','--','/opt/silverhill/team_access.py',*words])
