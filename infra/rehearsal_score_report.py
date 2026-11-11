"""Retain real rehearsal score exports before disposable database cleanup.

No public listener and no synthetic scoring. This uses the same native final
calculation/capture cutoff as the official publisher, in separate rehearsal data.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import public_site
from public_site_bridge import EXPORT


def record(stage, final=False):
    import friends_rehearsal as friends
    stage = Path(stage)
    row, target = friends.current(stage)
    friends.multi.identity(stage)
    data = stage/'scoreboard-report'
    if (data/'final.json').exists():
        return {'status': 'already-frozen'}
    now = time.time()
    if now < row['start_unix']:
        return {'status': 'waiting-for-scoring-start'}
    if not (data/'schedule.json').exists():
        iso = lambda stamp: datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        public_site.configure(data, iso(row['start_unix']), iso(row['end_unix']))
    if final:
        if now < row['end_unix']:
            raise ValueError('Final export before the scheduled end refused')
        config = friends.multi.read(target/'compose.yaml')
        # Close incoming captures before stopping checker/controller producers.
        friends.platform(stage, target, 'stop', '--timeout', '5', 'submission')
        friends.platform(stage, target, 'stop', '--timeout', '5', 'controller',
                         *sorted(n for n in config['services'] if n.startswith('checker-')))
        module = friends.load_event_runtime(target)
        rows = module.Runtime(target, Path(friends.multi.identity(stage)['compose'])).owned()
        if any(r['State']['Running'] for r in rows
               if r['Config']['Labels']['com.docker.compose.service'] in ('submission', 'controller')
               or r['Config']['Labels']['com.docker.compose.service'].startswith('checker-')):
            raise ValueError('Scoring writers still running; final export refused')
    payload = json.loads(friends.query(stage, target, 'FINAL='+repr(final)+'\n'+EXPORT))
    if final:
        summary = friends.query(stage, target,
            "import json;from django.db.models import Count;"
            "from ctf_gameserver.web.scoring.models import StatusCheck,Capture;"
            "print(json.dumps(dict(check_rows=list(StatusCheck.objects.values('task__tick','status')"
            ".annotate(count=Count('id')).order_by('task__tick','status')),captures=Capture.objects.count())))")
        friends.multi.write(stage/'scoring-summary.json', json.loads(summary))
    result = public_site.publish(data, payload, now=time.time())
    with (stage/'scoreboard-history.jsonl').open('a') as handle:
        handle.write(json.dumps(dict(sample_unix=time.time(), **result))+'\n')
    return result
