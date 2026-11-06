#!/usr/local/bin/python3 -I
"""Participant service controls through a team-scoped socket, never the Docker API."""
import json
import re
import socket
import sys

ACTIONS = {'start','stop','restart','reset-source','status','logs'}
LIMIT = 65536
SOCKET = '/run/silverhill-control/control.sock'


def request(words):
    if len(words) != 2 or words[0] not in ACTIONS or not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', words[1]):
        raise ValueError('Use: silverhill start|stop|status|logs|restart|reset-source SERVICE')
    return (' '.join(words)+'\n').encode('ascii')


def exchange(words, path=SOCKET):
    payload = request(words)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(125)
        client.connect(path); client.sendall(payload); client.shutdown(socket.SHUT_WR)
        data=bytearray()
        while True:
            chunk=client.recv(min(8192,LIMIT+1-len(data)))
            if not chunk: break
            data.extend(chunk)
            if len(data)>LIMIT: raise ValueError('Control response exceeds limit')
    result=json.loads(data)
    if not isinstance(result,dict) or set(result)!={'ok','output'} or type(result['ok']) is not bool \
            or not isinstance(result['output'],str):
        raise ValueError('Invalid control response')
    return result


def main():
    if not sys.argv[1:] or sys.argv[1:] in (['--help'],['help']):
        print('Your challenge sources are in /workspace/challenges/.\n'
              'Use: silverhill start|stop|status|logs|restart|reset-source SERVICE\n'
              'Source reset discards edits and preserves application data.'); return 0
    try:
        result=exchange(sys.argv[1:]); print(result['output'],end='' if result['output'].endswith('\n') else '\n')
        return 0 if result['ok'] else 1
    except (OSError,ValueError,UnicodeError) as error:
        print('Service control unavailable: '+str(error),file=sys.stderr); return 1


if __name__=='__main__': raise SystemExit(main())
