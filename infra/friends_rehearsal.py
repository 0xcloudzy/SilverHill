"""Operator-controlled friends rehearsal using guarded team and production platform code.

This module is bundled with a checksum-reviewed, explicit ten-team native adapter.
It does not select another image/runtime or overwrite any retained test storage.
"""
import argparse
import contextlib
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_multi_service as multi


def contract(stage):
    value = multi.read(stage/'friends-plan.json')
    token = stage.name.rsplit('-', 1)[1]
    if value['teams'] != list(range(1, 11)) or value['devices_per_team'] != 2 \
            or (value['source_mib'], value['data_mib']) not in ((16,32),(8,8),(2,4)) \
            or value['volume_namespace'] != 'r'+token[:6] \
            or not 0 < value['hard_deadline_unix'] < 4102444800 \
            or value['session_limit'] != 1 or value['platform_mib_per_session'] != 576 \
            or value['session_minutes'] not in (60, 120) \
            or type(value['purge_after_shutdown']) is not bool \
            or value['purge_after_shutdown'] != (value['session_minutes'] == 60):
        raise ValueError('Friends rehearsal contract differs')
    if (value['source_mib'], value['data_mib']) == (2,4):
        disks = multi.read(stage/'storage-plan.json')
        if value.get('storage_schema_version') != 2 or disks.get('schema_version') != 2 \
                or len(disks.get('volumes', [])) != 120:
            raise ValueError('Small rehearsal requires the explicit version 2 storage contract')
        for row in disks['volumes']:
            if row.get('block_bytes') != 1024 or row.get('journal_mib') != 1 \
                    or row.get('inodes') != 1024 \
                    or row.get('size_mib') != (2 if row['name'].endswith('-source') else 4):
                raise ValueError('Small rehearsal storage format differs')
    return value


def runtime(stage, target, action, *, timeout=200, check=True):
    state = multi.identity(stage)
    return multi.call(['/usr/bin/python3', '-I', '-B', target/'event_runtime.py', action,
        '--stage', target, '--compose', state['compose'], '--expected-host', socket.gethostname()],
        timeout=timeout, check=check)


def platform(stage, target, *words, timeout=100):
    state = multi.identity(stage)
    return multi.call([state['compose'], '--project-directory', target, '-p', target.name,
        '-f', target/'compose.yaml', *words], timeout=timeout)


def query(stage, target, code):
    return platform(stage, target, 'exec', '-T', 'web', 'python', '-B', '-c',
        'import django;django.setup();'+code).stdout


@contextlib.contextmanager
def operation(stage):
    multi.identity(stage)
    path = stage/'friends-operation.lock'
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def sessions(stage):
    path = stage/'sessions.json'
    return multi.read(path) if path.exists() else {'sessions': []}


def current(stage):
    rows = sessions(stage)['sessions']
    if not rows:
        raise ValueError('No session exists; use start --minutes 60 or 120')
    row = rows[-1]
    prefix = 'silverhill-event-friends-'+stage.name.rsplit('-', 1)[1]+'-s'
    if row['project'] != prefix+f"{len(rows):02}" or row['stage'] != '/opt/silverhill-events/'+row['project']:
        raise ValueError('Session identity differs')
    return row, Path(row['stage'])


def retire_timer(stage, target, deadline):
    module = load_event_runtime(target)
    texts = module.timer_text(target, deadline)
    for suffix, text in zip(('service', 'timer'), texts):
        path = Path('/etc/systemd/system')/(target.name+'-deadline.'+suffix)
        if path.exists() and (path.is_symlink() or path.read_text() != text):
            raise ValueError('Session deadline unit changed; preserve')
    multi.call(['systemctl', 'disable', '--now', target.name+'-deadline.timer'], check=False)
    multi.call(['systemctl', 'stop', target.name+'-deadline.service'], check=False, timeout=180)
    for suffix in ('service', 'timer'):
        path = Path('/etc/systemd/system')/(target.name+'-deadline.'+suffix)
        if path.exists():
            if path.is_symlink() or path.read_text() != texts[0 if suffix == 'service' else 1]:
                raise ValueError('Session deadline changed during retirement')
            path.unlink()
    multi.call(['systemctl', 'daemon-reload'])


