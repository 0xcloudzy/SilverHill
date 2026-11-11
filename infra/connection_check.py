"""One declared service TCP connection; sends no application request or flag."""
import argparse
import json
import socket
import time

SERVICES = {'secretbin': (2, 8080), 'archiveroom': (3, 8081),
            'telemetry-hub': (4, 8084), 'kvs-net': (5, 8082),
            'byte-calc': (6, 8088), 'bit-vault': (7, 8085)}


def check(team, service, timeout=5):
    if type(team) is not int or not 1 <= team <= 250 or service not in SERVICES:
        raise ValueError('Use a declared team number and service')
    if not 0 < timeout <= 10:
        raise ValueError('Use a bounded timeout')
    suffix, port = SERVICES[service]
    host = f'10.78.{team}.{suffix}'
    started = time.monotonic()
    result = {'host': host, 'port': port, 'phase': 'tcp-connect',
              'application_bytes_sent': 0, 'application_protocol_tested': False}
    try:
        with socket.create_connection((host, port), timeout=timeout):
            result.update(status='connected', next='TCP routing/listener worked; application response is a separate check')
    except OSError as error:
        result.update(status='connection-failed', error=type(error).__name__, detail=str(error),
                      next='Check current VPN handshake/routes, live session and service status; source transfer uses a different endpoint')
    result['elapsed_seconds'] = round(time.monotonic()-started, 3)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--team', type=int, required=True)
    parser.add_argument('--service', choices=SERVICES, required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.team, args.service), indent=2))
