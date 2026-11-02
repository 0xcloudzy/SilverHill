"""Benchmark the real scoring code on a fresh schema and synthetic end-game data.

This is a data-volume test, not a five-hour elapsed-time or participant load test.
"""
import argparse
import json
import math
import os
import resource
import subprocess
import sys
import time
import uuid
from pathlib import Path


def inside(teams, ticks, services):
    import django
    from django.conf import settings
    from ctf_gameserver.web import base_settings
    config = {name: getattr(base_settings, name) for name in dir(base_settings) if name.isupper()}
    config.update(SECRET_KEY='synthetic-isolated-benchmark', DATABASES={'default': {
        'ENGINE': 'django.db.backends.postgresql', 'HOST': '127.0.0.1', 'PORT': '5432',
        'NAME': 'postgres', 'USER': 'postgres'}}, STATIC_ROOT='/tmp/static')
    settings.configure(**config)
    django.setup()
    from django.core.management import call_command
    call_command('migrate', 'auth', interactive=False, verbosity=0)
    call_command('migrate', interactive=False, verbosity=0)
    import psycopg2
    from ctf_gameserver.controller.scoring import calculate_scoreboard
    conn = psycopg2.connect(host='127.0.0.1', user='postgres', dbname='postgres')
    seeded = time.monotonic()
    with conn.cursor() as cursor:
        cursor.execute('''INSERT INTO auth_user
            (username,password,first_name,last_name,email,is_superuser,is_staff,is_active,date_joined)
            SELECT 'Bench'||n,'!', '', '', '', false,false,true,now() FROM generate_series(1,%s) n''', (teams,))
        cursor.execute('''INSERT INTO registration_team (user_id,net_number,informal_email,image,affiliation,country,nop_team)
            SELECT id,id,'', '', '', 'IN',false FROM auth_user''')
        cursor.execute('''INSERT INTO scoring_service (name,slug,margin,num_flagstores)
            SELECT 'Benchmark'||n,'bench-'||n,30,1 FROM generate_series(1,%s) n''', (services,))
        cursor.execute('''INSERT INTO scoring_checkertask (service_id,team_id,tick)
            SELECT s.id,u.id,n FROM scoring_service s CROSS JOIN auth_user u
            CROSS JOIN generate_series(0,%s) n''', (ticks-1,))
        cursor.execute('INSERT INTO scoring_flag (task_id,flagstore) SELECT id,0 FROM scoring_checkertask')
        cursor.execute('INSERT INTO scoring_statuscheck (task_id,status,timestamp) SELECT id,0,now() FROM scoring_checkertask')
        cursor.execute('''INSERT INTO scoring_capture (flag_id,capturing_team_id,tick,timestamp)
            SELECT f.id,u.id,t.tick,now() FROM scoring_flag f JOIN scoring_checkertask t ON t.id=f.task_id
            CROSS JOIN auth_user u WHERE u.id<>t.team_id''')
    conn.commit()
    seed_seconds = time.monotonic() - seeded
    started = time.monotonic()
    calculate_scoreboard(conn)
    seconds = time.monotonic() - started
    with conn.cursor() as cursor:
        cursor.execute('SELECT count(*) FROM scoring_capture')
        captures = cursor.fetchone()[0]
        cursor.execute('SELECT attack,defense,sla,total FROM scoring_scoreboard WHERE flagstore IS NULL')
        rows = cursor.fetchall()
        expected = (ticks*teams, -ticks*(teams-1)**.75, ticks*math.sqrt(teams))
        correct = len(rows) == teams*services and all(
            all(math.isclose(actual, wanted, rel_tol=1e-9) for actual, wanted in zip(row[:3], expected))
            and math.isclose(row[3], sum(expected), rel_tol=1e-9) for row in rows)
    result = dict(passed=correct and seconds<30, teams=teams, services=services, ticks=ticks,
        equivalent_game_data_minutes=ticks*2, flags=teams*ticks*services, captures=captures,
        capture_pattern='every opponent captures every flag once', seeding_seconds=seed_seconds,
        scoreboard_seconds=seconds, scoreboard_aggregate_rows=len(rows), scores_correct=correct,
        app_peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        scope='actual migrations/schema/scoring; synthetic dataset; no five-hour elapsed or live service load proof')
    print(json.dumps(result))
    if not result['passed']:
        raise SystemExit(1)


def host(args):
    from generate import APP, POSTGRES
    name = 'silverhill-scoring-' + uuid.uuid4().hex[:10]
    container = subprocess.check_output(['docker', 'run', '-d', '--name', name,
        '--label', 'silverhill.purpose=scoring-benchmark', '--network', 'none',
        '--memory', '768m', '--pids-limit', '128', '--tmpfs', '/var/lib/postgresql/data:rw,size=512m',
        '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', POSTGRES], text=True).strip()
    try:
        for _ in range(60):
            if subprocess.run(['docker', 'exec', container, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError('Benchmark database did not become ready')
        result = json.loads(subprocess.check_output(['docker', 'run', '--rm', '--network', f'container:{container}',
            '--memory', '768m', '--pids-limit', '128', '--mount',
            f'type=bind,source={Path(__file__).resolve()},target=/benchmark.py,readonly', APP,
            'python', '/benchmark.py', '--inside', '--teams', str(args.teams), '--ticks', str(args.ticks),
            '--services', str(args.services)], text=True))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))
    finally:
        subprocess.run(['docker', 'rm', '-f', container], check=True, stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--teams', type=int, default=50)
    parser.add_argument('--ticks', type=int, default=150)
    parser.add_argument('--services', type=int, default=1)
    parser.add_argument('--inside', action='store_true')
    parser.add_argument('--output', type=Path, default=Path('scoring-benchmark-result.json'))
    args = parser.parse_args()
    if not 2<=args.teams<=50 or not 1<=args.ticks<=150 or not 1<=args.services<=3:
        parser.error('Bounds: 2..50 teams, 1..150 ticks, 1..3 services')
    if args.inside:
        inside(args.teams, args.ticks, args.services)
    else:
        host(args)
