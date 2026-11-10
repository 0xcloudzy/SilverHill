"""Build a fresh, themed, multi-service rehearsal from a frozen review bundle.

Offline only. Native execution is a separate explicit operator action.
"""
import argparse
import copy
import hashlib
import json
import re
import shlex
import shutil
from pathlib import Path

import generate
import network_guard
import participant_gateway
import platform_images
import storage
import workspace_shell

CORE = ('team_access.py', 'ssh_gate.py', 'transfer_gate.py', 'team_transfer.py',
        'storage.py', 'startup.py', 'network_guard.py', 'platform_images.py',
        'workspace_shell.py', 'workspace_control.py', 'workspace_runtime.py',
        'reset_source.py', 'participant_gateway.py', 'access_relay.py', 'rehearsal_host.py')
LABEL = 'silverhill.multi-rehearsal'
RAM_VOLUMES = {'pgdata': 512, 'staticfiles': 128}

INITIALIZE = '''import json
from pathlib import Path
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from ctf_gameserver.web.registration.models import Team
from ctf_gameserver.web.scoring.models import CheckerTask, GameControl, Service
plan=json.loads(Path('/demo/rehearsal.json').read_text())
with transaction.atomic():
 c=GameControl.get_instance()
 if c.current_tick != -1 or CheckerTask.objects.exists() or Service.objects.exists() or Team.objects.exists():
  raise SystemExit('Refusing to reuse an initialized game database')
 c.competition_name='SilverHill rehearsal';c.registration_open=False
 c.services_public=timezone.now();c.tick_duration=plan['timing']['tick_seconds'];c.flag_prefix='SILVER_';c.save()
 for slug in plan['services']:Service.objects.create(slug=slug,name=slug,margin=10)
 for number in plan['teams']:
  u=get_user_model().objects.create(username='Rehearsal%03d'%number)
  u.set_unusable_password();u.save()
  Team.objects.create(user=u,net_number=number,informal_email='team%d@example.invalid'%number,country='IN')
print('Fresh teams and all declared services initialized; game clock remains stopped.')
'''

DEADLINE = '''import os,signal,subprocess,sys,time
remaining=float(os.environ['SILVERHILL_EXPIRES_UNIX'])-time.time()
if not 0<remaining<=8400:raise SystemExit('Missing, expired or excessive absolute deadline')
p=subprocess.Popen(sys.argv[1:],start_new_session=True)
try:raise SystemExit(p.wait(timeout=remaining))
except subprocess.TimeoutExpired:
 os.killpg(p.pid,signal.SIGTERM)
 try:p.wait(timeout=5)
 except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
 raise SystemExit('Rehearsal component absolute deadline expired')
'''


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def verify_inputs(review):
    """Check frozen source/checker bytes before writing any output."""
    review = Path(review)
    if review.is_symlink():
        raise ValueError('Linked review directory refused')
    plan, policy = read(review/'rehearsal-plan.json'), read(review/'access-policy.json')
    if plan['status'] != 'prepared-not-deployed' or plan['native_launch_approved'] is not False \
            or len(plan['teams']) != 2 or plan['teams'][0] < 3 or plan['teams'][1] != plan['teams'][0]+1 \
            or not 2 <= len(plan['services']) <= 6 or set(policy['teams']) != set(map(str, plan['teams'])):
        raise ValueError('Expected a fresh two-team multi-service review')
    for name, expected in plan['input_sha256'].items():
        if not re.fullmatch(r'challenges/[a-z][a-z0-9-]{0,29}/(?:release/.+|checker/checker.py)', name):
            raise ValueError('Unexpected review content path')
        path = review/name
        if '..' in Path(name).parts or any(p.is_symlink() for p in (path, *path.parents)) \
                or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Frozen challenge input changed: '+name)
    for team in policy['teams'].values():
        if set(team) != set(plan['services']):
            raise ValueError('Team service mapping differs')
    # Bound all clocks to complete ticks; importing the plan cannot extend them.
    from rehearsal_prepare import timing
    t = plan['timing']
    if t != timing(**{k: t[k] for k in ('play_seconds','setup_seconds','cleanup_seconds','tick_seconds')}):
        raise ValueError('Timing contract differs')
    return plan, policy


