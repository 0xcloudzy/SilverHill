"""Build the source-only workspace image locally; send only its public client code."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_python_service import BASE

HERE=Path(__file__).resolve().parent
TOOLS=re.compile(r'busybox:1\.37@sha256:[0-9a-f]{64}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--architecture',choices=('amd64','arm64'),required=True)
    parser.add_argument('--base',required=True);parser.add_argument('--tools-base',required=True)
    parser.add_argument('--tag',required=True);parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    if not BASE.fullmatch(args.base) or not TOOLS.fullmatch(args.tools_base) \
            or not re.fullmatch(r'silverhill-workspace:[a-z0-9][a-z0-9.-]{0,60}',args.tag) or args.tag.endswith(':latest'):
        raise ValueError('Use pinned official bases and a new versioned workspace tag')
    if args.report.exists():raise FileExistsError('Preserve build report')
    endpoint='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
    docker=['docker','--host',endpoint];environment=os.environ.copy()
    for key in ('DOCKER_HOST','DOCKER_CONTEXT','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH'): environment.pop(key,None)
    def run(words,timeout=30,check=True):
        result=subprocess.run(docker+words,capture_output=True,text=True,timeout=timeout,env=environment)
        if check and result.returncode: raise RuntimeError((result.stderr or result.stdout)[-6000:])
        return result
    if run(['image','inspect',args.tag],check=False).returncode==0:raise ValueError('Use a fresh image tag')
    for base in (args.base,args.tools_base):
        run(['pull','--platform','linux/'+args.architecture,base],timeout=180)
        info=json.loads(run(['image','inspect',base]).stdout)[0]
        if info['Architecture']!=args.architecture or info['Os']!='linux':raise ValueError('Base platform differs')
    with tempfile.TemporaryDirectory(prefix='silverhill-workspace-build-') as temp:
        shutil.copyfile(HERE/'workspace_client.py',Path(temp)/'workspace_client.py')
        run(['build','--platform','linux/'+args.architecture,'--network','none','--provenance=false','--sbom=false',
             '--build-arg','BASE_IMAGE='+args.base,'--build-arg','TOOLS_IMAGE='+args.tools_base,
             '-f',str(HERE/'images/workspace.Dockerfile'),'--tag',args.tag,temp],timeout=180)
    info=json.loads(run(['image','inspect',args.tag]).stdout)[0]
    if info['Architecture']!=args.architecture or info['Os']!='linux' or info['Config'].get('User')!='1000:1000' \
            or info['Config'].get('Volumes'):raise ValueError('Workspace output platform/user/volumes differs')
    result=dict(status='built-not-native-gvisor-validated',architecture=args.architecture,image_id=info['Id'],
                tag=args.tag,base=args.base,tools_base=args.tools_base)
    with args.report.open('x',encoding='utf-8') as output:json.dump(result,output,indent=2);output.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()
