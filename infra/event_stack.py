"""Build the private event platform candidate offline; never deploy or enable access."""
import argparse
import base64
import copy
import hashlib
import json
import re
import secrets
import shlex
import shutil
from pathlib import Path

import event_prepare as event
import generate
import participant_theme

INITIALIZE='''import json
from pathlib import Path
from datetime import datetime
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from ctf_gameserver.web.registration.models import Team
from ctf_gameserver.web.scoring.models import CheckerTask,GameControl,Service
plan=json.loads(Path('/demo/event-plan.json').read_text())
with transaction.atomic():
 c=GameControl.get_instance()
 if c.current_tick!=-1 or CheckerTask.objects.exists() or Team.objects.exists() or Service.objects.exists():
  raise SystemExit('Existing game state: initialization refused; preserve database')
 c.competition_name='SilverHill';c.registration_open=False;c.services_public=timezone.now()
 c.start=datetime.fromisoformat(plan['schedule']['start_utc']);c.end=datetime.fromisoformat(plan['schedule']['end_utc'])
 c.tick_duration=plan['schedule']['tick_seconds'];c.flag_prefix='SILVER_';c.save()
 for slug in plan['services']:Service.objects.create(slug=slug,name=slug,margin=10)
 for number in range(1,plan['team_count']+1):
  u=get_user_model().objects.create(username='Team%03d'%number);u.set_unusable_password();u.save()
  Team.objects.create(user=u,net_number=number,informal_email='team%d@example.invalid'%number,country='IN')
print('Fresh event database initialized; fixed schedule applied.')
'''


