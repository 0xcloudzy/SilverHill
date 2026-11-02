#!/usr/bin/python3
"""Two-phase, bounded host-reboot pilot. Uses only a fresh three-team fixture."""
import datetime
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import storage
import startup
import run_storage_pilot

HERE = Path(__file__).resolve().parent
ROOT = Path('/opt/silverhill-reboot-pilot')
STATE = Path('/var/lib/silverhill-reboot-pilot-20261102-1')
HOST = 'reboot-20261102-1'
DISK = Path(str(storage.BASE / HOST))
NETWORK = 'silverhill-reboot-pilot-game'
UNIT = 'silverhill-reboot-pilot.service'
GUARD = 'silverhill-reboot-deadline'
SYSTEMD = Path('/etc/systemd/system')
UNITS = [UNIT, GUARD+'.service', GUARD+'.timer']
NAMES = [f'silverhill-team{team:03}-probe' for team in (1,2,3)]
DOCKER = storage.DOCKER
IP_PREFIX='10.181'
SUBNET=IP_PREFIX+'.0.0/16'


def save(path, value, mode=0o600):
    with path.open('x', encoding='utf-8', newline='\n') as output:
        os.chmod(path, mode); output.write(value); output.flush(); os.fsync(output.fileno())


def poweroff_deadline():
    text = Path('/run/systemd/shutdown/scheduled').read_text()
    run_storage_pilot.shutdown_window(text, time.time())
    fields = dict(line.split('=',1) for line in text.splitlines() if '=' in line)
    return int(fields['USEC'])/1000000