def ready(stage):
    multi.identity(stage)
    result = multi.read(stage/'worker-report.json')
    if result.get('status') != 'ready-for-participants':
        raise ValueError('Setup is not ready; inspect status and logs before starting')
    if time.time() >= contract(stage)['hard_deadline_unix']:
        raise ValueError('Rehearsal access expired')
    multi.modules(stage)['network_guard'].Guard.load(multi.CORE/'network-state.json').verify(
        multi.read(multi.CORE/'access-policy.json'))


def live_snapshot(stage):
    state = multi.identity(stage)
    data = {'sample_unix': time.time()}
    mem = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
    cpu = [int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
    previous_path = stage/'metrics-latest.json'
    previous = multi.read(previous_path) if previous_path.exists() else {}
    data.update(host_memory_used_mib=round((mem['MemTotal']-mem['MemAvailable'])/1024, 2),
        host_memory_available_mib=round(mem['MemAvailable']/1024, 2), cpu_counters=cpu,
        host_cpu_percent=None, host_disk_free_gib=round(shutil.disk_usage('/var/lib').free/1024**3, 3))
    if previous.get('cpu_counters'):
        delta = [a-b for a, b in zip(cpu, previous['cpu_counters'])]
        if sum(delta) > 0:
            data['host_cpu_percent'] = round(100*(sum(delta)-delta[3]-delta[4])/sum(delta), 2)
    plan = multi.read(stage/'storage-plan.json')
    disk = {'source': {'used_bytes': 0, 'available_bytes': 0}, 'data': {'used_bytes': 0, 'available_bytes': 0}}
    instances = []
    for row in plan['volumes']:
        mount = Path(plan['root'])/'mounts'/row['name']
        if not os.path.ismount(mount):
            raise ValueError('Expected retained storage mount missing')
        v = os.statvfs(mount)
        role = row['name'].rsplit('-', 1)[1]
        group = disk[role]
        group['used_bytes'] += (v.f_blocks-v.f_bfree)*v.f_frsize
        group['available_bytes'] += v.f_bavail*v.f_frsize
        instances.append(dict(name=row['name'], role=role,
            used_bytes=(v.f_blocks-v.f_bfree)*v.f_frsize,
            available_bytes=v.f_bavail*v.f_frsize,
            used_inodes=v.f_files-v.f_ffree, available_inodes=v.f_favail))
    data['team_filesystems'] = disk
    data['team_filesystem_instances'] = instances
    projects = [state['project']] + [r['project'] for r in sessions(stage)['sessions']]
    ids = []
    for project in projects:
        ids += multi.docker('ps', '-q', '--filter', 'label=com.docker.compose.project='+project).stdout.split()
    data['containers'] = []
    if ids:
        output = multi.docker('stats', '--no-stream', '--format', '{{json .}}', *ids, timeout=25).stdout
        data['containers'] = [json.loads(line) for line in output.splitlines() if line.strip()]
    with (stage/'metrics.jsonl').open('a') as handle:
        handle.write(json.dumps(data)+'\n')
    multi.write(previous_path, data)
    return data


def start(stage, minutes):
    if type(minutes) is not int or not 5 <= minutes <= 180:
        raise ValueError('Use an explicit 5..180 minute friends session')
    with operation(stage):
        ready(stage)
        if minutes != contract(stage)['session_minutes']:
            raise ValueError('Use the fixed duration for this separate rehearsal package')
        log = sessions(stage)
        if len(log['sessions']) >= contract(stage)['session_limit']:
            raise ValueError('This package has already started its session; use status or resume')
        if log['sessions']:
            prior, target = current(stage)
            if prior['phase'] == 'arming':
                raise ValueError('Prior initialization is incomplete; preserve it and inspect logs')
            if not prior.get('ended_early') and time.time() < prior['end_unix']:
                raise ValueError('A session already exists; use status, resume, or end first')
            runtime(stage, target, 'stop')
            retire_timer(stage, target, prior['deadline_unix'])
            # Validate actual owned containers before removing only their definitions.
            module = load_event_runtime(target)
            module.Runtime(target, Path(multi.identity(stage)['compose'])).owned()
            platform(stage, target, 'down', '--timeout', '5')
        index = len(log['sessions'])+1
        project = 'silverhill-event-friends-'+stage.name.rsplit('-', 1)[1]+f'-s{index:02}'
        target = Path('/opt/silverhill-events')/project
        source = stage/'event-templates'/project
        start_unix = int(time.time())+90
        end_unix = start_unix+minutes*60
        deadline = end_unix+300
        if deadline >= contract(stage)['hard_deadline_unix']:
            raise ValueError('Session plus cleanup would exceed the fixed rehearsal expiry')
        clock = {'start_unix': start_unix, 'end_unix': end_unix, 'stop_deadline_unix': deadline,
            'start_utc': datetime.fromtimestamp(start_unix, timezone.utc).isoformat(),
            'end_utc': datetime.fromtimestamp(end_unix, timezone.utc).isoformat(), 'tick_seconds': 120}
        # Both templates are immutable before this explicit once-only arming step.
        # Failure retains this session and refuses an implicit retry/reinitialization.
        row = {'project': project, 'stage': str(target), 'start_unix': start_unix,
               'end_unix': end_unix, 'deadline_unix': deadline, 'minutes': minutes, 'phase': 'arming'}
        log['sessions'].append(row)
        multi.write(stage/'sessions.json', log)
        multi.write(source/'inputs/event-plan.json', {'schedule': clock})
        cfg = multi.read(source/'config/event-plan.json')
        cfg['schedule'] = clock
        multi.write(source/'config/event-plan.json', cfg)
        seal(source)
        multi.call(['/usr/bin/python3', '-I', '-B', source/'event_install.py', '--bundle', source,
                    '--expected-host', socket.gethostname()])
        state = multi.identity(stage)
        multi.call(['/usr/bin/python3', '-I', '-B', target/'event_runtime.py', 'provision-platform',
            '--stage', target, '--compose', state['compose'], '--expected-host', socket.gethostname(),
            '--max-total-mib', '576'], timeout=220)
        # Initialization/first startup happens before the visible game clock is armed.
        shells = [v['container'] for v in multi.read(stage/'access-policy.json')['workspaces'].values()]
        multi.compose(stage, state, 'up', '-d', '--no-deps', *shells, timeout=180)
        runtime(stage, target, 'initialize')
        runtime(stage, target, 'start')
        start_unix = int(time.time())+30
        end_unix = start_unix+minutes*60
        if end_unix > deadline-30:
            raise ValueError('Initialization consumed the fixed stop margin; preserve and inspect')
        query(stage, target, "from datetime import datetime;from ctf_gameserver.web.scoring.models import GameControl;"
              "c=GameControl.get_instance();assert c.current_tick==-1 and c.start is None;"
              f"c.start=datetime.fromtimestamp({start_unix},__import__('datetime').timezone.utc);"
              f"c.end=datetime.fromtimestamp({end_unix},__import__('datetime').timezone.utc);c.save()")
        row.update(phase='running', start_unix=start_unix, end_unix=end_unix)
        multi.write(stage/'sessions.json', log)
        return {'status': 'session-started', 'session': index, 'minutes': minutes,
            'start_utc': datetime.fromtimestamp(start_unix, timezone.utc).isoformat(),
            'end_utc': datetime.fromtimestamp(end_unix, timezone.utc).isoformat(),
            'applications_auto_started': False, 'fresh_scoring_database': True}


def seal(path):
    multi.write(path/'bundle-lock.json', {p.relative_to(path).as_posix(): multi.sha(p)
        for p in sorted(path.rglob('*')) if p.is_file() and p != path/'bundle-lock.json'})


def load_event_runtime(target):
    spec = __import__('importlib.util', fromlist=['util']).spec_from_file_location('_friends_event_runtime', target/'event_runtime.py')
    module = __import__('importlib.util', fromlist=['util']).module_from_spec(spec)
    sys.path.insert(0, str(target))
    spec.loader.exec_module(module)
    return module


def stop(stage, end=False):
    with operation(stage):
        row, target = current(stage)
        state = multi.identity(stage)
        policy = multi.read(stage/'access-policy.json')
        names = [r['container'] for rows in policy['teams'].values() for r in rows.values()]
        rows = json.loads(multi.docker('inspect', *names).stdout)
        running = [r['Name'].lstrip('/') for r in rows if r['State']['Running']]
        if end:
            query(stage, target, 'from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl;'
                  'c=GameControl.get_instance();c.end=timezone.now();c.save()')
        runtime(stage, target, 'stop')
        log = sessions(stage)
        log['sessions'][-1].update(phase='ended' if end else 'stopped', running_applications=running)
        if end:
            log['sessions'][-1]['ended_early'] = True
        multi.write(stage/'sessions.json', log)
        return {'status': 'session-ended' if end else 'services-stopped', 'data_preserved': True,
                'clock_paused': False, 'access_packs_retained': True}


def resume(stage):
    with operation(stage):
        ready(stage)
        row, target = current(stage)
        if row.get('ended_early') or time.time() >= row['end_unix'] or row['phase'] != 'stopped':
            raise ValueError('Only a stopped, unexpired session can resume; start never extends it')
        state = multi.identity(stage)
        policy = multi.read(stage/'access-policy.json')
        names = [r['container'] for r in policy['workspaces'].values()]
        multi.compose(stage, state, 'up', '-d', '--no-deps', *names, timeout=180)
        runtime(stage, target, 'start')
        allowed = {r['container'] for rows in policy['teams'].values() for r in rows.values()}
        if set(row.get('running_applications', []))-allowed:
            raise ValueError('Unexpected saved application identity')
        if row.get('running_applications'):
            multi.compose(stage, state, 'up', '-d', '--no-deps', *row['running_applications'], timeout=180)
        log = sessions(stage)
        log['sessions'][-1]['phase'] = 'running'
        multi.write(stage/'sessions.json', log)
        return {'status': 'session-resumed', 'database_reinitialized': False, 'end_extended': False}


def packs(r):
    """Separate per-device VPN keys; never put secrets in routine status output."""
    stage = r.stage
    root = stage/'participant-packs'
    root.mkdir(mode=0o700)
    server_key = multi.call(['wg', 'genkey']).stdout.strip()
    public = multi.call(['wg', 'pubkey'], input=server_key+'\n').stdout.strip()
    server = '[Interface]\nPrivateKey = '+server_key+'\nListenPort = 51820\n'
    host = ' '.join((stage/'host_key.pub').read_text().split()[:2])
    import zipfile
    for team in range(1, 11):
        folder = root/f'Team{team:02}'
        folder.mkdir(mode=0o700)
        shutil.copyfile(stage/f'client{team}', folder/'team-key')
        (folder/'team-key').chmod(0o600)
        (folder/'known_hosts').write_text('silverhill-friends '+host+'\n')
        (folder/'ssh_config').write_text('Host silverhill-team\n    HostName 10.78.0.254\n    Port 2222\n'
            f'    User silverhill-team{team:03}\n    IdentityFile ./team-key\n    IdentitiesOnly yes\n'
            '    UserKnownHostsFile ./known_hosts\n    HostKeyAlias silverhill-friends\n    StrictHostKeyChecking yes\n'
            '    ServerAliveInterval 15\n    ServerAliveCountMax 3\n')
        for device in (1, 2):
            private = multi.call(['wg', 'genkey']).stdout.strip()
            peer = multi.call(['wg', 'pubkey'], input=private+'\n').stdout.strip()
            psk = multi.call(['wg', 'genpsk']).stdout.strip()
            address = f'10.79.{team}.{device}'
            server += f'\n[Peer]\nPublicKey = {peer}\nPresharedKey = {psk}\nAllowedIPs = {address}/32\n'
            config = f'[Interface]\nPrivateKey = {private}\nAddress = {address}/32\nMTU = 1380\n\n[Peer]\nPublicKey = {public}\nPresharedKey = {psk}\nEndpoint = 4.187.169.60:51820\nAllowedIPs = 10.78.0.0/16\nPersistentKeepalive = 25\n'
            path = folder/f'SilverHill{contract(stage)["session_minutes"]}-Team{team:02}-Device{device}.conf'
            path.write_text(config)
            path.chmod(0o600)
        shutil.copyfile(stage/'participant-start.md', folder/'START_HERE.md')
        if (stage/'connection_check.py').is_file():
            shutil.copyfile(stage/'connection_check.py', folder/'check_connection.py')
        archive = root/f'Team{team:02}.zip'
        with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as output:
            for file in folder.iterdir():
                member = zipfile.ZipInfo(file.name)
                member.create_system = 3
                member.external_attr = 0o100600 << 16
                member.compress_type = zipfile.ZIP_DEFLATED
                output.writestr(member, file.read_bytes())
        archive.chmod(0o600)
    r.put(stage/'server.wg.conf', server, 0o600, key=True)
    # Participant credentials are separate for the disposable and retained runs.
    archive = stage/'participant-packs.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        for file in sorted(root.glob('Team??.zip')):
            tar.add(file, arcname=file.name)
    archive.chmod(0o600)


def public_vpn(r):
    multi.call(['/usr/sbin/modprobe', 'wireguard'])
    config = multi.read(r.stage/'gateway-plan.json')
    name = config['namespace']
    r.state['namespaces'][name] = None
    r.save()
    guard = r.m['network_guard'].Guard.load(multi.CORE/'network-state.json')
    r.m['participant_gateway'].Gateway(config, r.stage).start(r.policy, guard)
    r.state['namespaces'][name] = Path('/run/netns', name).stat().st_ino
    r.state['public_ports_opened'] = True
    r.save()
    for mode, arguments in (('host', []), ('vpn', ['--address', '10.78.0.254', '--port', '2222'])):
        words = ['/usr/bin/python3', '-I', '-B', r.stage/'core/access_relay.py', mode,
                 '--unix-path', r.stage/'relay.sock', '--seconds', '10800', '--max-connections', '64', *arguments]
        if mode == 'vpn':
            words = ['/usr/sbin/ip', 'netns', 'exec', name, *words]
        r.child(words, 'relay-'+mode, 'RELAY_READY')


def worker(stage):
    r = multi.Run(stage)
    try:
        multi.setup(r, platform_volumes=False)
        multi.install_ssh(r)
        packs(r)
        public_vpn(r)
        r.report.update(status='ready-for-participants', teams=list(range(1, 11)), devices_per_team=2,
            scoring_started=False, public_ports_opened=True, cloud_ingress_configured=False,
            source_mib=contract(stage)['source_mib'], data_mib=contract(stage)['data_mib'],
            team_storage_mib=multi.read(stage/'runtime-plan.json')['storage_allocation_mib'])
        multi.write(stage/'worker-report.json', r.report)
        while time.time() < contract(stage)['hard_deadline_unix']:
            if any(p.poll() is not None for p in r.children):
                raise ValueError('An owned access/control process exited; inspect logs')
            live_snapshot(stage)
            rows = sessions(stage)['sessions']
            if rows and contract(stage).get('capture_score_reports') is True:
                import rehearsal_score_report
                try:
                    result = rehearsal_score_report.record(stage, final=time.time() >= rows[-1]['end_unix'])
                    multi.write(stage/'scoreboard-export-status.json', result)
                except Exception as error:
                    # Preserve failure evidence and never treat an export failure as
                    # permission to discard the scoring database.
                    multi.write(stage/'scoreboard-export-status.json',
                        {'status': 'export-failed', 'error': type(error).__name__+': '+str(error)})
            if rows and (rows[-1].get('ended_early') or time.time() >= rows[-1]['end_unix']):
                r.report['status'] = 'session-finished'
                break
            time.sleep(30)
        if r.report['status'] != 'session-finished':
            r.report['status'] = 'rehearsal-expired'
    except BaseException as error:
        r.report.update(status='failed', failure=type(error).__name__+': '+str(error))
        if isinstance(error, subprocess.CalledProcessError):
            r.report['operation_stderr'] = (error.stderr or '')[-4000:]
        raise
    finally:
        multi.write(stage/'worker-report.json', r.report)
        for child in r.children:
            child.terminate()
        for child in r.children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)


