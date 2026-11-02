import argparse
from datetime import timedelta
import django
django.setup()

from django.db import transaction
from django.utils import timezone
from ctf_gameserver.web.scoring.models import CheckerTask, GameControl

parser = argparse.ArgumentParser()
parser.add_argument('--minutes', type=int, default=16)
args = parser.parse_args()
if not 6 <= args.minutes <= 300:
    parser.error('Use 6..300 minutes; confirm host shutdown/cost allowance first.')
with transaction.atomic():
    control = GameControl.objects.select_for_update().get()
    if args.minutes * 60 % control.tick_duration:
        raise SystemExit('Duration must contain whole game rounds; refusing a partial final tick.')
    if control.current_tick != -1 or CheckerTask.objects.exists() or control.start is not None:
        raise SystemExit('Refusing to reset or reschedule an existing rehearsal. Generate a fresh project.')
    control.start = timezone.now() + timedelta(seconds=20)
    control.end = control.start + timedelta(minutes=args.minutes)
    control.cancel_checks = False
    control.save()
    print('Start:', timezone.localtime(control.start).isoformat())
    print('End:', timezone.localtime(control.end).isoformat())
