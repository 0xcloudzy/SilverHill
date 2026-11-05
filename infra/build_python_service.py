"""Build a private stdlib Python service locally, from a pinned native-platform base.

Copies only reviewed release files and the empty dependency lock into a temporary
build context. Does not contact cloud accounts, publish images or change old tags.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = re.compile(r'python:3\.(?:12|13|14)-slim@sha256:[0-9a-f]{64}')
TAG = re.compile(r'silverhill-[a-z][a-z0-9-]{0,40}:[a-z0-9][a-z0-9.-]{0,60}')


def source_files(service):
    service = Path(service)
    if service.is_symlink() or (service/'release').is_symlink() or (service/'requirements.lock').is_symlink():
        raise ValueError('Symlinked build inputs are forbidden')
    lock = (service/'requirements.lock').read_text(encoding='utf-8-sig')
    if any(line.strip() and not line.lstrip().startswith('#') for line in lock.splitlines()):
        raise ValueError('This builder handles stdlib-only services; dependencies need a separate reviewed build')
    release = service/'release'
    if not release.is_dir() or not (release/'server.py').is_file():
        raise ValueError('Expected release/server.py')
    files = []
    for path in sorted(release.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlinked release input forbidden')
        if '__pycache__' in path.relative_to(release).parts:
            continue
        if path.is_dir():
            continue
        if not path.is_file() or any(part.startswith('.') or part=='__pycache__' for part in path.relative_to(release).parts) \
                or path.suffix.lower() in ('.pem', '.key', '.pyc', '.pfx', '.dump', '.zip', '.tar'):
            raise ValueError('Unexpected private/generated release input: '+path.name)
        files.append(path)
    if len(files) > 256 or sum(path.stat().st_size for path in files) > 16*1024**2:
        raise ValueError('Release exceeds this bounded builder')
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--service', type=Path, required=True)
    parser.add_argument('--architecture', choices=('amd64', 'arm64'), required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if not BASE.fullmatch(args.base) or not TAG.fullmatch(args.tag) or args.tag.endswith(':latest'):
        parser.error('Use a pinned official Python slim base and a fresh versioned silverhill tag')
    if args.report.exists():
        raise FileExistsError('Preserve the existing build report')
    files = source_files(args.service)
    endpoint = 'npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
    docker = ['docker', '--host', endpoint]
    env = os.environ.copy()
    for key in ('DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'):
        env.pop(key, None)
    def call(words, timeout=30, check=True):
        return subprocess.run(docker+words, text=True, capture_output=True, timeout=timeout, check=check, env=env)
    if call(['image','inspect',args.tag],check=False).returncode==0:
        raise ValueError('Use a new tag; do not overwrite the frozen service')
    # Validate the actual base config, not just a potentially misleading output label.
    call(['pull','--platform','linux/'+args.architecture,args.base],timeout=180)
    base = json.loads(call(['image','inspect',args.base]).stdout)[0]
    if base.get('Architecture')!=args.architecture or base.get('Os')!='linux':
        raise ValueError('Pinned base platform differs; refusing build')
    dockerfile = HERE/'images/python-service.Dockerfile'
    with tempfile.TemporaryDirectory(prefix='silverhill-build-') as temp:
        context=Path(temp); (context/'release').mkdir(); (context/'data-seed').mkdir()
        (context/'data-seed/.keep').write_text('')
        shutil.copyfile(args.service/'requirements.lock',context/'requirements.lock')
        checks={}
        for path in files:
            relative=path.relative_to(args.service/'release')
            target=context/'release'/relative; target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,target)
            checks[relative.as_posix()]=hashlib.sha256(target.read_bytes()).hexdigest()
        call(['build','--platform','linux/'+args.architecture,'--network','none',
              '--provenance=false','--sbom=false','--build-arg','BASE_IMAGE='+args.base,
              '-f',str(dockerfile),'--tag',args.tag,str(context)],timeout=240)
    image=json.loads(call(['image','inspect',args.tag]).stdout)[0]
    if image.get('Architecture')!=args.architecture or image.get('Os')!='linux' \
            or image['Config'].get('User')!='1000:1000' or image['Config'].get('Volumes'):
        raise ValueError('Built image platform/user/volume validation failed')
    result=dict(status='built-not-native-runtime-validated', architecture=args.architecture,
                os='linux',tag=args.tag,image_id=image['Id'],base=args.base,source_sha256=checks,
                dockerfile_sha256=hashlib.sha256(dockerfile.read_bytes()).hexdigest(),
                rootfs_diff_ids=image['RootFS']['Layers'],
                scope='Local image build; ARM build on x86 uses emulation, not native gVisor acceptance')
    with args.report.open('x',encoding='utf-8',newline='\n') as output:
        json.dump(result,output,indent=2); output.write('\n')
    print(json.dumps({'status':result['status'],'architecture':args.architecture,'image_id':image['Id']}))


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        print((error.stderr or error.stdout or str(error))[-6000:], file=sys.stderr)
        raise SystemExit(1)