def status(stage):
    state = multi.identity(stage)
    report = multi.read(stage/'report.json') if (stage/'report.json').exists() else \
        multi.read(stage/'worker-report.json') if (stage/'worker-report.json').exists() else {'status': state['phase']}
    result = dict(report)
    result['sessions'] = sessions(stage)['sessions']
    result['scoring_started'] = bool(result['sessions'])
    result['hard_expiry_utc'] = datetime.fromtimestamp(contract(stage)['hard_deadline_unix'], timezone.utc).isoformat()
    if result['sessions']:
        row, target = current(stage)
        if result.get('status') == 'ready-for-participants':
            result['status'] = 'session-'+row['phase'] if time.time() < row['end_unix'] else 'session-finishing'
        if (target/'runtime-state.json').exists():
            observed = runtime(stage, target, 'status', check=False, timeout=30)
            result['platform_status'] = json.loads(observed.stdout) if observed.returncode == 0 else {'error': observed.stderr[-800:]}
    return result


def cleanup(stage):
    state = multi.identity(stage)
    errors = []
    for row in sessions(stage)['sessions']:
        target = Path(row['stage'])
        try:
            if not target.exists():
                continue
            if (target/'runtime-state.json').exists():
                runtime(stage, target, 'stop', timeout=180)
                retire_timer(stage, target, row['deadline_unix'])
            runtime_module = load_event_runtime(target)
            runtime_module.Runtime(target, Path(state['compose'])).owned()
            platform(stage, target, 'down', '--timeout', '5')
        except BaseException as error:
            errors.append(type(error).__name__+': '+str(error))
    if errors:
        multi.write(stage/'report.json', {'status': 'failed-cleanup', 'cleanup_errors': errors, 'storage_retained': True})
        raise ValueError('Platform cleanup incomplete; preserve access/networking for inspection')
    multi.cleanup(stage)
    report = multi.read(stage/'report.json')
    if not report['cleanup_errors']:
        report['status'] = 'stopped-friends-rehearsal'
        if contract(stage)['purge_after_shutdown']:
            try:
                discard_disposable_data(stage)
                report.update(disposable_data_deleted=True, storage_retained=False,
                              status='finished-disposable-rehearsal')
            except BaseException as error:
                report['cleanup_errors'].append('Disposable data: '+type(error).__name__+': '+str(error))
                report['status'] = 'failed-cleanup'
        else:
            report.update(disposable_data_deleted=False, storage_retained=True,
                          status='finished-retained-rehearsal')
        multi.write(stage/'report.json', report)


