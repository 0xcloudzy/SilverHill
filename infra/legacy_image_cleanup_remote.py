"""Exact backed-up previous-event image cleanup; never global prune or force."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import time

SESSION='legacy-20261110T143618Z-2f14698d'
ROOT=Path('/var/backups/silverhill')/SESSION
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']


def command(*args,check=True):
    return subprocess.run(DOCKER+list(args),capture_output=True,text=True,timeout=90,check=check)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def trusted(path):
    for item in (path,*path.parents):
        row=item.lstat()
        if stat.S_ISLNK(row.st_mode) or row.st_uid!=0 or row.st_mode&0o022:
            raise ValueError('Untrusted root backup/cleanup journal')


def summary(row):
    return dict(Id=row['Id'],tags=sorted(row.get('RepoTags') or []),digests=sorted(row.get('RepoDigests') or []))


def inspect_all():
    ids=sorted(set(command('image','ls','-aq','--no-trunc').stdout.split()))
    return {r['Id']:r for r in json.loads(command('image','inspect',*ids).stdout)} if ids else {}


def required_image_ids(images):
    seeds={identity for identity,row in images.items()
           if any(tag.startswith('silverhill-') and not tag.startswith('silverhill-legacy-backup:')
                  for tag in row.get('RepoTags') or [])}
    # Read only declarative SilverHill image/access manifests, not historical
    # whole-host Docker inventories that intentionally list previous-event IDs.
    for root in (Path('/home/hackon0013/silverhill'),Path('/opt/silverhill-pilots'),
                 Path('/opt/silverhill-events'),Path('/opt/silverhill'),Path('/etc/silverhill')):
        if not root.is_dir():
            continue
        for name in ('platform-lock.json','access-policy.json','manifest.json'):
            for path in root.rglob(name):
                if path.is_symlink() or not path.is_file() or path.stat().st_size>4*1024**2:
                    raise ValueError('Unreviewed SilverHill manifest path/size; preserve images')
                seeds.update(re.findall(r'sha256:[0-9a-f]{64}',path.read_text()))
    keep=image_keep_closure(images,seeds)
    if not keep:
        raise ValueError('No required SilverHill images found; preserve entire image inventory')
    return keep


def image_keep_closure(images,seeds):
    keep=set(seeds)&set(images)
    pending=list(keep)
    while pending:
        parent=images[pending.pop()].get('Parent')
        if parent in images and parent not in keep:
            keep.add(parent);pending.append(parent)
    return keep


def depth(images,identity):
    seen=set()
    while identity in images and images[identity].get('Parent'):
        if identity in seen:raise ValueError('Unexpected image parent cycle')
        seen.add(identity);identity=images[identity]['Parent']
    return len(seen)


def plan(state):
    if command('ps','-aq').stdout.strip():
        raise ValueError('A container exists; image cleanup waits for completed trial cleanup')
    images=inspect_all()
    silverhill_only=globals().get('SILVERHILL_ONLY',False)
    keep=required_image_ids(images) if silverhill_only else set()
    original={r['Id']:r for r in state['original_images']}
    snapshots={r['image'] for r in state['snapshots']}
    snapshot_tags={r['tag'] for r in state['snapshots']}
    targets=[];protected=[]
    for identity,row in sorted(images.items()):
        tags=set(row.get('RepoTags') or [])
        allowed=set(original.get(identity,{}).get('RepoTags') or [])|snapshot_tags
        eligible=identity in original or identity in snapshots
        if identity in snapshots and (row.get('Config',{}).get('Labels') or {}).get('silverhill.legacy-backup')!=SESSION:
            eligible=False
        if tags-allowed or any('silverhill' in tag.lower() and tag not in snapshot_tags for tag in tags):
            eligible=False
        if silverhill_only:
            eligible=identity not in keep
        if eligible:
            targets.append(dict(**summary(row),snapshot=identity in snapshots,depth=depth(images,identity)))
        else:
            protected.append(summary(row))
    return dict(session=SESSION,targets=targets,protected=protected,silverhill_only=silverhill_only,
                global_prune=False,force=False,filesystem_deletions=[],volumes_removed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('plan','apply'))
    parser.add_argument('--metadata-sha256',required=True)
    parser.add_argument('--plan-sha256')
    args=parser.parse_args()
    if os.geteuid()!=0 or socket.gethostname()!='hack0n2025-vm':
        raise ValueError('Wrong host or user')
    os.umask(0o077)
    trusted(ROOT/'state.json');trusted(ROOT/'container-cleanup.json')
    state=json.loads((ROOT/'state.json').read_text())
    if digest(state)!=args.metadata_sha256 or len(state['original_images'])!=20 or len(state['snapshots'])!=46:
        raise ValueError('Actual frozen off-host backup identity differs')
    old=json.loads((ROOT/'container-cleanup.json').read_text())
    if old.get('status')!='passed-exact-legacy-container-removal' or len(old.get('removed',[]))!=46:
        raise ValueError('Old container removal must be complete')
    selected=plan(state)
    signature=digest(selected)
    if args.action=='plan':
        print(json.dumps(dict(plan=selected,plan_sha256=signature)))
        return
    if args.plan_sha256!=signature:
        raise ValueError('Image inventory changed; nothing removed')
    path=ROOT/('silverhill-image-cleanup.json' if selected['silverhill_only'] else 'image-cleanup.json')
    record=dict(status='in-progress',started=time.time(),session=SESSION,
                metadata_sha256=digest(state),plan_sha256=signature,
                removed_refs=[],removed_image_ids=[],retained_dependency_images=[],
                protected_images=selected['protected'],filesystem_deletions=[],
                silverhill_resources_preserved=True,volumes_preserved=True)
    with path.open('x',encoding='utf-8') as output:
        json.dump(record,output)
    free_before=shutil.disk_usage('/var/lib/docker').free
    # Snapshots first; parent images last. Shared layers remain referenced by
    # protected images. Never use --force, --prune, or delete daemon directories.
    order=(lambda r:-r['depth']) if selected['silverhill_only'] else (lambda r:not r['snapshot'])
    for target in sorted(selected['targets'],key=order):
        current=inspect_all()
        if target['Id'] not in current:
            continue
        if summary(current[target['Id']])!={k:target[k] for k in ('Id','tags','digests')}:
            raise ValueError('Target tags/digests changed immediately before deletion')
        for ref in target['tags']:
            result=command('image','rm','--no-prune',ref,check=False)
            if result.returncode:
                record['retained_dependency_images'].append(dict(image=target['Id'],ref=ref,reason=result.stderr[-800:]))
            else:
                record['removed_refs'].append(dict(ref=ref,image=target['Id']))
            path.write_text(json.dumps(record),encoding='utf-8')
        if target['Id'] in inspect_all():
            result=command('image','rm','--no-prune',target['Id'],check=False)
            if result.returncode:
                record['retained_dependency_images'].append(dict(image=target['Id'],reason=result.stderr[-800:]))
    after=inspect_all()
    for row in selected['protected']:
        if row['Id'] not in after or summary(after[row['Id']])!=row:
            raise ValueError('A protected SilverHill/other image changed; inspect private journal')
    candidates={r['Id'] for r in selected['targets']}
    record.update(status='passed-exact-silverhill-image-retention' if selected['silverhill_only'] else 'passed-exact-backed-up-image-cleanup',completed=time.time(),
                  removed_image_ids=sorted(candidates-set(after)),
                  protected_images_verified=len(selected['protected']),
                  bytes_recovered=shutil.disk_usage('/var/lib/docker').free-free_before,
                  remaining_image_ids=sorted(after))
    path.write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps(record))


if __name__=='__main__':
    main()
