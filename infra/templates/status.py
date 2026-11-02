"""Private organizer summary; never prints secrets, captured flags or checker state."""
import json
import django
django.setup()

from django.db.models import Count, F, Max
from django.utils import timezone
from ctf_gameserver.web.registration.models import Team
from ctf_gameserver.web.scoring.models import Capture, CheckerTask, Flag, GameControl, ScoreBoard, StatusCheck

control = GameControl.get_instance()
tick = StatusCheck.objects.aggregate(value=Max('task__tick'))['value']
latest = StatusCheck.objects.filter(task__tick=tick)
durations = list(CheckerTask.objects.filter(exec_end__isnull=False).annotate(
    duration=F('exec_end') - F('exec_start')).values_list('duration', flat=True))
durations = sorted(d.total_seconds() for d in durations if d is not None)
result = dict(observed_at=timezone.now().isoformat(), tick=control.current_tick,
    started=control.competition_started(), over=control.competition_over(),
    teams=Team.objects.count(), tasks=CheckerTask.objects.count(), flags=Flag.objects.count(),
    checks=StatusCheck.objects.count(), captures=Capture.objects.count(),
    scoreboard_rows=ScoreBoard.objects.count(), latest_checked_tick=tick,
    latest_statuses=list(latest.values('status').annotate(count=Count('id'))),
    completed_tasks=len(durations),
    checker_duration_max_seconds=max(durations, default=None),
    checker_duration_p95_seconds=durations[min(len(durations)-1, int(len(durations)*.95))] if durations else None)
print(json.dumps(result, indent=2))
