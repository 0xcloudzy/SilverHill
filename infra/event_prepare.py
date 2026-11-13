"""Offline event input builder. No Docker/cloud access, credentials or deployment.

Produces guarded team definitions and a frozen checker/schedule plan. Platform
deployment/lifecycle acceptance remains separate; this is never a runnable pilot.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import roster
import storage
import workspaces
from platform_images import load as load_lock
from rehearsal_prepare import read_inputs


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


def schedule(settings):
    expected={'host','start','end','tick_seconds','shutdown_grace_seconds','storage_budget_mib'}
    if not isinstance(settings,dict) or set(settings)!=expected:
        raise ValueError('Supply the explicit event settings fields')
    if not isinstance(settings['host'],str) or not re.fullmatch('[a-z][a-z0-9-]{0,20}',settings['host']):
        raise ValueError('Invalid host label')
    try:
        start,end=(datetime.fromisoformat(settings[k]) for k in ('start','end'))
    except (ValueError,TypeError):raise ValueError('Use ISO event times with explicit timezone offsets') from None
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError('Event times require timezone offsets')
    seconds=(end-start).total_seconds();tick=settings['tick_seconds']
    grace=settings['shutdown_grace_seconds'];budget=settings['storage_budget_mib']
    if seconds!=5*3600 or type(tick) is not int or not 30<=tick<=300 or seconds%tick:
        raise ValueError('This event requires five hours and complete 30..300 second rounds')
    if type(grace) is not int or not 300<=grace<=3600:
        raise ValueError('Use an explicit 300..3600 second shutdown grace')
    if type(budget) is not int or not 1<=budget<=160*1024:
        raise ValueError('Explicit storage budget must respect the existing 160 GiB ceiling')
    return dict(start_utc=start.astimezone(timezone.utc).isoformat(),end_utc=end.astimezone(timezone.utc).isoformat(),
                start_unix=start.timestamp(),end_unix=end.timestamp(),play_seconds=int(seconds),
                tick_seconds=tick,scoring_rounds=int(seconds)//tick,stop_deadline_unix=end.timestamp()+grace)


def prepare(roster_path,services_path,inputs_path,lock_path,workspace_image,settings_path,out,
            *,volume_namespace=None):
    out=Path(out);settings=read(settings_path);clock=schedule(settings)
    counts=roster.load(roster_path);specs=workspaces.service_specs(services_path);lock=load_lock(lock_path)
    if len(counts)>104:raise ValueError('This event candidate is capped at 104 declared teams')
    if not isinstance(workspace_image,str) or not workspaces.IMAGE.fullmatch(workspace_image):
        raise ValueError('Pin the native workspace image by config ID')
    contents=read_inputs(Path(inputs_path),specs)
    # Fixed small journaled filesystems, chosen from executed source/data measurements.
    # Old frozen stores remain readable; fresh event inputs use this explicit profile.
    source_mib, data_mib, inodes = 2, 4, 1024
    required=len(counts)*len(specs)*(source_mib+data_mib)
    if required>settings['storage_budget_mib']:
        raise ValueError('Declared team source/data allocation exceeds the explicit budget')
    if out.exists() or out.is_symlink():raise ValueError('Preserve existing output; use a fresh private directory')
    workspaces.prepare(roster_path,services_path,out,settings['host'],1,len(counts),lock,workspace_image,
                       volume_namespace=volume_namespace)
    policy=read(out/'access-policy.json')
    # Explicit participant routes are needed by the guard's submission/scoreboard
    # allowlist. Checkers live on the game bridge and need no external-source entry.
    policy['participant_endpoints']={
        'submission':{'address':'10.78.0.10','port':6666},
        'scoreboard':{'address':'10.78.0.20','port':8080}}
    save(out/'access-policy.json',policy)
    disks=storage.make_plan(policy,settings['host'],source_mib=source_mib,data_mib=data_mib,
                            inodes=inodes,filesystem_profile=2)
    save(out/'storage-plan.json',disks)
    if storage.total_mib(disks)!=required:raise ValueError('Generated disk allocation differs from budget calculation')
    hashes={};checkers=[]
    for index,spec in enumerate(specs):
        slug=spec['slug'];files,checker=contents[slug]
        for rel,raw in {**{'release/'+n:b for n,b in files.items()},'checker/checker.py':checker}.items():
            target=out/'challenges'/slug/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw);target.chmod(0o755 if rel=='checker/checker.py' else 0o644)
            hashes[target.relative_to(out).as_posix()]=hashlib.sha256(raw).hexdigest()
        checkers.append(dict(service=slug,script=f'challenges/{slug}/checker/checker.py',
                             address_pattern=f'10.78.%d.{index+2}',port=spec['port'],teams=list(counts)))
    # Absolute expiry: reconnect/restart cannot grant another five-hour session.
    shells=read(out/'workspace-compose.yaml')
    for shell in shells['services'].values():
        shell['command']=['python','-I','-B','-c',
            'import time,sys;r='+repr(clock['stop_deadline_unix'])+'-time.time();'
            'sys.exit(64) if r<=0 else time.sleep(r)']
    save(out/'workspace-compose.yaml',shells)
    result=dict(status='prepared-event-inputs-not-deployed',deployment_enabled=False,
        architecture=lock['architecture'],team_count=len(counts),declared_devices=sum(counts.values()),
        services=[s['slug'] for s in specs],application_containers=len(counts)*len(specs),
        workspace_containers=len(counts),storage_allocation_mib=required,
        storage_budget_mib=settings['storage_budget_mib'],storage_profile={'source_mib':source_mib,'data_mib':data_mib,'inodes':inodes,'schema_version':2,'block_bytes':1024,'journal_mib':1},schedule=clock,checker_plan=checkers,
        input_sha256=hashes,credentials_generated=False,
        pending=['actual roster/device and final challenge confirmation','host identity, budget and final hardware acceptance',
                 'event platform/database/SSH/VPN lifecycle integration and persistent-state recovery',
                 'scoring rules confirmation and participant solve/submission/leaderboard/patch',
                 'full-roster load/soak and restore acceptance'])
    save(out/'event-plan.json',result);save(out/'event-settings.json',settings)
    save(out/'roster.json',read(roster_path));save(out/'service-specs.json',read(services_path))
    (out/'READ_FIRST.md').write_text('# Private event inputs - not deployed\n\n'
        'Do not run compose up or install generated units from this candidate.\n'
        'No public listener, team access, credentials, Docker or cloud actions were enabled.\n'
        'The platform/lifecycle integration and live acceptance gates remain open.\n'
        'Keep checker/author inputs private. Source/data disks are bounded and external;\n'
        'they must never be implicitly created, reformatted or cleared on restart.\n',encoding='utf-8')
    save(out/'event-lock.json',{p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted(out.rglob('*')) if p.is_file()})
    return result


def verify(out):
    out=Path(out);lock=read(out/'event-lock.json')
    files={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file() and p!=out/'event-lock.json'}
    if not isinstance(lock,dict) or set(lock)!=files:raise ValueError('Event bundle missing/unlisted files')
    for rel,digest in lock.items():
        p=out/rel
        if not rel or Path(rel).is_absolute() or '..' in Path(rel).parts or p.is_symlink() \
                or any(x.is_symlink() for x in p.parents) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('Event bundle checksum/path differs')
    if any(p.is_symlink() for p in out.rglob('*')):raise ValueError('Linked bundle path refused')
    return read(out/'event-plan.json')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--roster',type=Path,required=True);p.add_argument('--services',type=Path,required=True)
    p.add_argument('--inputs',type=Path,required=True);p.add_argument('--platform-lock',type=Path,required=True)
    p.add_argument('--workspace-image',required=True);p.add_argument('--settings',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--volume-namespace',help='Explicit fresh team-volume namespace; existing stores are unchanged')
    a=p.parse_args()
    print(json.dumps(prepare(a.roster,a.services,a.inputs,a.platform_lock,a.workspace_image,a.settings,a.out,
                             volume_namespace=a.volume_namespace),indent=2))
