"""Organizer-only bridge: publish native game scores, finalize once at event end.

No public listener. The public HTTP container never receives the Docker socket.
The configured official dates must match before any game operation is allowed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import public_site

DOCKER = ['/usr/bin/docker','--host','unix:///var/run/docker.sock']
BASE = Path('/opt/silverhill-events')
EXPORT = r'''
import json
import django
django.setup()
from django.test import Client
from django.utils import timezone
from ctf_gameserver.web.scoring.models import GameControl
c=GameControl.get_instance()
if FINAL:
    assert timezone.now()>=c.end
    from django.db import connections
    import psycopg2
    from psycopg2.extensions import cursor as NativeCursor
    from ctf_gameserver.controller import scoring,database
    cfg=connections['default'].settings_dict
    expected_capture_query=('SELECT t.service_id, c.capturing_team_id, t.team_id, f.id, f.flagstore'
        '    FROM scoring_capture c, scoring_flag f, scoring_checkertask t'
        '    WHERE c.flag_id = f.id AND f.task_id = t.id')
    class EndCutoffCursor(NativeCursor):
        def execute(self,query,variables=None):
            if isinstance(query,str) and 'FROM scoring_capture c,' in query:
                if query!=expected_capture_query:raise ValueError('Pinned capture query changed; final scoring refused')
                return super().execute(query+' AND c.timestamp < %s',(c.end,))
            return super().execute(query,variables)
    with psycopg2.connect(host=cfg['HOST'],port=cfg['PORT'],dbname=cfg['NAME'],user=cfg['USER'],password=cfg['PASSWORD'],cursor_factory=EndCutoffCursor) as conn:
        database.cancel_checks(conn)
        scoring.calculate_scoreboard(conn)
client=Client(HTTP_HOST='localhost')
html=client.get('/competition/scoreboard/')
feed=client.get('/competition/scoreboard.json')
assert html.status_code==200 and feed.status_code==200, 'Native scoreboard export failed'
print(json.dumps(dict(start=c.start.timestamp(),end=c.end.timestamp(),final=FINAL,
    finalized=FINAL,captures_closed=FINAL,html=html.content.decode(),scoreboard=json.loads(feed.content))))
'''


def run(words, **kw):
    return subprocess.run([str(x) for x in words],check=True,capture_output=True,text=True,timeout=120,**kw)


def trusted(path):
    for item in (path,*path.parents):
        info=item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned organizer code/configuration')


def capture(stage, data, now=None):
    now=time.time() if now is None else now
    stage=Path(stage);data=Path(data)
    if stage.parent!=BASE or not re.fullmatch(r'silverhill-event-[a-z0-9-]{1,40}',stage.name):
        raise ValueError('Use an explicitly installed event stage')
    trusted(stage);trusted(stage/'config/event-plan.json');trusted(stage/'compose.yaml')
    schedule=public_site.read(data/'schedule.json')
    event=json.loads((stage/'config/event-plan.json').read_text())
    clock=event['schedule']
    if clock['start_unix']!=schedule['start'] or clock['end_unix']!=schedule['end']:
        raise ValueError('Rehearsal/other schedule refused; public event unchanged')
    if now<schedule['start']:return {'status':'waiting-for-official-start'}
    if (data/'final.json').exists():return {'status':'already-frozen'}
    config=json.loads((stage/'compose.yaml').read_text())
    ids=run(DOCKER+['ps','-aq','--filter','label=com.docker.compose.project='+stage.name]).stdout.split()
    rows=json.loads(run(DOCKER+['inspect',*ids]).stdout) if ids else []
    by_role={}
    for row in rows:
        labels=row['Config'].get('Labels') or {};role=labels.get('com.docker.compose.service')
        spec=config['services'].get(role)
        if not spec or row['Image']!=spec['image'] or labels.get('com.docker.compose.project.working_dir')!=str(stage):
            raise ValueError('Changed event container identity; no operation performed')
        by_role[role]=row
    required={'db','web','controller','submission'}|{n for n in config['services'] if n.startswith('checker-')}
    if not required <= set(by_role):raise ValueError('Incomplete prepared game platform; publication refused')
    if 'web' not in by_role or not by_role['web']['State']['Running']:
        raise ValueError('Real game web process unavailable; existing public results retained and marked delayed')
    final=now>=schedule['end']
    if final:
        # Close submissions first, then stop producers before final scoring. Never
        # stop the database/web or delete volumes/results as part of finishing.
        for roles in (['submission'], ['controller']+[n for n in by_role if n.startswith('checker-')]):
            selected=[by_role[n]['Id'] for n in roles if n in by_role and by_role[n]['State']['Running']]
            if selected:run(DOCKER+['stop','--timeout','5',*selected])
        selected=[r['Id'] for r in by_role.values() if r['Config']['Labels'].get('silverhill.kind')=='team-service' and r['State']['Running']]
        if selected:run(DOCKER+['stop','--timeout','5',*selected])
        # A second inspection proves gameplay writers are stopped before marking final.
        writers=[r['Id'] for n,r in by_role.items() if n in ('submission','controller') or n.startswith('checker-')]
        if writers and any(r['State']['Running'] for r in json.loads(run(DOCKER+['inspect',*writers]).stdout)):
            raise ValueError('Game writers still running; final publication refused')
    code='FINAL='+repr(final)+'\n'+EXPORT
    value=run(DOCKER+['exec','-i',by_role['web']['Id'],'python','-I','-B','-c',code]).stdout
    if len(value.encode())>public_site.MAX_SNAPSHOT:raise ValueError('Oversized scoreboard export')
    return public_site.publish(data,json.loads(value),now=now)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--event-stage',type=Path,required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--watch',action='store_true')
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Organizer root process required')
    trusted(args.data);trusted(Path(__file__).resolve())
    while True:
        try:
            result=capture(args.event_stage,args.data)
            print(json.dumps(result),flush=True)
            if result['status'] in ('already-frozen','final-results-frozen') or not args.watch:return
        except Exception as error:
            print(json.dumps({'status':'publication-failed','error':type(error).__name__+': '+str(error)}),file=sys.stderr,flush=True)
            if not args.watch:raise
        schedule=public_site.read(args.data/'schedule.json')
        # Wake at the configured scoring end rather than waiting another poll interval.
        delay=min(30,max(0,schedule['end']-time.time())) if time.time()<schedule['end'] else 5
        time.sleep(max(.2,delay))


if __name__=='__main__':main()
