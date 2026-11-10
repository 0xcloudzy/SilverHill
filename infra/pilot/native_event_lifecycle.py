"""Private native event lifecycle acceptance using the frozen two-service fixture.

Bundled beside native_multi_service.py by prepare_native_event_trial.py. This
adapter never substitutes a different runtime, mount verifier or access guard.
The production event_runtime.py is invoked as an isolated root CLI throughout.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent
sys.path.insert(0, str(HERE))
import native_multi_service as multi


def contract(stage):
    value = multi.read(stage / 'lifecycle-trial.json')
    token = stage.name.rsplit('-', 1)[1]
    if value != {
        'project': 'silverhill-event-native-' + token,
        'platform_mib': 576, 'database_mib': 512, 'static_mib': 64,
        'deadline_seconds': 360, 'team_disks_reused': True,
        'public_ports': False, 'event_capacity_tested': False,
    }:
        raise ValueError('Unexpected native lifecycle trial contract')
    return value


def platform_stage(stage):
    return Path('/opt/silverhill-events') / contract(stage)['project']


def preflight(bundle):
    project = contract(bundle)['project']
    modules = multi.modules(bundle)
    lock = modules['platform_images'].load(bundle / 'platform-lock.json')
    loaded = {role: json.loads(multi.docker('image', 'inspect', identity).stdout)[0]
              for role, identity in lock['images'].items()}
    modules['platform_images'].verify_loaded(lock, loaded, __import__('platform').machine())
    for path in (platform_stage(bundle), Path('/var/lib/silverhill-event-platform') / project):
        if path.exists() or path.is_symlink():
            raise ValueError('Prior lifecycle installation/storage exists; preserve and inspect')
    for suffix in ('service', 'timer'):
        path = Path('/etc/systemd/system') / (project + '-deadline.' + suffix)
        if path.exists() or path.is_symlink():
            raise ValueError('Deadline unit already exists; preserve')
    for role in ('pgdata', 'staticfiles'):
        if multi.docker('volume', 'inspect', project + '-' + role, check=False).returncode == 0:
            raise ValueError('Prior platform volume exists; preserve')
    multi.docker('info', '--format', '{{.ServerVersion}}')


def cli(r, action, check=True, timeout=180):
    target = platform_stage(r.stage)
    return multi.call([
        '/usr/bin/python3', '-I', '-B', target / 'event_runtime.py', action,
        '--stage', target, '--compose', r.state['compose'],
        '--expected-host', __import__('socket').gethostname(),
    ], timeout=timeout, check=check)


class Run(multi.Run):
    def platform(self, *args, timeout=100):
        target = platform_stage(self.stage)
        return multi.call([self.state['compose'], '--project-directory', target,
                           '-p', target.name, '-f', target / 'compose.yaml', *args], timeout=timeout)

    def query(self, code):
        return self.platform('exec', '-T', 'web', 'python', '-B', '-c',
            'import django;django.setup();' + code).stdout

    def diagnostics(self):
        value = self.platform('logs', '--no-color', '--tail', '20', timeout=12)
        multi.write(self.stage / 'private-failure-diagnostics.json',
                    {'private_log_tail': (value.stdout + value.stderr)[-24000:]})


def install(r):
    target = platform_stage(r.stage)
    source = r.stage / 'event-template' / target.name
    if target.exists() or target.is_symlink():
        raise ValueError('Event installation exists; preserve and inspect')
    deadline = int(time.time()) + contract(r.stage)['deadline_seconds']
    clock = dict(start_unix=deadline - 300, stop_deadline_unix=deadline,
                 start_utc=datetime.fromtimestamp(deadline - 300, timezone.utc).isoformat(),
                 end_utc=datetime.fromtimestamp(deadline - 10, timezone.utc).isoformat(), tick_seconds=30)
    # This root-owned test template gets its one immutable short trial window
    # before installation. The five-hour event candidate remains unchanged.
    multi.write(source / 'inputs/event-plan.json', {'schedule': clock})
    with (source / '.env').open('a') as handle:
        handle.write('SILVERHILL_EXPIRES_UNIX=' + str(deadline) + '\n')
    lock = {p.relative_to(source).as_posix(): multi.sha(p)
            for p in sorted(source.rglob('*')) if p.is_file() and p.name != 'bundle-lock.json'}
    multi.write(source / 'bundle-lock.json', lock)
    multi.call(['/usr/bin/python3', '-I', '-B', source / 'event_install.py',
                '--bundle', source, '--expected-host', __import__('socket').gethostname()])
    r.state['event_stage'] = str(target)
    r.state['event_deadline'] = deadline
    r.save()
    multi.call(['/usr/bin/python3', '-I', '-B', target / 'event_runtime.py',
                'provision-platform', '--stage', target, '--compose', r.state['compose'],
                '--expected-host', __import__('socket').gethostname(), '--max-total-mib', '576'], timeout=210)
    r.check('production platform storage provisions exactly 512 MiB DB and 64 MiB static; UUID/mount/volume guards pass')
    cli(r, 'initialize')
    refused = cli(r, 'initialize', check=False)
    if refused.returncode == 0 or 'Already initialized' not in refused.stderr:
        raise ValueError('Repeated initialization was not explicitly refused')
    cli(r, 'start')
    # Initializer leaves the rehearsal clock stopped. Set the already sealed
    # short schedule through the real model, without replacing engine flags.
    r.query("from datetime import datetime;from ctf_gameserver.web.scoring.models import GameControl;"
            "c=GameControl.get_instance();c.start=datetime.fromisoformat(" + repr(clock['start_utc']) + ");"
            "c.end=datetime.fromisoformat(" + repr(clock['end_utc']) + ");c.tick_duration=30;c.save()")
    r.check('isolated installed runtime initializes once, refuses reinitialization and starts guarded real platform with fixed stop timer')


def evidence(r):
    return json.loads(r.query(
        "import json;from ctf_gameserver.web.scoring.models import StatusCheck;"
        "print(json.dumps({'checks':list(StatusCheck.objects.order_by('pk').values('pk','task__tick',"
        "'task__team__net_number','task__service__slug','status'))}))"))


def worker(stage):
    r = Run(stage)
    r.report.update(scope='native persistent platform storage and production runtime lifecycle; private two-team fixture',
                    platform_allocation_mib=576, participant_solve_tested=False, host_reboot_tested=False)
    try:
        # Same accepted guard/access/source setup; no tmpfs platform volumes or keeper.
        multi.setup(r, platform_volumes=False)
        multi.install_ssh(r)
        multi.vpn(r)
        install(r)
        for team in r.plan['teams']:
            for slug in r.plan['services']:
                r.ssh(team, request='start ' + slug)
        tick = r.wait_round()
        before = evidence(r)['checks']
        if len(before) < 4:
            raise ValueError('Missing first complete native checker evidence')
        r.check('both real service checkers pass all four team/service combinations on the persistent game database')
        first = r.plan['teams'][0]
        for path, token in (('/', b'SilverHill'), ('/guide/', b'<html'),
                            ('/competition/scoreboard/', b'Scoreboard')):
            r.ns(first, '/usr/bin/python3', '-I', '-B', '-c',
                 "import urllib.request;r=urllib.request.urlopen('http://10.78.0.20:8080" + path +
                 "',timeout=5);assert r.status==200;assert " + repr(token) + " in r.read(262144)", timeout=10)
        r.check('approved home, guide and original themed scoreboard respond through the private encrypted peer')
        cli(r, 'stop')
        status = json.loads(cli(r, 'status').stdout)
        if status['running'] != 0:
            raise ValueError('Explicit stop left platform services running')
        cli(r, 'start')
        after = evidence(r)['checks']
        after_by_id = {row['pk']: row for row in after}
        if any(after_by_id.get(row['pk']) != row for row in before):
            raise ValueError('Scoring/checker history changed across platform stop/start')
        # Start is deliberately platform-only. Own workspaces/apps require an
        # explicit start after stop, as they do after the final event stop.
        multi.compose(stage, r.state, 'up', '-d', '--no-deps',
                      *[v['container'] for v in r.policy['workspaces'].values()])
        time.sleep(31)
        for team in r.plan['teams']:
            for slug in r.plan['services']:
                r.ssh(team, request='start ' + slug)
        restart_tick = int(r.query("from ctf_gameserver.web.scoring.models import GameControl;print(GameControl.get_instance().current_tick)"))
        r.wait_round(max(tick, restart_tick))
        r.check('production stop/start preserves database and old checker rows; later legitimate/history checks pass')
        deadline = r.state['event_deadline']
        if deadline - time.time() < 15:
            raise ValueError('Insufficient time to observe independent deadline; do not extend it')
        while time.time() < deadline + 65:
            status = json.loads(cli(r, 'status').stdout)
            ids = multi.read(platform_stage(stage) / 'runtime-state.json')['team_container_ids']
            rows = json.loads(multi.docker('inspect', *ids).stdout)
            if time.time() >= deadline and status['running'] == 0 and not any(x['State']['Running'] for x in rows):
                break
            time.sleep(2)
        else:
            raise ValueError('Fixed systemd deadline did not stop platform and bound team containers')
        unit = platform_stage(stage).name + '-deadline'
        trigger = multi.call(['/usr/bin/systemctl', 'show', unit + '.timer',
                              '--property=LastTriggerUSec', '--value']).stdout.strip()
        if not trigger or trigger in ('n/a', '0'):
            raise ValueError('Independent timer has no recorded firing')
        r.report['timer_last_trigger'] = trigger
        refused = cli(r, 'start', check=False)
        if refused.returncode == 0 or 'window expired' not in refused.stderr:
            raise ValueError('Expired lifecycle window was not refused')
        r.check('real fixed systemd deadline stops platform and bound team IDs; expired start is refused without deleting data')
        r.report.update(status='passed-native-event-lifecycle', services=r.plan['services'], teams=r.plan['teams'])
    except BaseException as error:
        r.report.update(status='failed', failure=type(error).__name__ + ': ' + str(error))
        if hasattr(error, 'stderr'):
            r.report['operation_stderr'] = (error.stderr or '')[-4000:]
        try:
            r.diagnostics()
        except Exception as diagnostic_error:
            r.report['diagnostic_error'] = type(diagnostic_error).__name__
        raise
    finally:
        multi.write(stage / 'worker-report.json', r.report)
        for child in r.children:
            child.terminate()
        for child in r.children:
            try:
                child.wait(timeout=120)
            except __import__('subprocess').TimeoutExpired:
                child.kill()
                child.wait(timeout=3)


def cleanup(stage):
    """Stop and remove only this trial's owned containers/units; retain disks."""
    state = multi.identity(stage)
    target = platform_stage(stage)
    try:
        if target.exists():
            if state.get('event_stage') != str(target):
                raise ValueError('Event installation is not journaled to this trial; preserve')
            holder = type('Holder', (), {'stage': stage, 'state': state})()
            # A runtime state is saved by provision, before initialization starts.
            if (target / 'runtime-state.json').exists():
                cli(holder, 'stop', timeout=75)
            # Refuse project ownership changes before Compose removes containers.
            sys.path.insert(0, str(target))
            import event_runtime
            runtime = event_runtime.Runtime(target, Path(state['compose']))
            runtime.owned()
            multi.call([state['compose'], '--project-directory', target, '-p', target.name,
                        '-f', target / 'compose.yaml', 'down', '--timeout', '5'], timeout=60)
            expected = event_runtime.timer_text(target, state.get('event_deadline', 1))
            for suffix, text in zip(('service', 'timer'), expected):
                p = Path('/etc/systemd/system') / (target.name + '-deadline.' + suffix)
                if p.exists() and (p.is_symlink() or p.read_text() != text):
                    raise ValueError('Deadline unit changed; preserve')
            multi.call(['/usr/bin/systemctl', 'disable', '--now', target.name + '-deadline.timer'], check=False)
            # Never remove a service unit while its independent stop action runs.
            until = time.monotonic() + 15
            while True:
                active = multi.call(['/usr/bin/systemctl', 'is-active', target.name + '-deadline.service'], check=False).stdout.strip()
                if active not in ('active', 'activating', 'deactivating'):
                    break
                if time.monotonic() >= until:
                    raise ValueError('Deadline stop service still active; preserve its unit')
                time.sleep(.2)
            for suffix in ('service', 'timer'):
                p = Path('/etc/systemd/system') / (target.name + '-deadline.' + suffix)
                p.unlink(missing_ok=True)
            multi.call(['/usr/bin/systemctl', 'daemon-reload'])
    except BaseException as error:
        failure = type(error).__name__ + ': ' + str(error)
        value = multi.read(stage / 'worker-report.json') if (stage / 'worker-report.json').exists() else {'checks': []}
        value.update(status='failed-cleanup', event_cleanup_error=failure)
        multi.write(stage / 'worker-report.json', value)
        # The networking beneath a possibly live project must remain for review.
        multi.write(stage / 'report.json', {**value, 'cleanup_errors': [failure], 'storage_retained': True})
        raise
    multi.cleanup(stage)
    report = multi.read(stage / 'report.json')
    storage_state = Path('/var/lib/silverhill-event-platform') / target.name / 'state.json'
    report.update(platform_storage_retained=storage_state.exists(), platform_allocation_limit_mib=576,
                  capacity_tested=False, external_participant_device_tested=False, host_reboot_tested=False)
    if storage_state.exists() and multi.read(storage_state).get('phase') == 'ready':
        try:
            runtime.store()
            report['retained_platform_storage_verified'] = True
        except BaseException as error:
            report['cleanup_errors'].append('Retained platform storage: ' + type(error).__name__ + ': ' + str(error))
            report['status'] = 'failed-cleanup'
    multi.write(stage / 'report.json', report)