def discard_disposable_data(stage):
    """Delete only this explicitly disposable run's verified, unused loop images."""
    c = contract(stage)
    if not c['purge_after_shutdown'] or c['session_minutes'] != 60:
        raise ValueError('Retained-session deletion is not authorized')
    if c.get('capture_score_reports') is True and sessions(stage)['sessions']:
        final = stage/'scoreboard-report'/'final.json'
        if not final.exists() or multi.read(final).get('final') is not True:
            raise ValueError('Final score export missing; preserve rehearsal database and team stores')
    modules = multi.modules(stage)
    storage = modules['storage']
    expected = multi.read(stage/'storage-plan.json')
    if expected['root'] != '/var/lib/silverhill-storage/friends-'+stage.name.rsplit('-', 1)[1] \
            or len(expected['volumes']) != 120:
        raise ValueError('Disposable storage root or volume count differs')
    store = storage.Store.load(Path(expected['root'])/'state.json')
    if store.plan != expected or any('-'+c['volume_namespace']+'-' not in r['name'] for r in expected['volumes']):
        raise ValueError('Disposable team storage identity differs')
    stores = [store]
    for row in sessions(stage)['sessions']:
        target = Path(row['stage'])
        if (target/'runtime-state.json').exists():
            stores.append(load_event_runtime(target).Runtime(target, Path(multi.identity(stage)['compose'])).store())
    # Verify all stores before deleting any data. Never select by unused/reclaimable status.
    for item in stores:
        item.no_containers()
        item.verify()
        root = item.root
        if set(p.name for p in root.iterdir()) != {'state.json', 'images', 'mounts'}:
            raise ValueError('Unexpected disposable storage root content')
        if {p.name for p in (root/'images').iterdir()} != {r['name']+'.img' for r in item.plan['volumes']} \
                or {p.name for p in (root/'mounts').iterdir()} != {r['name'] for r in item.plan['volumes']}:
            raise ValueError('Unexpected disposable image or mount content')
    multi.write(stage/'discard-storage-identities.json', [item.state for item in stores])
    for item in stores:
        item.detach()
        for row in item.plan['volumes']:
            item.volume(row)
            storage.command(storage.DOCKER+['volume', 'rm', row['name']])
            image, mount = item.paths(row)
            if storage.image_info(image, row) != item.state['uuids'][row['name']]:
                raise ValueError('Disposable image identity changed')
            image.unlink()
            mount.rmdir()
        (item.root/'state.json').unlink()
        (item.root/'images').rmdir()
        (item.root/'mounts').rmdir()
        item.root.rmdir()
    multi.write(stage/'discard-result.json', {'status': 'deleted-only-disposable-session-storage',
        'team_images': 120, 'platform_images': 2*len(sessions(stage)['sessions']),
        'other_silverhill_data_touched': False})


