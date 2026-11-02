#!/usr/bin/python3
"""Actual FAUST TCP submission cases against a fresh private RAM database."""
import asyncio
import contextlib
import datetime
import hashlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

APP='sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
POSTGRES='sha256:686f8a98bf44847d4c9060d9eb851939fd4e8a56925097679c1cc699c85cde9e'
STATE=Path('/var/lib/silverhill-submission-probe-20261102-1')
DOCKER=['/usr/bin/docker']


def response_code(payload,response):
    if not response.startswith(payload+b' '):raise ValueError('Unexpected submission response framing')
    code=response[len(payload)+1:].split(b' ',1)[0].strip().decode('ascii')
    if code not in ['OK','INV','OWN','OLD','DUP','ERR']:raise ValueError('Unexpected submission response code')
    return code


def inside():
    import django
    from django.conf import settings
    from ctf_gameserver.web import base_settings
    values={name:getattr(base_settings,name) for name in dir(base_settings) if name.isupper()}
    values.update(SECRET_KEY='synthetic-submission-contract',DATABASES={'default':{
        'ENGINE':'django.db.backends.postgresql','HOST':'127.0.0.1','PORT':'5432','NAME':'postgres','USER':'postgres'}},STATIC_ROOT='/tmp/static')
    settings.configure(**values);django.setup()
    from django.core.management import call_command
    call_command('migrate','auth',interactive=False,verbosity=0);call_command('migrate',interactive=False,verbosity=0)
    from django.contrib.auth import get_user_model
    from ctf_gameserver.web.registration.models import Team
    from ctf_gameserver.web.scoring.models import GameControl,Service,CheckerTask,Flag
    import psycopg2
    from prometheus_client import CollectorRegistry
    from ctf_gameserver.submission.submission import serve,make_metrics
    from ctf_gameserver.lib.flag import generate
    now=datetime.datetime.now(datetime.timezone.utc)
    control=GameControl.get_instance();control.competition_name='Synthetic submission contract'
    control.start=now-datetime.timedelta(minutes=1);control.end=now+datetime.timedelta(minutes=10)
    control.current_tick=1;control.tick_duration=120;control.flag_prefix='SYN_';control.save()
    service=Service.objects.create(name='Synthetic protocol',slug='synthetic-protocol')
    flags={}
    for number in (1,2):
        user=get_user_model().objects.create(username='Synthetic'+str(number),password='!')
        team=Team.objects.create(user=user,net_number=number,informal_email='fixture@example.invalid',country='IN')
        task=CheckerTask.objects.create(service=service,team=team,tick=0)
        flags[number]=Flag.objects.create(task=task,flagstore=0).id
    secret=secrets.token_bytes(32)
    valid=lambda team,expiry,signing=secret:generate(expiry,flags[team],team,signing,'SYN_').encode()
    future=now+datetime.timedelta(minutes=2)
    opponent=valid(2,future);own=valid(1,future)
    cases=[('malformed',1,b'not-a-valid-flag','INV'),('invalid signature',1,valid(2,future,secrets.token_bytes(32)),'INV'),
           ('own flag',1,own,'OWN'),('expired flag',1,valid(2,now-datetime.timedelta(seconds=1)),'OLD'),
           ('valid opponent flag',1,opponent,'OK'),('duplicate',1,opponent,'DUP'),
           ('second team valid capture',2,own,'OK'),('second team own flag',2,opponent,'OWN')]
    connection=psycopg2.connect(host='127.0.0.1',user='postgres',dbname='postgres')
    results=[]
    async def exchange(team,payload):
        reader,writer=await asyncio.open_connection('127.0.0.1',6666,local_addr=(f'127.0.0.{team}',0))
        try:
            await asyncio.wait_for(reader.readuntil(b'\n\n'),2)
            writer.write(payload+b'\n');await writer.drain()
            return response_code(payload,await asyncio.wait_for(reader.readline(),2))
        finally:writer.close();await writer.wait_closed()
    async def check():
        task=asyncio.create_task(serve('127.0.0.1',6666,connection,dict(flag_secret=secret,
            team_regex=re.compile(r'^127\.0\.0\.(1|2)$'),competition_name=control.competition_name,
            flag_prefix='SYN_',metrics=make_metrics(CollectorRegistry()))))
        await asyncio.sleep(.2)
        try:
            for label,team,payload,wanted in cases:
                observed=await exchange(team,payload)
                results.append({'case':label,'team':team,'expected':wanted,'observed':observed})
                if observed!=wanted:raise ValueError('Submission case failed: '+label+' observed '+observed)
            reader,writer=await asyncio.open_connection('127.0.0.1',6666,local_addr=('127.0.0.3',0))
            try:
                line=await asyncio.wait_for(reader.readline(),2)
                if b'Could not match your IP address' not in line:raise ValueError('Unmapped source not rejected')
            finally:writer.close();await writer.wait_closed()
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):await task
    asyncio.run(check())
    with connection.cursor() as cursor:
        cursor.execute('SELECT t.net_number,count(*) FROM scoring_capture c JOIN registration_team t ON t.user_id=c.capturing_team_id GROUP BY t.net_number ORDER BY t.net_number')
        captures=cursor.fetchall()
    connection.close()
    if captures!=[(1,1),(2,1)]:raise ValueError('Rejected/duplicate submissions changed capture counts')
    return {'status':'passed','checks':[row['case']+': '+row['observed'] for row in results]+
        ['unmapped source rejected','database contains exactly one legitimate capture per team'],
        'cases':results,'captures_by_team':captures,'scope':'real FAUST serve/TCP and PostgreSQL; synthetic active window; no final-network or event-load proof'}


