"""Capture a checksum-verified JSON report from an existing SSH output stream."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BEGIN = 'SILVERHILL_REPORT_BEGIN'
END = 'SILVERHILL_REPORT_END'
HASH = 'SILVERHILL_REPORT_SHA256='
MAX_BYTES = 1024 * 1024


def decode_stream(data):
    if len(data) > MAX_BYTES:
        raise ValueError('Report stream exceeds the finite capture limit')
    normalized = data.replace(b'\r\n', b'\n')
    expression = (rb'(?:^|\n)' + BEGIN.encode() + rb'\n(.*?)\n' + END.encode() +
                  rb'\n' + HASH.encode() + rb'([0-9a-f]{64})(?:\n|$)')
    matches = list(re.finditer(expression, normalized, re.S))
    if len(matches) != 1 or normalized.count(BEGIN.encode()) != 1 or normalized.count(END.encode()) != 1:
        raise ValueError('Expected one complete unambiguous report frame')
    payload = matches[0][1] + b'\n'
    if hashlib.sha256(payload).hexdigest().encode() != matches[0][2]:
        raise ValueError('Report payload checksum mismatch')
    report = json.loads(payload)
    if not isinstance(report, dict) or not isinstance(report.get('status'), str) or not isinstance(report.get('checks'), list):
        raise ValueError('Expected a structured test report')
    return report, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report, payload = decode_stream(sys.stdin.buffer.read(MAX_BYTES+1))
    with args.out.open('xb') as output:
        output.write(payload)
    print(json.dumps({'saved':str(args.out),'status':report['status'],
                      'sha256':hashlib.sha256(payload).hexdigest()}))


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError) as error:
        print(f'Report capture refused: {error}',file=sys.stderr);raise SystemExit(1)
