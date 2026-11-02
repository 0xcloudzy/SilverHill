"""Exercise the pinned installed flag-generation/expiry path using synthetic data only."""
import datetime
import json
from types import SimpleNamespace
from unittest.mock import patch

from ctf_gameserver.checker import master
from ctf_gameserver.lib import flag

start = datetime.datetime(2026, 11, 2, tzinfo=datetime.timezone.utc)
control = dict(contest_start=start, valid_ticks=5, tick_duration=120, flag_prefix='TEST_')
loop = SimpleNamespace(db_conn=None, service={'id': 1}, flag_secret=b'synthetic-boundary-test')
loop.refresh_control_info = lambda: master.MasterLoop.refresh_control_info(loop)
task = {'_team_id': 2, 'team': 2}
params = {'tick': 7, 'flagstore': 0}
with patch.object(master.database, 'get_control_info', return_value=control), \
     patch.object(master.database, 'get_flag_id', return_value=42):
    value = master.MasterLoop.handle_flag_request(loop, task, params)
    expected_expiration = start + datetime.timedelta(seconds=1440)
    checks = {}
    for name, instant in [('before', expected_expiration-datetime.timedelta(microseconds=1)),
                          ('exactly_at', expected_expiration)]:
        with patch.object(flag, '_now', return_value=instant):
            checks[name + '_accepted'] = flag.verify(value, loop.flag_secret, 'TEST_') == (42, 2)
    with patch.object(flag, '_now', return_value=expected_expiration+datetime.timedelta(microseconds=1)):
        try:
            flag.verify(value, loop.flag_secret, 'TEST_')
        except flag.FlagExpired:
            checks['after_rejected'] = True
        else:
            checks['after_rejected'] = False
    control['valid_ticks'] = 6
    changed = master.MasterLoop.handle_flag_request(loop, task, params)
    checks['valid_ticks_changes_generated_flag'] = changed != value
print(json.dumps(dict(passed=all(checks.values()), checks=checks,
    scope='installed pinned engine with synthetic inputs and mocked database/clock; no live game mutation'), indent=2))
if not all(checks.values()):
    raise SystemExit(1)
