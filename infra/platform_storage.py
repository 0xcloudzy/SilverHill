"""Bounded persistent platform volumes; distinct namespace from team storage.

Provision is an explicit Linux/root action, never an automatic start fallback.
Images/state remain on errors; there is no delete or reformat-on-retry action.
"""
import json
import os
import re
import shutil
import sys
import uuid
from pathlib import Path
import storage

BASE=Path('/var/lib/silverhill-event-platform')


def plan(project,contract):
    if not isinstance(project,str) or not re.fullmatch('silverhill-event-[a-z0-9-]{1,40}',project):
        raise ValueError('Invalid event platform project')
    rows=contract.get('volumes')
    expected={project+'-pgdata':'scoring-database',project+'-staticfiles':'collected-static'}
    if not isinstance(rows,list) or len(rows)!=2 or contract.get('stop_must_delete_volumes') is not False:
        raise ValueError('Require exactly two retained platform volumes')
    volumes=[]
    for row in rows:
        if set(row)!={'name','role','limit_mib','persistent'} or row['name'] not in expected \
                or expected.pop(row['name'])!=row['role'] or row['persistent'] is not True \
                or type(row['limit_mib']) is not int or not 64<=row['limit_mib']<=16384:
            raise ValueError('Unexpected platform volume identity/limit')
        # The pinned FAUST image contains 5738 static files before Django's own
        # assets. The old 4096-inode filesystem filled despite free data blocks.
        volumes.append({'name':row['name'],'size_mib':row['limit_mib'],'inodes':65536 if row['role']=='scoring-database' else 8192})
    return {'schema_version':2,'project':project,'root':(BASE/project).as_posix(),'volumes':sorted(volumes,key=lambda r:r['name'])}


class Store(storage.Store):
    def __init__(self,state):
        if set(state)!={'plan','id','phase','uuids'}:raise ValueError('Unexpected platform state fields')
        selected=state['plan'];project=selected['project']
        contract={'stop_must_delete_volumes':False,'volumes':[dict(name=r['name'],
            role='scoring-database' if r['name'].endswith('-pgdata') else 'collected-static',
            limit_mib=r['size_mib'],persistent=True) for r in selected['volumes']]}
        expected=plan(project,contract)
        # Historical stores remain readable with their exact old limits. They
        # are never upgraded, reformatted, or mistaken for a new-profile store.
        if selected.get('schema_version')==1:
            expected['schema_version']=1
            for row in expected['volumes']:
                if row['name'].endswith('-staticfiles'):row['inodes']=4096
        if selected!=expected:raise ValueError('Platform storage plan changed')
        if str(uuid.UUID(state['id']))!=state['id'] or state['phase'] not in ('preparing','ready'):
            raise ValueError('Invalid platform storage identity')
        names={r['name'] for r in selected['volumes']}
        if not isinstance(state['uuids'],dict) or set(state['uuids'])-names \
                or (state['phase']=='ready' and set(state['uuids'])!=names):raise ValueError('Invalid filesystem identity set')
        for value in state['uuids'].values():
            if str(uuid.UUID(value))!=value:raise ValueError('Invalid filesystem UUID')
        self.plan=selected;self.root=Path(selected['root']);self.state=state


def provision(selected,max_total_mib):
    candidate=Store(dict(plan=selected,id=str(uuid.uuid4()),phase='preparing',uuids={}))
    required=sum(r['size_mib'] for r in candidate.plan['volumes'])
    if type(max_total_mib) is not int or not required<=max_total_mib<=32768:
        raise ValueError('Explicit platform allocation budget exceeded')
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Provision only on reviewed Linux/root host')
    for name in ('mkfs.ext4','mount','findmnt','losetup','blkid','docker'):
        if not shutil.which(name):raise ValueError('Required installed storage tool missing')
    storage.trusted(BASE.parent,directory=True)
    if candidate.root.exists() or candidate.root.is_symlink():raise ValueError('Existing platform storage: preserve and inspect')
    usage=shutil.disk_usage(BASE.parent)
    if usage.free-required*storage.MIB<max(2048*storage.MIB,usage.total//10):
        raise ValueError('Insufficient disk capacity after platform allocation and reserve')
    for row in selected['volumes']:
        found=storage.command(storage.DOCKER+['volume','inspect',row['name']],check=False)
        if found.returncode==0:raise ValueError('Existing platform volume refused')
        storage.command(storage.DOCKER+['info','--format','{{.ServerVersion}}'])
    if not BASE.exists():BASE.mkdir(mode=0o700)
    storage.trusted(BASE,directory=True);candidate.root.mkdir(mode=0o700)
    for name in ('images','mounts'):(candidate.root/name).mkdir(mode=0o700)
    candidate.save()
    for row in selected['volumes']:
        image,folder=candidate.paths(row)
        fd=os.open(image,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:os.posix_fallocate(fd,0,row['size_mib']*storage.MIB);os.fsync(fd)
        finally:os.close(fd)
        storage.command(['/usr/sbin/mkfs.ext4','-q','-F','-b','4096','-m','0','-N',str(row['inodes']),
            '-E','nodiscard,lazy_itable_init=0,lazy_journal_init=0',image],timeout=90)
        candidate.state['uuids'][row['name']]=storage.image_info(image,row);candidate.save()
        folder.mkdir(mode=0o000)
        storage.command(['/usr/bin/mount','-t','ext4','-o','loop,nodev,nosuid',image,folder])
        os.chown(folder,1000,1000);folder.chmod(0o755)
        storage.check_mount(row,folder,image,candidate.state['uuids'][row['name']])
        storage.command(storage.DOCKER+['volume','create','--driver','local','--label','silverhill.storage='+candidate.state['id'],
            '--opt','type=none','--opt','device='+str(folder),'--opt','o=bind',row['name']])
        candidate.volume(row)
    candidate.state['phase']='ready';candidate.save();candidate.verify()
    return candidate
