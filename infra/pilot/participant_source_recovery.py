"""Explicit backup/restore of this pilot's two known source edits, never app data."""
import base64
import hashlib
import json
import os
import re

FAILED_DRIVER_SHA='7982181e492c6216a9be78dbb27b50790ed5d5c5272b102ec2b0682a18a27c53'
PREFIX='''import base64,hashlib,json,os,stat,sys
from pathlib import Path
assert os.getuid()==1000
starter=Path('/workspace/server.py').read_bytes()
assert hashlib.sha256(starter).hexdigest()==sys.argv[1]
target=Path('/target/server.py')
assert set(p.name for p in target.parent.iterdir()) <= {'lost+found','server.py'}
info=target.lstat()
assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==1000
with target.open('rb') as source:current=source.read(131073)
assert len(current)<=131072
'''
INSPECT=PREFIX+"print(json.dumps({'starter':base64.b64encode(starter).decode(),'current':base64.b64encode(current).decode()}))\n"


def digest(raw):return hashlib.sha256(raw).hexdigest()


def restore_program(before_sha):
    if not re.fullmatch('[0-9a-f]{64}',before_sha):raise ValueError('Invalid approved source digest')
    return PREFIX+"assert hashlib.sha256(current).hexdigest()=="+repr(before_sha)+'''
temporary=target.with_name('.silverhill-known-source-restore')
fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
with os.fdopen(fd,'wb') as out:
 out.write(starter);out.flush();os.fsync(out.fileno())
os.replace(temporary,target)
print('known-source-restored')
'''


def approved_before(team,starter,patched):
    if team==1:return starter+b'\n# combined participant edit\n'
    if team==2:return patched
    raise ValueError('Unassigned recovery team')


def validate_prior(prior,trusted):
    trusted(prior)
    for name in ('state.json','worker-report.json','cleanup-report.json','bundle/native_participant_stack.py','bundle/challenge/patched_server.py'):
        trusted(prior/name)
    if digest((prior/'bundle/native_participant_stack.py').read_bytes())!=FAILED_DRIVER_SHA:
        raise ValueError('Recovery is only for the frozen failed revision5 driver')
    state=json.loads((prior/'state.json').read_text())
    token=prior.name.removeprefix('participant-')
    if not re.fullmatch('[0-9a-f]{12}',token) or state['token']!=token \
            or state['project']!='silverhill-rehearsal-native-'+token:raise ValueError('Prior run identity differs')
    failed=json.loads((prior/'worker-report.json').read_text());clean=json.loads((prior/'cleanup-report.json').read_text())
    if failed['status']!='failed' or failed.get('submission_code')!='OK' or len(failed.get('checks',[]))!=4 \
            or not any('Network guard hook priority changed or is incomplete' in v for v in failed.get('failures',[])):
        raise ValueError('Prior result is not the known failed patch/restart phase')
    if clean.get('cleanup_errors') or not all(clean.get(k) is True for k in
            ('original_inventory_preserved','original_images_preserved','zero_running_containers',
             'original_network_state_restored','temporary_access_removed')):
        raise ValueError('Prior cleanup is not accepted; preserve source')


def recover(access,parts,stage,prior,report,trusted,save):
    validate_prior(prior,trusted)
    patched=(stage/'bundle/challenge/patched_server.py').read_bytes()
    if patched!=(prior/'bundle/challenge/patched_server.py').read_bytes():
        raise ValueError('Known patch input differs from failed run')
    before_program=access.fixture.SEED
    try:
        for team in (1,2):
            parts['store'].verify();parts['store'].no_containers()
            access.fixture.SEED=INSPECT
            observed=json.loads(access.one_shot(access.create('seed',team),binary=True));save(stage,access)
            starter=base64.b64decode(observed['starter'],validate=True);current=base64.b64decode(observed['current'],validate=True)
            if digest(starter)!=parts['base'].SOURCE_HASH:raise ValueError('Frozen starter differs')
            allowed=approved_before(team,starter,patched)
            if current not in (starter,allowed):raise ValueError('Unknown source edit; preserve without resetting')
            backup=access.work/f'prior-team{team}-source.py'
            with backup.open('xb') as out:
                backup.chmod(0o600);out.write(current);out.flush();os.fsync(out.fileno())
            record=dict(team=team,before_sha256=digest(current),starter_sha256=digest(starter),
                        backup=str(backup),prior_run=prior.name,restored=False)
            report.setdefault('source_recovery',[]).append(record)
            # Persist the backup reference before the only modifying helper runs.
            parts['write_report'](stage/'worker-report.json',report)
            if current!=starter:
                access.fixture.SEED=restore_program(digest(current))
                result=access.one_shot(access.create('seed',team));save(stage,access)
                if result.strip()!='known-source-restored':raise ValueError('Source restore did not confirm completion')
                record['restored']=True
            parts['write_report'](stage/'worker-report.json',report)
    finally:access.fixture.SEED=before_program