def build(inputs,out,*,database_mib=8192,static_mib=256):
    inputs,out=Path(inputs),Path(out);plan=event.verify(inputs)
    if out.exists() or out.is_symlink() or not re.fullmatch('silverhill-event-[a-z0-9-]{1,40}',out.name):
        raise ValueError('Use a fresh silverhill-event-<label> directory')
    if type(database_mib) is not int or not 512<=database_mib<=16384 \
            or type(static_mib) is not int or not 64<=static_mib<=1024:
        raise ValueError('Use an explicit 512..16384 MiB database and 64..1024 MiB static budget')
    lock=event.read(inputs/'platform-lock.json');apps=event.read(inputs/'compose.yaml')
    shells=event.read(inputs/'workspace-compose.yaml');policy=event.read(inputs/'access-policy.json')
    if plan['deployment_enabled'] is not False or policy['participant_access_enabled'] is not False:
        raise ValueError('Only disabled, reviewed event inputs may be assembled')
    cfg=generate.compose(plan['team_count'],out.name,19091,lock)
    services=cfg['services'];base=services.pop('checker');services.pop('proxy')
    for name in list(services):
        if re.fullmatch('team[0-9]+',name):services.pop(name)
    cfg['networks']={n:{'external':True,'name':out.name+'_'+n} for n in ('backend','game')}
    # Preserve the one policy-assigned guarded game network across all components.
    cfg['networks']['game']['name']=policy['network']
    cfg['volumes']={name:{'external':True,'name':out.name+'-'+name} for name in ('pgdata','staticfiles')}
    for spec in services.values():spec.update(restart='no',cpus=1)
    services['db']['mem_limit']='1g';services['web']['command'][services['web']['command'].index('--workers=2')]='--workers=1'
    services['db']['environment']['PGDATA']='/var/lib/postgresql/data/pgdata'
    words=services['submission']['command'];words[words.index('--teamregex')+1]=r'^10\.78\.('+ '|'.join(map(str,range(1,plan['team_count']+1)))+r')\.254$'
    for index,row in enumerate(plan['checker_plan']):
        slug=row['service'];checker=copy.deepcopy(base)
        command=['ctf-checkermaster','--service',slug,'--checkerscript',f'/demo/challenges/{slug}/checker.py',
                 '--ippattern',row['address_pattern'],'--checkercount','1','--interval','3','--sudouser','nobody',
                 '--metrics-listen','0.0.0.0:9100']
        checker.update(restart='no',mem_limit='512m',cpus=1,pids_limit=128,
            networks={'backend':{},'game':{'ipv4_address':f'10.78.0.{30+index}'}},
            command=['sh','-ec','cp /demo/checker.sudoers /etc/sudoers.d/silverhill; chmod 0440 /etc/sudoers.d/silverhill; '
                     'visudo -cf /etc/sudoers >/dev/null; exec '+shlex.join(command)])
        services['checker-'+slug]=checker
    for part in (apps,shells):
        if set(services)&set(part['services']):raise ValueError('Conflicting event service identity')
        services.update(part['services']);cfg['volumes'].update(part['volumes'])
    # Docker's first-mount image population may chown a bounded filesystem root.
    # Platform contents are initialized explicitly; never populate them implicitly.
    for spec in services.values():
        for index,mount in enumerate(spec.get('volumes',[])):
            if isinstance(mount,str) and mount.split(':',1)[0] in ('pgdata','staticfiles'):
                parts=mount.split(':')
                spec['volumes'][index]={'type':'volume','source':parts[0],'target':parts[1],
                    'read_only':len(parts)==3 and parts[2]=='ro','volume':{'nocopy':True}}
    if any(s.get('ports') or s.get('restart')!='no' or s.get('pull_policy')!='never' for s in services.values()):
        raise ValueError('Published port, automatic restart or unpinned pull refused')
    # Candidate-only storage contract: host lifecycle must enforce these bounds.
    storage={'status':'requires-native-provisioning-and-verification','volumes':[
        {'name':out.name+'-pgdata','role':'scoring-database','limit_mib':database_mib,'persistent':True},
        {'name':out.name+'-staticfiles','role':'collected-static','limit_mib':static_mib,'persistent':True}],
        'quota_basis':'provisional; measure final-roster growth, not a capacity result',
        'stop_must_delete_volumes':False}
    out.mkdir(parents=True,mode=0o700);shutil.copytree(inputs,out/'inputs')
    config=out/'config';shutil.copytree(Path(__file__).parent/'templates',config,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    cfg=participant_theme.apply(cfg,config)
    event.save(config/'event-plan.json',plan)
    (config/'initialize.py').write_text(INITIALIZE,encoding='utf-8')
    for slug in plan['services']:
        shutil.copytree(inputs/'challenges'/slug/'release',config/'challenges'/slug/'release')
        target=config/'challenges'/slug/'checker.py';shutil.copyfile(inputs/'challenges'/slug/'checker/checker.py',target);target.chmod(0o755)
    for path in config.rglob('*'):
        path.chmod(0o755 if path.is_dir() or path.name=='checker.py' else 0o644)
    config.chmod(0o755)
    values={'POSTGRES_PASSWORD':secrets.token_urlsafe(32),'DJANGO_SECRET_KEY':secrets.token_urlsafe(48),
            'FAUST_FLAG_SECRET':base64.b64encode(secrets.token_bytes(32)).decode()}
    (out/'.env').write_text(''.join(k+'='+v+'\n' for k,v in values.items()),encoding='utf-8');(out/'.env').chmod(0o600)
    event.save(out/'compose.yaml',cfg);event.save(out/'platform-storage.json',storage)
    event.save(out/'platform-lock.json',lock)
    result={'status':'prepared-event-platform-not-deployed','deployment_enabled':False,'team_count':plan['team_count'],
        'services':plan['services'],'platform_persistent_volumes':2,'public_ports':False,
        'platform_storage_mib':database_mib+static_mib,
        'pending':['bounded platform volume provisioning and guard-first native lifecycle',
                   'event stop timer and persistent-state recovery acceptance','actual roster/rules/host confirmation',
                   'participant patch/game/interface and full-fleet load acceptance']}
    event.save(out/'platform-plan.json',result)
    for name in ('event_runtime.py','event_install.py','platform_storage.py','storage.py','platform_images.py','team_access.py',
                 'workspace_shell.py','network_guard.py'):
        shutil.copyfile(Path(__file__).parent/name,out/name)
    (out/'READ_FIRST.md').write_text('# Private event platform candidate\n\nDo not deploy this directory directly.\n'
        'No host operations were performed. Team access remains disabled; networks and bounded\n'
        'persistent volumes must be explicitly verified by the native lifecycle adapter.\n'
        'No down --volumes or destructive cleanup is an event stop operation. Initialization\n'
        'is explicit and refuses existing game state. Reuse the original .env on restart/restore;\n'
        'regenerating it changes passwords and flag secrets. Native stop timer remains pending.\n',encoding='utf-8')
    event.save(out/'bundle-lock.json',{p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                                       for p in sorted(out.rglob('*')) if p.is_file()})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--database-mib',type=int,default=8192,help='Candidate disk budget, pending native workload validation')
    p.add_argument('--static-mib',type=int,default=256)
    a=p.parse_args();print(json.dumps(build(a.inputs,a.out,database_mib=a.database_mib,static_mib=a.static_mib),indent=2))
