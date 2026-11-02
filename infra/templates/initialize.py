import json
from pathlib import Path
import django
django.setup()

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from ctf_gameserver.web.registration.models import Team
from ctf_gameserver.web.scoring.models import CheckerTask, GameControl, Service
from ctf_gameserver.web.flatpages.models import Flatpage

manifest = json.loads(Path('/demo/manifest.json').read_text())
with transaction.atomic():
    control = GameControl.get_instance()
    if control.current_tick != -1 or CheckerTask.objects.exists():
        raise SystemExit('Refusing initialization: this rehearsal already contains game rounds.')
    control.competition_name = 'SilverHill diagnostic rehearsal'
    control.registration_open = False
    control.services_public = timezone.now()
    control.tick_duration = manifest['tick_seconds']
    control.flag_prefix = 'SILVER_'
    control.save()
    Service.objects.get_or_create(slug='practice-store', defaults={'name': 'Practice Store', 'margin': 30})
    for number in range(1, manifest['teams'] + 1):
        user, created = get_user_model().objects.get_or_create(username=f'Rehearsal{number:02}')
        if created:
            user.set_unusable_password()
            user.save()
        Team.objects.get_or_create(user=user, defaults=dict(net_number=number,
            informal_email=f'team{number}@example.invalid', country='IN'))
    Flatpage.objects.update_or_create(category=None, slug='', defaults=dict(title='',
        content='# SilverHill infrastructure rehearsal\n\nSynthetic services; no event capacity claim.\n\n'
                '[Scoreboard](/competition/scoreboard/)'))
print(f'Initialized {manifest["teams"]} synthetic teams. No game clock was started.')