def guard_units(deadline):
    timestamp = datetime.datetime.fromtimestamp(deadline, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    return {GUARD+'.service': '[Unit]\nDescription=SilverHill bounded reboot-test poweroff\n\n'
            '[Service]\nType=oneshot\nExecStart=/usr/bin/systemctl poweroff\n',
            GUARD+'.timer': '[Unit]\nDescription=SilverHill reboot-test absolute deadline\n\n'
            '[Timer]\nOnCalendar='+timestamp+'\nPersistent=true\nAccuracySec=1s\n'
            'Unit='+GUARD+'.service\n\n[Install]\nWantedBy=timers.target\n'}


def fixture():
    policy = json.loads((HERE/'access-policy.json').read_text())
    compose = json.loads((HERE/'compose.yaml').read_text())
    if set(policy['teams']) != {'1','2','3'} or len(compose['services']) != 3:
        raise ValueError('Expected only the frozen three-team fixture')
    policy.update(storage_required=True, storage_state=str(DISK/'state.json'), network=NETWORK)
    for team in ('1','2','3'):
        if set(policy['teams'][team]) != {'probe'}:
            raise ValueError('Unexpected fixture service')
        selected = policy['teams'][team]['probe']
        selected['game_address'] = f'{IP_PREFIX}.{team}.2'
        spec = compose['services'][selected['container']]
        spec['networks']['game']['ipv4_address'] = selected['game_address']
        spec['restart'] = 'no'
    compose['networks'] = {'game': {'external':True,'name':NETWORK}}
    compose['name'] = 'silverhill-reboot-pilot'
    return policy, compose, storage.make_plan(policy, HOST, 64, 64, 512)


def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def check_markers():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for team, name in enumerate(NAMES, 1):
        deadline = time.monotonic()+15
        while True:
            try:
                with opener.open(f'http://{IP_PREFIX}.{team}.2:8080/index.html', timeout=2) as response:
                    if response.read(1024).decode() != f'boot-source-team{team}\n':
                        raise ValueError('Source marker changed across startup')
                break
            except OSError:
                if time.monotonic() >= deadline: raise
                time.sleep(.5)
        result = storage.command(DOCKER+['exec','--user','1000:1000',name,'cat','/data/keep.txt'])
        if result.stdout != f'boot-data-team{team}\n':
            raise ValueError('Data marker changed across startup')


def publish(report, suffix):
    import pwd
    owner = pwd.getpwnam('ubuntu')
    path = Path(owner.pw_dir)/f'silverhill-reboot-pilot-20261102-1-{suffix}.json'
    payload=json.dumps(report,indent=2)+'\n'
    save(path, payload)
    os.chown(path, owner.pw_uid, owner.pw_gid)
    # Stream the exact file bytes before any final shutdown. A new SCP login can
    # be blocked by PAM nologin once an ordinary poweroff is less than five minutes away.
    print('SILVERHILL_REPORT_BEGIN',flush=True)
    print(payload,end='',flush=True)
    print('SILVERHILL_REPORT_END',flush=True)
    print('SILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(),flush=True)


def prepare(hooks=None):
    expires = poweroff_deadline()
    for path in [ROOT, STATE, DISK, *[SYSTEMD/name for name in UNITS]]:
        if path.exists() or path.is_symlink():
            raise ValueError('Refusing to overwrite a previous reboot fixture')
    manifest = json.loads((HERE/'manifest.json').read_text())
    for name, digest in manifest.items():
        path = HERE/name
        if Path(name).name != name or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Reboot bundle verification failed')
    policy, compose, plan = fixture()
    if 'runsc' not in json.loads(storage.command(DOCKER+['info','--format','{{json .Runtimes}}']).stdout):
        raise ValueError('Expected installed gVisor; no fallback/installation')
    for name in NAMES:
        if storage.command(DOCKER+['inspect',name],check=False).returncode == 0:
            raise ValueError('Fixture container already exists')
    if storage.command(DOCKER+['network','inspect',NETWORK],check=False).returncode == 0:
        raise ValueError('Fixture network already exists')
    STATE.mkdir(mode=0o700); ROOT.mkdir(mode=0o755)
    private = dict(initial_boot_id=boot_id(), expires_unix=expires,
        original_ids=storage.command(DOCKER+['ps','-q','--no-trunc']).stdout.split(), units={})
    report = dict(mode='host-reboot',status='preparing',checks=[],failures=[],cleanup_errors=[],
                  host_reboot_tested=False,allocation_mib=384,started_unix=time.time())
    save(STATE/'private.json',json.dumps(private))
    save(STATE/'report.json',json.dumps(report))
    # Guard is an absolute existing deadline, persisted in /etc so reboot cannot clear it.
    # Install it before preparing any test storage or requesting reboot.
    units = guard_units(expires)
    units[UNIT] = startup.unit_text(ROOT/'startup.py',ROOT,HOST)
    private['units'] = {name:hashlib.sha256(text.encode()).hexdigest() for name,text in units.items()}
    (STATE/'private.json').write_text(json.dumps(private)); (STATE/'private.json').chmod(0o600)
    for name,text in units.items(): save(SYSTEMD/name,text,0o644)
    storage.command(['systemd-analyze','verify',*[SYSTEMD/name for name in UNITS]])
    storage.command(['systemctl','daemon-reload'])
    storage.command(['systemctl','enable','--now',GUARD+'.timer'])
    storage.command(['systemctl','is-active',GUARD+'.timer'])
    next_run = storage.command(['systemctl','show',GUARD+'.timer','--property=NextElapseUSecRealtime','--value']).stdout
    expected_time = datetime.datetime.fromtimestamp(expires,datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    if expected_time not in next_run:
        raise ValueError('Persistent poweroff timer did not arm at the original deadline')
    report['checks'].append('absolute poweroff deadline persists across reboot')
    for name in ('startup.py','storage.py','team_access.py'):
        save(ROOT/name,(HERE/name).read_text(),0o755)
    for name, document in [('access-policy.json',policy),('compose.yaml',compose),('storage-plan.json',plan)]:
        save(ROOT/name,json.dumps(document,indent=2)+'\n')
    store = storage.provision(plan,384)
    for team in (1,2,3):
        selected = policy['teams'][str(team)]['probe']
        for key, filename, text in [('source_volume','index.html',f'boot-source-team{team}\n'),
                                    ('data_volume','keep.txt',f'boot-data-team{team}\n')]:
            path=DISK/'mounts'/selected[key]/filename;save(path,text,0o644);os.chown(path,1000,1000)
    extra=hooks.network_options if hooks else []
    storage.command(DOCKER+['network','create','--internal','--subnet',SUBNET,
                            '--label','silverhill.reboot='+store.state['id'],*extra,NETWORK])
    if hooks:
        hooks.after_network(private,report)
        (STATE/'private.json').write_text(json.dumps(private))
    storage.command(['systemctl','enable','--now',UNIT],timeout=150)
    storage.command(['systemctl','is-active',UNIT])
    check_markers(); report['checks'].append('storage-first service starts all three bounded gVisor fixtures with distinct source/data')
    report.update(status='ready-for-reboot',original_running_containers=len(private['original_ids']),
                  poweroff_deadline_unix=expires)
    (STATE/'report.json').write_text(json.dumps(report,indent=2));publish(report,'prepare')


def cleanup(private, report, hooks=None):
    # Before removing the reboot-persistent guard, require a nearer ordinary shutdown.
    scheduled = Path('/run/systemd/shutdown/scheduled')
    fields = dict(line.split('=',1) for line in scheduled.read_text().splitlines() if '=' in line)
    if fields.get('MODE') != 'poweroff' or int(fields.get('USEC','0'))/1000000 > private['expires_unix']:
        raise ValueError('Rearm an earlier ordinary poweroff before removing the persistent guard')
    for name, digest in private['units'].items():
        path = SYSTEMD/name; storage.trusted(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Unit changed; refusing to delete unidentified configuration')
    storage.command(['systemctl','disable','--now',UNIT],timeout=75)
    # Use the reviewed project's identity checks before deleting any fixture container.
    project = startup.Project(ROOT,storage,load_broker())
    for info in project.inspect().values():
        storage.command(DOCKER+['rm',info['Id']])
    store = storage.Store.load(DISK/'state.json')
    existing = json.loads(storage.command(DOCKER+['network','inspect',NETWORK]).stdout)[0]
    if (existing.get('Labels') or {}).get('silverhill.reboot') != store.state['id']:
        raise ValueError('Unexpected network ownership')
    if hooks:hooks.before_network_remove(private,report)
    storage.command(DOCKER+['network','rm',NETWORK])
    if hooks:hooks.after_network_remove(private,report)
    run_storage_pilot.clean_store(store,expected_root=DISK)
    storage.command(['systemctl','disable','--now',GUARD+'.timer'])
    stamp=Path('/var/lib/systemd/timers')/('stamp-'+GUARD+'.timer')
    if stamp.exists():
        storage.trusted(stamp);stamp.unlink()
    for name in UNITS: (SYSTEMD/name).unlink()
    storage.command(['systemctl','daemon-reload'])
    storage.trusted(ROOT,directory=True);shutil.rmtree(ROOT)
    report['checks'].append('owned startup/guard units, containers, network and disk images cleaned up')


def load_broker():
    import importlib.util
    path=ROOT/'team_access.py';storage.trusted(path)
    spec=importlib.util.spec_from_file_location('reboot_broker',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def verify(abort=False,hooks=None):
    storage.trusted(STATE,directory=True)
    private=json.loads((STATE/'private.json').read_text());report=json.loads((STATE/'report.json').read_text())
    try:
        if abort: raise RuntimeError('Reboot preparation aborted before verification')
        if boot_id()==private['initial_boot_id']:
            raise ValueError('Host boot ID did not change; refusing to count a non-reboot as a pass')
        report['host_reboot_tested']=True;report['checks'].append('real host boot ID changed')
        storage.command(['systemctl','is-active',GUARD+'.timer'])
        storage.command(['systemctl','is-active',UNIT])
        result=json.loads((ROOT/'startup-result.json').read_text())
        if result.get('boot_id') != boot_id() or result.get('status') != 'started' or result.get('containers') != 3:
            raise ValueError('No successful storage-first activation recorded in this boot')
        store=storage.Store.load(DISK/'state.json');store.verify();check_markers()
        report['checks'].append('boot-time storage attachment and automatic three-container startup succeeded')
        report['checks'].append('all three source/data markers retained through real host reboot')
        running=set(storage.command(DOCKER+['ps','-q','--no-trunc']).stdout.split())
        if not set(private['original_ids']) <= running:
            raise ValueError('An original development container has not recovered')
        report['original_running_containers_preserved']=True
        report['checks'].append('all original development containers running again after reboot')
        if hooks:
            hooks.verify(private,report)
            (STATE/'private.json').write_text(json.dumps(private))
        report['status']='passed'
    except Exception as error:
        report['status']='failed';report['failures'].append(f'{type(error).__name__}: {error}')
    finally:
        try: cleanup(private,report,hooks=hooks)
        except Exception as error:
            report['cleanup_errors'].append(str(error));report['status']='failed-cleanup'
        report['finished_unix']=time.time();(STATE/'report.json').write_text(json.dumps(report,indent=2))
        publish(report,'report')
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    if sys.platform!='linux' or os.geteuid()!=0: raise SystemExit('Linux root session required')
    if len(sys.argv)!=2 or sys.argv[1] not in ('prepare','verify','abort'): raise SystemExit('Use prepare|verify|abort')
    try:
        if sys.argv[1]=='prepare': prepare()
        else: raise SystemExit(verify(abort=sys.argv[1]=='abort'))
    except Exception as error:
        print(f'Reboot pilot refused/failed: {error}',file=sys.stderr);raise SystemExit(1)
