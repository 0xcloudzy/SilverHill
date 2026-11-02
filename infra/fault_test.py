"""Deliberately stop one synthetic team, observe DOWN, restart, observe recovery."""
import argparse
import datetime
import json
import subprocess
import time
from pathlib import Path
from operate import project, status


def latest(dc, team, since):
    code = f'''import django,json; django.setup()
from ctf_gameserver.web.scoring.models import StatusCheck
item=StatusCheck.objects.filter(task__team__net_number={team},timestamp__gte={since!r}).order_by('-timestamp').values('status','task__tick').first()
print(json.dumps(item))
'''
    return json.loads(subprocess.check_output(dc + ['exec', '-T', 'web', 'python', '-c', code]))


def wait_for(dc, team, since, allowed):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        item = latest(dc, team, since)
        if item and item['status'] in allowed:
            return item
        time.sleep(4)
    raise RuntimeError('No expected fresh checker result within three minutes')


def main(path, output):
    _, manifest, dc = project(path)
    observed = status(dc)
    if not observed['started'] or observed['over']:
        raise ValueError('Rehearsal is not currently active')
    team = manifest['teams']
    now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
    initial = latest(dc, team, '1970-01-01T00:00:00+00:00')
    if not initial or initial['status'] != 0:
        raise ValueError('The test team must start with an OK result')
    down_since = now()
    try:
        subprocess.run(dc + ['stop', '--timeout', '3', f'team{team}'], check=True)
        down = wait_for(dc, team, down_since, {1})
    finally:
        restart_since = now()
        subprocess.run(dc + ['start', f'team{team}'], check=True)
    recovery = wait_for(dc, team, restart_since, {0, 4})
    result = dict(team=team, down_detected=down, restarted=True, recovery_detected=recovery,
        historical_flag_retention='NOT established: upstream diagnostic service is in-memory',
        scope='intentional outage of generated diagnostic only; original silverhill-dev untouched')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.project_dir.resolve(), args.output.resolve())