def host():
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root session required')
    from run_storage_pilot import shutdown_window
    shutdown_window(Path('/run/systemd/shutdown/scheduled').read_text(),time.time())
    if STATE.exists():raise ValueError('Preserve previous submission fixture report')
    STATE.mkdir(mode=0o700)
    def run(args,check=True,timeout=30):
        return subprocess.run([str(x) for x in args],capture_output=True,text=True,check=check,timeout=timeout)
    original=set(run(DOCKER+['ps','-q','--no-trunc']).stdout.split());owned=[]
    report=dict(status='running',checks=[],failures=[],cleanup_errors=[],started_unix=time.time(),original_running_containers=len(original))
    try:
        for image,allowed in [(APP,set()),(POSTGRES,{'/var/lib/postgresql/data'})]:
            info=json.loads(run(DOCKER+['image','inspect',image]).stdout)[0]
            if not set(info['Config'].get('Volumes') or {})<=allowed:raise ValueError('Unexpected implicit image volumes')
        name='silverhill-submission-'+secrets.token_hex(5)
        db=run(DOCKER+['run','-d','--name',name,'--pull','never','--label','silverhill.kind=submission-probe',
            '--network','none','--memory','384m','--cpus','.5','--pids-limit','128',
            '--tmpfs','/var/lib/postgresql/data:rw,nosuid,nodev,size=256m','-e','POSTGRES_HOST_AUTH_METHOD=trust',POSTGRES]).stdout.strip()
        owned.append(db);deadline=time.monotonic()+30
        while run(DOCKER+['exec',db,'pg_isready','-h','127.0.0.1','-U','postgres'],check=False).returncode:
            if time.monotonic()>deadline:raise ValueError('Private database not ready')
            time.sleep(.5)
        app=run(DOCKER+['create','--name',name+'-app','--pull','never','--label','silverhill.kind=submission-probe',
            '--network','container:'+db,'--user','1000:1000','--read-only','--cap-drop','ALL',
            '--security-opt','no-new-privileges:true','--memory','384m','--cpus','.5','--pids-limit','128',
            '--tmpfs','/tmp:rw,nosuid,nodev,size=16m,uid=1000,gid=1000',
            '--mount','type=bind,src='+str(Path(__file__).resolve())+',dst=/probe.py,readonly',
            APP,'python','-B','/probe.py','--inside']).stdout.strip()
        owned.append(app)
        result=run(DOCKER+['start','--attach',app],timeout=100)
        observed=json.loads(result.stdout);report.update(observed)
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        if hasattr(error,'stderr'):report['operation_stderr']=error.stderr
    finally:
        for container in reversed(owned):
            try:run(DOCKER+['rm','-f',container])
            except Exception as error:report['cleanup_errors'].append(str(error))
        try:
            if not original<=set(run(DOCKER+['ps','-q','--no-trunc']).stdout.split()):raise ValueError('Original container stopped')
            report['original_running_containers_preserved']=True
        except Exception as error:report['cleanup_errors'].append(str(error))
        if report['cleanup_errors']:report['status']='failed-cleanup'
        report['finished_unix']=time.time();payload=json.dumps(report,indent=2)+'\n';(STATE/'report.json').write_text(payload)
        print('SILVERHILL_REPORT_BEGIN\n'+payload+'SILVERHILL_REPORT_END\nSILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:print(json.dumps(inside()))
    else:
        def interrupted(signum,frame):
            signal.signal(signal.SIGTERM,signal.SIG_IGN);raise InterruptedError('Submission probe deadline reached')
        signal.signal(signal.SIGTERM,interrupted)
        try:raise SystemExit(host())
        except Exception as error:print('Submission probe refused: '+str(error),file=sys.stderr);raise SystemExit(1)
