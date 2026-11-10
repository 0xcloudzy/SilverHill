"""Run the participant UI against a fresh local FAUST database/web application.

Uses already-loaded images and an owned Compose project; no cloud calls/pulls.
The preview binds only 127.0.0.1. Removes only this project's containers/volumes.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import generate
from theme_http_smoke import DOCKER


def run(words,timeout=30):
    return subprocess.check_output(DOCKER+list(words),text=True,stderr=subprocess.STDOUT,timeout=timeout).strip()


def smoke(out,hold_seconds):
    if not 0<=hold_seconds<=240:raise ValueError('Preview hold must be 0..240 seconds')
    original=sorted(run(['ps','-aq','--no-trunc']).split())
    images=sorted(run(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).splitlines())
    (out/'baseline.json').write_text(json.dumps(dict(containers=original,images=images),indent=2)+'\n')
    project='silverhill-rehearsal-terminal-'+uuid.uuid4().hex[:10]
    work=out/project
    generate.generate(work,2,participant_theme=True)
    config=json.loads((work/'compose.yaml').read_text())
    del config['services']['proxy'];del config['networks']['frontend']
    # Desktop drops published mappings on internal-only networks. Only this
    # local fixture backend becomes a regular bridge; all host binds stay local.
    config['networks']['backend']['internal']=False
    for role,spec in config['services'].items():
        spec['restart']='no'
        if role=='checker':spec.update(mem_limit='512m',cpus=.75,pids_limit=128)
    config['services']['db'].update(mem_limit='512m',cpus=.75)
    config['services']['web'].update(mem_limit='256m',cpus=.5)
    config['services']['participant-web']['ports']=['127.0.0.1::8080']
    (work/'compose.yaml').write_text(json.dumps(config,indent=2)+'\n')
    compose=['compose','--project-directory',str(work),'-p',project,'-f',str(work/'compose.yaml')]
    report=dict(status='starting',synthetic_competition=True,real_faust_web_and_database=True,
                cloud_accessed=False,participant_solve_tested=False,checks=[])
    try:
        run(compose+['up','-d','--wait','db'],timeout=100)
        run(compose+['run','--rm','-T','init'],timeout=100)
        run(compose+['up','-d','--wait','web','participant-web'],timeout=100)
        cid=run(compose+['ps','-q','participant-web'])
        binding=run(['port',cid,'8080/tcp']).splitlines()
        port=next(b.rsplit(':',1)[1] for b in binding if b.startswith('127.0.0.1:'))
        url='http://127.0.0.1:'+port
        def get(path):
            try:
                with urllib.request.urlopen(url+path,timeout=5) as response:
                    return response.status,response.read()
            except urllib.error.HTTPError as error:return error.code,error.read()
        for path in ('/','/guide/','/competition/scoreboard/','/assets/silverhill.css','/assets/silverhill.js'):
            code,body=get(path);assert code==200,(path,code)
            report['checks'].append(path+' returns 200 from participant Nginx')
        for path in ('/admin/','/login/','/guide.html','/participant-ui/main.conf'):
            assert get(path)[0]==403,path
        native_html=run(compose+['exec','-T','web','python','-B','-c',
            "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8000/competition/scoreboard/').read().decode())"])
        themed=get('/competition/scoreboard/')[1].decode().strip()
        injection='<link rel="stylesheet" href="/assets/scoreboard-theme.css"></head>'
        assert native_html.count('</head>')==1
        assert themed==native_html.replace('</head>',injection),'Native scoreboard markup changed beyond CSS'
        assert 'id="team-template-row"' in themed
        assert 'Total Offense' in themed and 'Total Defense' in themed and 'Total SLA' in themed
        import re
        assets=set(re.findall(r'(?:src|href)="(/static/[^"?]+)',themed))
        assert '/static/scoreboard.js' in assets
        for path in sorted(assets):assert get(path)[0]==200,path
        assert get('/assets/scoreboard-theme.css')[0]==200
        report['checks'].append('native scoreboard HTML is identical except one stylesheet link; every original static dependency loads')
        report['native_scoreboard_structure_preserved']=True
        scores=json.loads(get('/competition/scoreboard.json')[1])
        status=json.loads(get('/competition/status.json')[1])
        assert type(scores['tick']) is int and isinstance(scores['teams'],list)
        assert status['services']==['Practice Store'],status
        report['checks'].append('actual FAUST pre-game scoreboard/status JSON contract accepted')
        report['initial_tick']=scores['tick']
        # Use real engine/checker and toy application roles; no diagnostic flag
        # generation, attack, submission or real participant acceptance is claimed.
        run(compose+['up','-d','--wait','team1','team2'],timeout=70)
        code="import django;django.setup();from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl,Service;c=GameControl.get_instance();c.tick_duration=30;c.start=timezone.now()+timedelta(seconds=3);c.end=c.start+timedelta(seconds=180);c.save();Service.objects.update(margin=5)"
        # The trusted web app needs its declared PYTHONPATH (/demo settings).
        run(compose+['exec','-T','web','python','-B','-c',code])
        run(compose+['up','-d','--wait','controller','submission','checker'],timeout=70)
        until=time.monotonic()+65
        while time.monotonic()<until:
            scores=json.loads(get('/competition/scoreboard.json')[1])
            if scores['tick']>=0 and len(scores['teams'])==2:break
            time.sleep(2)
        assert scores['tick']>=0 and len(scores['teams'])==2,scores
        report['checks'].append('real controller/checker completed a round and two teams appear in the real score feed')
        report['completed_round']=scores['tick'];report['teams']=len(scores['teams'])
        (out/'current-preview.json').write_text(json.dumps(dict(url=url,project=project,work=str(work)),indent=2)+'\n')
        print(json.dumps(dict(preview=url,real_faust=True,synthetic_competition=True,project=project)),flush=True)
        if hold_seconds:time.sleep(hold_seconds)
        report['status']='passed-local-terminal-app'
    except Exception as error:
        report['status']='failed'
        report['failure']=type(error).__name__+': '+str(error)
        if isinstance(error,subprocess.CalledProcessError):
            print((error.output or '')[-8000:],flush=True)
        print(run(compose+['logs','--tail','20']),flush=True)
        raise
    finally:
        run(compose+['down','--volumes','--remove-orphans','--timeout','5'],timeout=65)
        container_match=sorted(run(['ps','-aq','--no-trunc']).split())==original
        image_match=sorted(run(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).splitlines())==images
        report['owned_fixture_removed']=True
        report['original_container_and_image_identities_preserved']=container_match and image_match
        if not (container_match and image_match):report['status']='failed-cleanup'
        (out/'terminal-app-report.json').write_text(json.dumps(report,indent=2)+'\n')
        if not (container_match and image_match):raise RuntimeError('Container/image inventory differs; compare saved baseline')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--hold-seconds',type=int,default=0)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    smoke(args.out,args.hold_seconds)
