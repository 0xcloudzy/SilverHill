#!/usr/bin/python3 -I
"""Start/stop only common shells after bounded storage and scoped sockets are ready."""
import argparse
import importlib.util
import json
import os
import platform
import re
import stat
import subprocess
import sys
from pathlib import Path


def load_sibling(name, trusted=None):
    helper=Path(__file__).resolve().with_name(name+'.py')
    if trusted: trusted(helper)
    spec=importlib.util.spec_from_file_location('silverhill_shell_boot_'+name,helper)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def validate_project(policy, compose, shell):
    assignments=policy.get('workspaces',{})
    if not assignments: raise ValueError('No common workspace assignments')
    image=next(iter(assignments.values()))['image']
    expected_policy,expected=shell.prepare(policy,image)
    if assignments!=expected_policy['workspaces']: raise ValueError('Changed workspace image/team/control mapping')
    name=compose.get('name','')
    if not re.fullmatch(r'silverhill-shells-[a-z][a-z0-9-]{0,20}',name):
        raise ValueError('Invalid common-shell project identity')
    expected['name']=name
    if compose!=expected: raise ValueError('Workspace Compose differs from the bounded source-only plan')


def operate(action, project, broker, shell):
    broker.trusted(project,directory=True)
    for name in ('access-policy.json','workspace-compose.yaml'):
        broker.trusted(project/name)
    policy=json.loads((project/'access-policy.json').read_text())
    compose=json.loads((project/'workspace-compose.yaml').read_text())
    validate_project(policy,compose,shell)
    if policy.get('storage_required') is not True: raise ValueError('Bounded storage is required')
    current={}
    for team in policy['workspaces']:
        item=shell.selection(policy,team)
        found=subprocess.run(broker.DOCKER+['inspect',item['container']],check=False,capture_output=True,text=True,timeout=10)
        if found.returncode:
            subprocess.run(broker.DOCKER+['info','--format','{{.ServerVersion}}'],check=True,capture_output=True,timeout=10)
            continue
        info=json.loads(found.stdout)[0]; shell.validate(info,policy,team); current[team]=info
    if action=='stop':
        running=[row['Id'] for row in current.values() if row['State']['Running']]
        if running: subprocess.run(broker.DOCKER+['stop','--timeout','5',*running],check=True,timeout=45)
        return {'status':'stopped','workspaces':len(running),'application_services_changed':False}
    shell.verify_runtime(broker)
    pins=load_sibling('platform_images',broker.trusted)
    if pins.architecture(platform.machine())!=policy['architecture']: raise ValueError('Native workspace platform differs')
    volumes={volume for team in policy['workspaces'] for volume in shell.mounts(policy,team).values()}
    broker.load_storage(Path(policy['storage_state'])).verify(volumes)
    for team in policy['workspaces']:
        shell.verify_socket(policy,team,broker.trusted)
        identity=policy['workspaces'][team]['image']
        info=json.loads(subprocess.check_output(broker.DOCKER+['image','inspect',identity],timeout=10))[0]
        if info.get('Id')!=identity or info.get('Os')!='linux' or info.get('Architecture')!=policy['architecture'] \
                or info['Config'].get('User')!='1000:1000' or info['Config'].get('Volumes'):
            raise ValueError('Workspace image platform/user/volumes differs')
    subprocess.run(broker.DOCKER+['compose','-f',str(project/'workspace-compose.yaml'),
                   'up','-d','--wait','--wait-timeout','30'],check=True,timeout=60)
    for team in policy['workspaces']:
        info=json.loads(subprocess.check_output(broker.DOCKER+['inspect',shell.selection(policy,team)['container']],timeout=10))[0]
        shell.validate(info,policy,team)
        if info['State']['Running'] is not True: raise ValueError('Common workspace did not start')
    return {'status':'started','workspaces':len(policy['workspaces']),'application_services_changed':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('start','stop')); parser.add_argument('--project',type=Path,required=True)
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0: raise ValueError('Reviewed Linux root session required')
    # Reuse the broker's root-owned code-path checks before loading project helpers.
    for path in (Path(__file__).resolve(),*Path(__file__).resolve().parents):
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022: raise ValueError('Untrusted shell startup code')
    broker=load_sibling('team_access'); shell=load_sibling('workspace_shell',broker.trusted)
    lockdir=Path('/run/silverhill-access'); lockdir.mkdir(mode=0o700,exist_ok=True); broker.trusted(lockdir,directory=True)
    import fcntl
    fd=os.open(lockdir/'operations.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(operate(args.action,args.project,broker,shell)))


if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as error:
        raise SystemExit('Common-shell startup refused: '+str(error))
