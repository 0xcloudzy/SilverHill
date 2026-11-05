"""Freeze locally loaded Linux image IDs for one native architecture. Never pulls/builds."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

ROLES = {'app', 'postgres', 'nginx', 'reset'}
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')


def architecture(value):
    aliases = {'amd64': 'amd64', 'x86_64': 'amd64', 'arm64': 'arm64', 'aarch64': 'arm64'}
    if not isinstance(value, str) or value not in aliases:
        raise ValueError('Only native Linux amd64 and arm64 are supported')
    return aliases[value]


def validate(document):
    if not isinstance(document, dict) or set(document) != {'schema_version', 'architecture', 'images'} \
            or type(document['schema_version']) is not int or document['schema_version'] != 1:
        raise ValueError('Unexpected platform lock schema')
    arch = architecture(document['architecture'])
    if document['architecture'] != arch or not isinstance(document['images'], dict) \
            or set(document['images']) != ROLES:
        raise ValueError('Use a canonical architecture and all four image roles')
    for role, value in document['images'].items():
        if not isinstance(value, str) or not DIGEST.fullmatch(value):
            raise ValueError(f'{role} must be an immutable local image ID')
    return document


def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def verify_loaded(lock, images, host_arch):
    validate(lock)
    if architecture(host_arch) != lock['architecture']:
        raise ValueError('Host architecture differs; emulation is not event acceptance')
    for role, identity in lock['images'].items():
        info = images[role]
        if info.get('Id') != identity or info.get('Os') != 'linux' \
                or info.get('Architecture') != lock['architecture']:
            raise ValueError(f'{role} identity or native Linux platform differs')
        if role == 'reset' and (info.get('Config', {}).get('Volumes') \
                or info.get('Config', {}).get('User', '') not in ('', '0', '0:0', 'root')):
            raise ValueError('Reset image must have no implicit volumes and a root default user')
    return lock


def freeze(arch, references, inspect):
    if set(references) != ROLES:
        raise ValueError('Provide all four image roles')
    images = {role: inspect(ref) for role, ref in references.items()}
    lock = dict(schema_version=1, architecture=architecture(arch),
                images={role: info['Id'] for role, info in images.items()})
    return verify_loaded(lock, images, arch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--architecture', choices=('amd64', 'arm64'), required=True)
    for role in sorted(ROLES):
        parser.add_argument('--' + role, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError('Preserve the existing platform lock')
    endpoint = 'npipe:////./pipe/dockerDesktopLinuxEngine' if os.name == 'nt' else 'unix:///var/run/docker.sock'
    environment = os.environ.copy()
    for key in ('DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'):
        environment.pop(key, None)
    def inspect(ref):
        return json.loads(subprocess.check_output(
            ['docker', '--host', endpoint, 'image', 'inspect', ref], text=True, timeout=20, env=environment))[0]
    lock = freeze(args.architecture, {role: getattr(args, role) for role in ROLES}, inspect)
    with args.out.open('x', encoding='utf-8', newline='\n') as output:
        json.dump(lock, output, indent=2); output.write('\n')
    print(json.dumps({'status': 'frozen-not-deployed', 'architecture': args.architecture,
                      'output': str(args.out)}))


if __name__ == '__main__':
    main()
