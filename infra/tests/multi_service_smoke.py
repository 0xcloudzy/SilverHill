"""Local Docker/real FAUST two-service acceptance; explicit runc adapter, no cloud.

This does not certify native gVisor, host storage, SSH/VPN or event capacity.
Input is a private amd64 review bundle; no challenge source is checked in here.
"""
import argparse
import copy
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import rehearsal_stack
from theme_http_smoke import DOCKER


def run(words,timeout=30):
    return subprocess.check_output(DOCKER+list(map(str,words)),text=True,stderr=subprocess.STDOUT,timeout=timeout).strip()


def smoke(review,out):
    original=sorted(run(['ps','-aq','--no-trunc']).split())
    images=sorted(run(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).splitlines())
    summary=rehearsal_stack.prepare(review,out)
    cfg=json.loads((out/'compose.yaml').read_text());policy=json.loads((out/'access-policy.json').read_text())
    if policy['architecture']!='amd64':raise ValueError('Use an explicitly prepared amd64 review for this local test')
    if any(n.startswith('silverhill-team') for n in run(['ps','-a','--format','{{.Names}}']).splitlines()):raise ValueError('Existing team fixture; preserve')
    # The native bundle is not changed. This separate test-only composition
    # replaces gVisor with runc and disks with capped RAM volumes explicitly.
    local=copy.deepcopy(cfg);project=out.name
    for name,item in local['services'].items():
        if item.get('runtime'):item['runtime']='runc'
        if item.get('network_mode')=='none':item['volumes']=[v for v in item['volumes'] if not isinstance(v,dict) or v.get('type')!='bind']
        if name=='participant-web':item['ports']=['127.0.0.1::8080']
    for name,row in local['volumes'].items():
        if row.get('external'):
            size=64 if name.endswith('-source') else 128
            local['volumes'][name]={'name':project+'-'+name,'driver':'local','driver_opts':
                {'type':'tmpfs','device':'tmpfs','o':f'size={size}m,uid=1000,gid=1000,mode=0755'}}
    local['networks']={'backend':{'internal':False},'game':{'internal':True,'ipam':{'config':[{'subnet':'10.78.0.0/16'}]}}}
    # Keep RAM volumes alive between the seeding/init and long-running roles.
    local['services']['holder']=dict(image=cfg['services']['web']['image'],pull_policy='never',network_mode='none',
        user='1000:1000',read_only=True,cap_drop=['ALL'],security_opt=['no-new-privileges:true'],
        mem_limit='64m',cpus=.1,pids_limit=32,restart='no',
        command=['python','-I','-B','-c','import time;time.sleep(600)'],
        volumes=[f'{name}:/hold/{i}' for i,name in enumerate(local['volumes'])])
    # Native application paths are volume keys (not the host/device names).
    (out/'local-compose.yaml').write_text(json.dumps(local,indent=2)+'\n')
    (out/'.env.test').write_text((out/'.env').read_text()+f'SILVERHILL_EXPIRES_UNIX={time.time()+600}\n')
    # A short clock is used only in the local diagnostic config copy.
    rehearsal=json.loads((out/'config/rehearsal.json').read_text());rehearsal['timing']['tick_seconds']=30
    (out/'config/rehearsal.json').write_text(json.dumps(rehearsal)+'\n')
    compose=['compose','--project-directory',str(out),'--env-file',str(out/'.env.test'),'-p',project,'-f',str(out/'local-compose.yaml')]
    apps=[r['container'] for rows in policy['teams'].values() for r in rows.values()]
    shells=[r['container'] for r in policy['workspaces'].values()]
    checkers=['checker-'+slug for slug in summary['services']]
    report=dict(status='running',checks=[],cloud_accessed=False,native_gvisor_tested=False,
        native_bounded_disks_tested=False,ssh_vpn_tested=False,participant_solve_tested=False,
        adapter='local runc and capped RAM disks; original native deployment remains separate')
    def check(message):report['checks'].append(message);print('PASS: '+message,flush=True)
    def web(code):return run(compose+['exec','-T','web','python','-B','-c','import django;django.setup();'+code])
    def round_after(previous):
        end=time.monotonic()+75
        while time.monotonic()<end:
            rows=json.loads(web("import json;from ctf_gameserver.web.scoring.models import StatusCheck;print(json.dumps(list(StatusCheck.objects.values('task__tick','task__team__net_number','task__service__slug','status'))))"))
            for tick in sorted({r['task__tick'] for r in rows if r['task__tick']>previous}):
                got={(r['task__team__net_number'],r['task__service__slug']) for r in rows if r['task__tick']==tick and r['status']==0}
                if got=={(t,s) for t in summary['teams'] for s in summary['services']}:return tick
            time.sleep(2)
        raise ValueError('No complete successful round for all four team/service targets')
    try:
        run(compose+['up','-d','holder'],timeout=40)
        # Seed only the declared release; the author/checker directory is never an app/workspace mount.
        for team,rows in policy['teams'].items():
            for slug,selected in rows.items():
                spec=next(v for v in local['volumes'].values() if v.get('name')==project+'-'+selected['source_volume'])
                run(['run','--rm','--pull','never','--network','none','--read-only','--user','1000:1000','--cap-drop','ALL',
                    '--memory','128m','--pids-limit','32','--mount','type=volume,src='+spec['name']+',dst=/workspace',
                    '--mount','type=bind,src='+str(out/'config/challenges'/slug/'release')+',dst=/seed,readonly',
                    cfg['services']['web']['image'],'python','-I','-B','-c',"import shutil;shutil.copytree('/seed','/workspace',dirs_exist_ok=True)"],timeout=30)
        run(compose+['create',*apps],timeout=50)
        run(compose+['up','-d',*shells],timeout=40)
        for team,item in policy['workspaces'].items():
            code="from pathlib import Path;import os;assert os.getuid()==1000;assert not Path('/data').exists();assert not Path('/var/run/docker.sock').exists();assert set(p.name for p in Path('/workspace/challenges').iterdir())=="+repr(set(summary['services']))
            run(['exec',item['container'],'python','-I','-B','-c',code])
        check('two non-root networkless common workspaces expose both assigned sources and no application data or Docker socket')
        run(compose+['up','-d','--wait','db'],timeout=90);run(compose+['run','--rm','-T','init'],timeout=90)
        run(compose+['up','-d','--wait','web','participant-web'],timeout=90)
        cid=run(compose+['ps','-q','participant-web']);port=next(x.rsplit(':',1)[1] for x in run(['port',cid,'8080/tcp']).splitlines() if x.startswith('127.0.0.1:'))
        url='http://127.0.0.1:'+port
        def get(path):
            with urllib.request.urlopen(url+path,timeout=5) as res:return res.read()
        for path in ('/','/guide/','/competition/scoreboard/','/assets/scoreboard-theme.css'):get(path)
        page=get('/competition/scoreboard/').decode()
        if not all(slug in page for slug in summary['services']) or 'team-template-row' not in page:raise ValueError('Native multi-service scoreboard columns missing')
        check('approved home/guide/theme and original scoreboard with two service columns load from actual FAUST/Nginx')
        run(compose+['up','-d','--no-deps',*apps],timeout=45)
        web("from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl;c=GameControl.get_instance();c.start=timezone.now()+timedelta(seconds=3);c.end=c.start+timedelta(seconds=240);c.valid_ticks=5;c.save()")
        run(compose+['up','-d','--wait','controller','submission',*checkers],timeout=75)
        tick=round_after(-1);check('real engine and two independent challenge checkers pass every team/service pair in one completed round')
        team=summary['teams'][0];neighbor=summary['teams'][1]
        for slug in summary['services']:
            shell=policy['workspaces'][str(team)]['container']
            run(['exec',shell,'python','-I','-B','-c',f"from pathlib import Path;p=Path('/workspace/challenges/{slug}/server.py');p.write_bytes(p.read_bytes()+b'\\n# local rehearsal edit\\n')"])
            run(compose+['restart',policy['teams'][str(team)][slug]['container']],timeout=35)
            other=policy['workspaces'][str(neighbor)]['container']
            run(['exec',other,'python','-I','-B','-c',f"from pathlib import Path;assert b'# local rehearsal edit' not in Path('/workspace/challenges/{slug}/server.py').read_bytes()"])
        round_after(tick);check('matching-source edits/restarts retain historical checker flags while neighboring team sources remain unchanged')
        scores=json.loads(get('/competition/scoreboard.json'));status=json.loads(get('/competition/status.json'))
        report.update(scoreboard_team_count=len(scores['teams']),engine_service_order=status['services'])
        # FAUST views order both the native columns and feeds by Service.name.
        # Deployment address/checker ordering is a separate explicit mapping.
        if len(scores['teams'])!=2 or status['services']!=sorted(summary['services']):
            raise ValueError('Unexpected score/status contract: '+json.dumps({'teams':len(scores['teams']),'services':status['services']}))
        report.update(status='passed-local-two-service-stack',teams=summary['teams'],services=summary['services'],theme='terminal-silver-native-scoreboard')
    except BaseException as error:
        report.update(status='failed',failure=type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):print((error.output or '')[-2500:],flush=True)
        raise
    finally:
        run(compose+['down','--volumes','--remove-orphans','--timeout','5'],timeout=80)
        same=sorted(run(['ps','-aq','--no-trunc']).split())==original and sorted(run(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).splitlines())==images
        report.update(owned_fixture_removed=True,original_container_and_image_identities_preserved=same)
        if not same:report['status']='failed-cleanup'
        (out/'local-two-service-report.json').write_text(json.dumps(report,indent=2)+'\n')
        if not same:raise RuntimeError('Original Docker inventory differs')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--review',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();smoke(a.review,a.out)