def start_applications(stage, opponents_only=False):
    with operation(stage):
        ready(stage)
        rows = sessions(stage)['sessions']
        if rows:
            row, target = current(stage)
            if time.time() >= row['end_unix'] or row['phase'] != 'running':
                raise ValueError('Only preparation or an active session can start applications')
        policy = multi.read(multi.CORE/'access-policy.json')
        modules = multi.modules(stage)
        modules['storage'].Store.load(Path(policy['storage_state'])).verify()
        names = []
        for team, services in policy['teams'].items():
            if opponents_only and team == '1':
                continue
            for slug in services:
                selected = modules['team_access'].target(policy, team, slug)
                info = json.loads(multi.docker('inspect', selected['container']).stdout)[0]
                modules['team_access'].validate_container(info, selected, policy, team, slug)
                names.append(selected['container'])
        multi.compose(stage, multi.identity(stage), 'up', '-d', '--no-deps', *names, timeout=240)
        return {'status': 'applications-started', 'count': len(names), 'opponents_only': opponents_only,
                'scoring_started': bool(rows)}


def metrics_summary(stage):
    path = stage/'metrics.jsonl'
    if not path.exists():
        return {'status': 'no-sample-yet', 'next': 'wait 30 seconds and run metrics again'}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    latest = rows[-1]
    cpu = [r['host_cpu_percent'] for r in rows if r.get('host_cpu_percent') is not None]
    def memory_mib(text):
        import re
        match = re.fullmatch(r'([0-9.]+)(B|kB|KiB|MB|MiB|GB|GiB)', text.strip())
        if not match:
            raise ValueError('Unknown Docker memory measurement unit')
        return float(match[1])*{'B': 1/1024**2, 'kB': 1000/1024**2, 'KiB': 1/1024,
            'MB': 1000**2/1024**2, 'MiB': 1, 'GB': 1000**3/1024**2, 'GiB': 1024}[match[2]]
    return {'samples': len(rows), 'latest_sample_unix': latest['sample_unix'],
        'host_cpu_latest_percent': latest['host_cpu_percent'],
        'host_cpu_sampled_peak_percent': max(cpu) if cpu else None,
        'host_memory_latest_used_mib': latest['host_memory_used_mib'],
        'host_memory_sampled_peak_used_mib': max(r['host_memory_used_mib'] for r in rows),
        'host_memory_available_mib': latest['host_memory_available_mib'],
        'running_container_count': len(latest['containers']),
        'container_memory_latest_mib': round(sum(memory_mib(r['MemUsage'].split('/')[0]) for r in latest['containers']), 2),
        'host_disk_free_gib': latest['host_disk_free_gib'], 'team_filesystems': latest['team_filesystems'],
        'scope': 'host CPU averaged between samples; memory snapshots; filesystem usage includes ext4 overhead'}