def prepare(review, out, reuse_from=None, data_mib=128):
    review, out = Path(review), Path(out)
    plan, policy = verify_inputs(review)
    lock = platform_images.load(review/'platform-lock.json')
    if out.exists() or out.is_symlink() or not re.fullmatch(r'silverhill-rehearsal-multi-[0-9a-f]{12}',out.name):
        raise ValueError('Use a fresh silverhill-rehearsal-multi-<12 hex> directory')
    token = out.name.rsplit('-',1)[1]
    policy = copy.deepcopy(policy)
    policy.update(network=out.name+'_game', network_state='/opt/silverhill/network-state.json',
        participant_endpoints={'submission': {'address':'10.78.0.10','port':6666},
                               'scoreboard': {'address':'10.78.0.20','port':8080}})
    if any(row['game_address'] != f'10.78.{team}.{i+2}'
           for team, rows in policy['teams'].items() for i,row in enumerate(rows.values())):
        raise ValueError('Review addresses do not match team/service order')
    host = 'multi-'+token
    disk_plan = storage.make_plan(policy, host, data_mib=data_mib)
    reuse = None
    if reuse_from is not None:
        # Existing volume names alone never authorize reuse of previous disks.
        import native_multi_service
        prior = Path(reuse_from)
        old = native_multi_service.verify_bundle(prior)
        retained = read(prior/'storage-plan.json')
        if not re.fullmatch(r'silverhill-rehearsal-multi-[0-9a-f]{12}',prior.name) or prior.name==out.name \
                or old['teams']!=plan['teams'] or old['services']!=plan['services'] \
                or old['input_sha256']!=plan['input_sha256'] \
                or read(prior/'platform-lock.json')!=lock \
                or retained!=storage.make_plan(policy,'multi-'+prior.name.rsplit('-',1)[1],data_mib=data_mib):
            raise ValueError('Retained rehearsal identity, sources, images or disk mapping differ')
        disk_plan=retained
        reuse=dict(previous_project=prior.name,bundle_lock_sha256=hashlib.sha256((prior/'bundle-lock.json').read_bytes()).hexdigest(),
                   storage_plan_sha256=hashlib.sha256((prior/'storage-plan.json').read_bytes()).hexdigest())
    policy['storage_state'] = disk_plan['root']+'/state.json'
    policy, shells = workspace_shell.prepare(policy, next(iter(read(review/'workspace-compose.yaml')['services'].values()))['image'])
    applications=read(review/'compose.yaml')
    applications['networks']={'game':{'external':True,'name':policy['network']}}
    import startup
    import team_access
    startup.validate_project(policy,applications,disk_plan,storage,team_access)
    for name,spec in applications['services'].items():
        if spec['command']!=['python','-I','-B','/workspace/server.py'] \
                or not re.fullmatch(r'[1-9][0-9]{1,3}m',spec['mem_limit']) or not 32<=int(spec['mem_limit'][:-1])<=1024 \
                or not .05<=spec['cpus']<=2 or spec['pids_limit']!=64:
            raise ValueError('This native smoke runner requires the reviewed bounded Python/HTTP service contract')
    if any(f'challenges/{slug}/release/server.py' not in plan['input_sha256'] for slug in plan['services']):
        raise ValueError('This smoke profile requires a frozen server.py for every service')
    # Fresh output: no existing native/laptop package is modified.
    generate.generate(out, max(plan['teams']), platform_lock=lock, participant_theme=True)
    config = read(out/'compose.yaml'); services = config['services']
    services.pop('proxy'); services.pop('checker')
    for role in list(services):
        if re.fullmatch(r'team\d+',role): services.pop(role)
    config['networks'] = {role: {'external':True,'name':out.name+'_'+role} for role in ('backend','game')}
    for spec in services.values():
        spec['restart']='no'
        spec['cpus']=.5
        spec['mem_limit']='256m'
        spec['pids_limit']=128
    services['db'].update(mem_limit='512m',pids_limit=128)
    services['web']['command'][services['web']['command'].index('--workers=2')]='--workers=1'
    services['participant-web'].update(mem_limit='64m',pids_limit=64)
    command=services['submission']['command']
    command[command.index('--teamregex')+1]=r'^10\.78\.('+ '|'.join(map(str,plan['teams']))+r')\.254$'
    # Dedicated checker master per service; script, target and metrics cannot collide.
    base=generate.compose(2,out.name,19091,lock)['services']['checker']
    for index,slug in enumerate(plan['services']):
        checker=copy.deepcopy(base)
        words=['ctf-checkermaster','--service',slug,'--checkerscript',f'/demo/challenges/{slug}/checker.py',
               '--ippattern',f'10.78.%d.{index+2}','--checkercount','1','--interval','3',
               '--sudouser','nobody','--metrics-listen','0.0.0.0:9100']
        checker.update(restart='no',mem_limit='512m',cpus=.75,pids_limit=128,
            networks={'backend':{},'game':{'ipv4_address':f'10.78.0.{30+index}'}},
            command=['sh','-ec','cp /demo/checker.sudoers /etc/sudoers.d/silverhill; '
                     'chmod 0440 /etc/sudoers.d/silverhill; visudo -cf /etc/sudoers >/dev/null; exec '+shlex.join(words)])
        services['checker-'+slug]=checker
    for name,spec in applications['services'].items():
        services[name]=copy.deepcopy(spec)
    for name,spec in shells['services'].items():
        services[name]=spec
        spec['command'][-1]=f"import time;time.sleep({plan['timing']['fixture_hard_deadline_seconds']})"
    config['volumes'].update(applications['volumes']);config['volumes'].update(shells['volumes'])
    for name,mib in RAM_VOLUMES.items():
        config['volumes'][name]={'driver':'local','driver_opts':{'type':'tmpfs','device':'tmpfs','o':f'size={mib}m,mode=1777'}}
    for name,spec in services.items():
        if spec.get('ports') or spec.get('restart')!='no' or spec.get('pull_policy')!='never' or spec.get('privileged'):
            raise ValueError('Unexpected access/restart/pull/privilege in '+name)
        if name not in applications['services'] and name not in shells['services']:
            if name not in ('participant-web','db'):
                # Component clocks share a single absolute expiry assigned at native launch.
                spec['environment']['SILVERHILL_EXPIRES_UNIX']='${SILVERHILL_EXPIRES_UNIX:?required}'
                mounts=spec.setdefault('volumes',[])
                if './config:/demo:ro' not in mounts: mounts.append('./config:/demo:ro')
                spec['command']=['python','-I','-B','/demo/deadline.py',*spec['command']]
    summary=copy.deepcopy(plan)
    summary.update(status='prepared-multi-service-stack',project=out.name,host=host,
        participant_theme='terminal-silver-native-scoreboard',native_executed=False,
        public_ports=False,services_begin_stopped=True,storage_allocation_mib=storage.total_mib(disk_plan))
    if reuse is not None:summary['storage_reuse']=reuse
    summary['new_storage_mib']=0 if reuse is not None else storage.total_mib(disk_plan)
    summary['pending']=['native image/config identity verification','fresh bounded storage and private native acceptance',
                        'external participant solve, submission, leaderboard and defensive patch','event load and capacity acceptance']
    def save(path,value):
        path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    save(out/'compose.yaml',config);save(out/'access-policy.json',policy);save(out/'storage-plan.json',disk_plan)
    save(out/'runtime-plan.json',summary);save(out/'gateway-plan.json',participant_gateway.layout(policy,'10.78.0.0/16','sh-multi-'+token))
    save(out/'config/rehearsal.json',summary)
    (out/'config/initialize.py').write_text(INITIALIZE,encoding='utf-8')
    (out/'config/deadline.py').write_text(DEADLINE,encoding='utf-8')
    core=out/'core';core.mkdir()
    for name in CORE: shutil.copyfile(Path(__file__).parent/name,core/name)
    # Only verified declared files. Never copy a challenge's build/author/credential directory.
    for name in plan['input_sha256']:
        relative=Path(name);slug=relative.parts[1]
        target=out/'config/challenges'/slug/('checker.py' if relative.parts[2]=='checker' else '/'.join(relative.parts[2:]))
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(review/name,target)
    shutil.copyfile(Path(__file__).parent/'native_multi_service.py',out/'native_multi_service.py')
    manifest={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(out.rglob('*')) if p.is_file()}
    save(out/'bundle-lock.json',manifest)
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--review',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--reuse-from',type=Path,help='Explicit frozen prior bundle; native checks verify cleanup and retained disks')
    a=p.parse_args();print(json.dumps(prepare(a.review,a.out,a.reuse_from),indent=2))
