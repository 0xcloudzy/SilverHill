"""Prepare 256 MiB of bounded source/data storage for a two-team native pilot.

No containers, runtime changes, cloud calls or physical-disk formatting. Run on
the reviewed ARM64 host only. Existing state is preserved and never overwritten.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

STORAGE_SHA256 = '46f1edb4222664613fece2afbbb54ce74f5e87210dd1165d25466c8a68e0763c'
DEPLOY = Path('/opt/silverhill-pilots/arm-workspace-20261107')
IMAGES = ('sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57',
          'sha256:f0a15faa275ad9aa4110fe89820f8f17abf8235b80042ee8cd97bc8504ac1953')
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
ENV = {'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'LANG':'C.UTF-8'}


def command(words):
    return subprocess.check_output(words, text=True, timeout=20, env=ENV)


def load_helper(path):
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=STORAGE_SHA256:
        raise ValueError('Storage helper differs from the reviewed frozen version')
    spec=importlib.util.spec_from_file_location('silverhill_arm_pilot_storage',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def make_plan(storage):
    policy={'teams':{str(team):{'secretbin':{
        'source_volume':f'silverhill-team{team:03}-secretbin-source',
        'data_volume':f'silverhill-team{team:03}-secretbin-data'}} for team in (1,2)}}
    return storage.make_plan(policy,'azure-ws-pilot',source_mib=64,data_mib=64,inodes=4096)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64'):
        raise ValueError('Reviewed native ARM64 Linux sudo session required')
    if socket.gethostname()!=args.expected_host:
        raise ValueError('Host name differs; nothing changed')
    here=Path(__file__).resolve().parent
    helper=here/'storage.py'
    if not helper.exists(): helper=here.parent/'storage.py'
    storage=load_helper(helper);plan=make_plan(storage)
    if storage.total_mib(plan)!=256:raise ValueError('Unexpected allocation')
    if DEPLOY.exists() or DEPLOY.is_symlink() or Path(plan['root']).exists() or Path(plan['root']).is_symlink():
        raise ValueError('Existing pilot installation/storage: preserve it for review instead of rerunning')
    storage.trusted(DEPLOY.parent.parent,directory=True)
    if DEPLOY.parent.exists() or DEPLOY.parent.is_symlink(): storage.trusted(DEPLOY.parent,directory=True)
    original=set(command(DOCKER+['ps','-aq','--no-trunc']).split())
    if command(DOCKER+['ps','-q']).strip():raise ValueError('Running containers found; nothing changed')
    for identity in IMAGES:
        info=json.loads(command(DOCKER+['image','inspect',identity]))[0]
        if info.get('Id')!=identity or info.get('Os')!='linux' or info.get('Architecture')!='arm64' \
                or info['Config'].get('User')!='1000:1000' or info['Config'].get('Volumes'):
            raise ValueError('Expected reviewed service/workspace image identity')
    for tool in ('mkfs.ext4','mount','umount','findmnt','losetup','blkid','docker'):
        if not shutil.which(tool,path=ENV['PATH']):raise ValueError('Required existing tool missing: '+tool)
    for row in plan['volumes']:
        found=subprocess.run(DOCKER+['volume','inspect',row['name']],capture_output=True,text=True,timeout=20,env=ENV)
        if found.returncode==0:raise ValueError('Existing pilot volume: '+row['name'])
        command(DOCKER+['info','--format','{{.ServerVersion}}'])
    capacity=shutil.disk_usage('/var/lib');reserve=storage.require_capacity(plan,capacity.free,capacity.total)
    print(json.dumps({'status':'preflight-passed','allocation_mib':256,'volumes':4,
        'original_stopped_containers':len(original),'disk_reserve_bytes':reserve,
        'storage_root':plan['root'],'code_directory':str(DEPLOY)}),flush=True)
    if not args.apply:
        print('Read-only check only. --apply allocates the four new regular-file filesystems.');return
    DEPLOY.parent.mkdir(mode=0o755,exist_ok=True);DEPLOY.mkdir(mode=0o700)
    for source,name in ((helper,'storage.py'),(Path(__file__).resolve(),'prepare_native_workspace_storage.py')):
        with (DEPLOY/name).open('xb') as output:output.write(source.read_bytes())
        (DEPLOY/name).chmod(0o644)
    (DEPLOY/'storage-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    # Load the root-owned installed helper for mutation, not the staging directory.
    storage=load_helper(DEPLOY/'storage.py')
    result={'status':'preparing','storage_root':plan['root'],'allocation_mib':256}
    report=DEPLOY/'storage-setup-report.json'
    report.write_text(json.dumps(result,indent=2)+'\n')
    store=storage.provision(plan,max_total_mib=256)
    verified=store.verify()
    if set(command(DOCKER+['ps','-aq','--no-trunc']).split())!=original or command(DOCKER+['ps','-q']).strip():
        raise ValueError('Container inventory changed unexpectedly; preserve storage for review')
    result.update(status='prepared-not-service-tested',state=str(store.root/'state.json'),
        original_containers_preserved=True,running_containers=0,verified=verified)
    report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)
    print('PASS: four bounded persistent filesystems prepared; no containers started.')
    print('Keep these files/mounts for the next pilot stage. Report: '+str(report))


if __name__=='__main__':
    os.umask(0o077)
    try:main()
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr)
        print('Preserve partial state and share output; do not retry, reformat or delete blindly.',file=sys.stderr)
        raise SystemExit(1)