def health(stage):
    row, target = current(stage)
    code = "import json;from ctf_gameserver.web.scoring.models import GameControl,StatusCheck,Capture;"
    code += "c=GameControl.get_instance();q=StatusCheck.objects.filter(task__tick=c.current_tick);"
    code += "print(json.dumps(dict(tick=c.current_tick,expected_pairs=60,finished_checks=q.count(),ok=q.filter(status=0).count(),non_ok=q.exclude(status=0).count(),captures=Capture.objects.count())))"
    return json.loads(query(stage, target, code))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('worker', 'status', 'start', 'stop', 'resume', 'end', 'shutdown', 'cleanup', 'metrics', 'health', 'start-opponents', 'start-apps'))
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--minutes', type=int)
    args = parser.parse_args()
    stage = args.stage.resolve()
    multi.identity(stage)
    contract(stage)
    if args.action == 'worker':
        worker(stage)
    elif args.action == 'cleanup':
        cleanup(stage)
    elif args.action == 'shutdown':
        state = multi.identity(stage)
        multi.call(['systemctl', 'stop', state['unit']], timeout=600)
        print(json.dumps(status(stage), indent=2))
    else:
        result = {'status': status, 'start': lambda s: start(s, args.minutes),
                  'stop': stop, 'end': lambda s: stop(s, end=True), 'resume': resume,
                  'start-opponents': lambda s: start_applications(s, True), 'start-apps': start_applications,
                  'metrics': metrics_summary, 'health': health}[args.action](stage)
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
