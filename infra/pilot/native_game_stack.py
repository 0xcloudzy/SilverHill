"""Bounded organizer-only native game wiring test; not a participant attack.

Fresh two-team SecretBin fixtures, real checker/controller/submission/scoreboard,
private-only web, internal bridges and disposable capped RAM volumes. No SSH,
VPN, cloud rules, original workloads, persistent pilot storage or images changed.
"""
import argparse
import contextlib
import hashlib
import io
import ipaddress
import json
import os
import platform
import re
import secrets
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

IMPORT = Path('/opt/silverhill-pilots/arm-game-20261108')
IMAGES = {
    'app': 'sha256:48cb03cbe419373d6035c8ad1c4631b971b1478515fe1fbc7c622dc534258f90',
    'postgres': 'sha256:5025eafe2dc42a558688b9abeed9beb8a66b373d7439f40cfa812bf14037149a',
    'nginx': 'sha256:ca1fa2353bc71f0a26fcd84a01385314fb5df4c61598bb57ccd577f7f2cbf460',
    'reset': 'sha256:099fa3f068e2e8fd6274c39ec2dc4db1f78851c7169a438d04a2f69525425ba0',
}
SERVICE = 'sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57'
RUNTIME = 'runsc'
SOURCE_SHA = 'e5b8315b60fc235782748ba0e581a1c31ea2549dbb2b8425ec42b6696be0ba1a'
LABEL = 'silverhill.native-game'
COMPOSE_FILE = 'tools/cli-plugins/docker-compose'
COMPOSE_SHA = 'd26373b19e89160546d15407516cc59f453030d9bc5b43ba7faf16f7b4980137'
PORT = 19094
SUBNETS = ('10.185.0.0/24', '10.186.0.0/16')
ROLES = {'db', 'init', 'web', 'proxy', 'participant-web', 'controller', 'submission',
         'checker', 'team1', 'team2', 'seed1', 'seed2', 'sender', 'reset-probe', 'keeper'}
VOLUMES = {'pgdata': 512, 'staticfiles': 128, 't1source': 64, 't1data': 64,
           't2source': 64, 't2data': 64}
FILES = {'native_game_stack.py', 'generate.py', 'roster.py', 'platform_images.py',
         'platform-images.json', 'challenge/checker.py', 'challenge/patched_server.py', COMPOSE_FILE,
         *('templates/' + name for name in ('event_settings.py', 'initialize.py',
           'nginx.conf', 'participant-nginx.conf', 'public-proxy.inc', 'checker.sudoers'))}
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
ENV = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
       'HOME': '/root', 'LANG': 'C.UTF-8'}
SUPERVISOR = 'import subprocess,sys;subprocess.run(sys.argv[1:],timeout=540,check=True)'


def trusted(path):
    for item in (path, *path.parents):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Untrusted root-owned pilot path')


def ordinary(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Expected one ordinary bundle file: ' + str(path))
    return info


def bundle(directory, expected):
    raw = (directory / 'manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Payload manifest checksum differs')
    document = json.loads(raw)
    if set(document) != {'schema', 'files'} or document['schema'] != 1 or set(document['files']) != FILES:
        raise ValueError('Unexpected payload files')
    result = {}
    for name, checksum in document['files'].items():
        path = directory / name
        maximum = 100 * 1024**2 if name == COMPOSE_FILE else 1024**2
        if path.resolve() != directory.resolve() / name or ordinary(path).st_size > maximum:
            raise ValueError('Linked/oversized payload file')
        value = path.read_bytes()
        if hashlib.sha256(value).hexdigest() != checksum:
            raise ValueError('Frozen payload changed: ' + name)
        if name == COMPOSE_FILE:
            verify_compose(value)
        result[name] = value
    return result


def verify_compose(raw):
    if hashlib.sha256(raw).hexdigest() != COMPOSE_SHA or raw[:6] != b'\x7fELF\x02\x01' \
            or raw[18:20] != b'\xb7\x00':
        raise ValueError('Require exact official Compose 2.40.3 Linux ARM64 binary')


def host_required(expected):
    if sys.platform != 'linux' or os.geteuid() != 0 or platform.machine() not in ('aarch64', 'arm64') \
            or socket.gethostname() != expected or expected != 'hack0n2025-vm':
        raise ValueError('Require the reviewed native ARM64 Linux sudo host')


def call(words, timeout=30, check=True, **kwargs):
    return subprocess.run(words, timeout=timeout, check=check, capture_output=True,
                          text=True, encoding='utf-8', env=ENV, **kwargs)


def docker(words, **kwargs):
    return call(DOCKER + list(words), **kwargs)


def inventory():
    return sorted(docker(['ps', '-a', '--no-trunc', '--format', '{{.ID}} {{.Names}} {{.State}}']).stdout.splitlines())


def overlaps(existing):
    for value in existing:
        address = ipaddress.ip_network(value, strict=False)
        if address.version == 4 and address.prefixlen and any(address.overlaps(ipaddress.ip_network(n)) for n in SUBNETS):
            raise ValueError('Pilot subnet overlaps an existing route/network')


def configure(generated, project, bundle_dir):
    """Narrow the diagnostic generator to fresh bounded, non-restarting fixtures."""
    config = json.loads(json.dumps(generated).replace('10.78.', '10.186.'))
    owner = {LABEL: project}
    for role, spec in config['services'].items():
        spec.update(restart='no', labels=owner, cpus=.5)
        spec.setdefault('pids_limit', 128)
        spec.pop('profiles', None)
        spec['mem_limit'] = '256m'
        spec['logging'] = {'driver': 'json-file', 'options': {'max-size': '1m', 'max-file': '1'}}
        # Trusted engine processes get independent in-container execution deadlines.
        if spec['image'] == IMAGES['app']:
            spec['command'] = ['python', '-I', '-B', '-c', SUPERVISOR] + spec['command']
        spec['tmpfs'] = ['/tmp:rw,size=16m,mode=1777,nosuid,nodev']
    services = config['services']
    services['db'].update(mem_limit='512m', cpus=.75,
        entrypoint=['/usr/bin/timeout', '-s', 'TERM', '-k', '15', '540', 'docker-entrypoint.sh'],
        command=['postgres', '-c', 'shared_buffers=64MB', '-c', 'max_connections=32',
                 '-c', 'max_wal_size=64MB', '-c', 'min_wal_size=32MB'])
    services['init'].update(mem_limit='512m')
    services['web']['command'] = [v.replace('--workers=2', '--workers=1') for v in services['web']['command']]
    del services['proxy']  # No host-published port or general-purpose HTTP proxy in this fixture.
    services['participant-web'].update(mem_limit='32m', pids_limit=32,
        entrypoint=['/usr/bin/timeout', '-s', 'TERM', '-k', '15', '540', 'nginx', '-g', 'daemon off;'],
        command=[],
        tmpfs=['/var/cache/nginx:rw,size=16m,mode=1777', '/var/run:rw,size=1m,mode=1777'])
    command = services['submission']['command']
    command[command.index('--teamregex') + 1] = r'^10\.186\.(1|2)\.254$'
    checker = services['checker']
    checker.update(mem_limit='512m', cpus=1, pids_limit=256)
    checker['volumes'].append((bundle_dir / 'challenge/checker.py').as_posix() + ':/challenge/checker.py:ro')
    checker['command'][-1] = checker['command'][-1].replace('--service practice-store', '--service secretbin').replace(
        '/opt/faust/examples/checker/example_checker.py', '/challenge/checker.py')
    for team in (1, 2):
        service = services[f'team{team}']
        service.update(image=SERVICE, runtime=RUNTIME, user='1000:1000', mem_limit='128m',
            cpus=.25, pids_limit=64, working_dir='/workspace',
            command=['python', '-I', '-B', '-c', SUPERVISOR, 'python', '-I', '-B', '/workspace/server.py'],
            volumes=[f't{team}source:/workspace', f't{team}data:/data'])
        service['healthcheck'] = dict(test=['CMD', 'python', '-I', '-B', '-c',
            "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2)"],
            interval='3s', timeout='4s', retries=20)
    config['networks'] = {name: dict(internal=True, labels=owner,
        ipam={'config': [{'subnet': subnet}]}) for name, subnet in zip(('backend', 'game'), SUBNETS)}
    config['volumes'] = {name: dict(labels=owner, driver='local', driver_opts={
        'type': 'tmpfs', 'device': 'tmpfs',
        'o': f'size={size}m,mode=1777,nosuid,nodev'}) for name, size in VOLUMES.items()}
    return config


def owned(info, kind, project):
    if not re.fullmatch(r'silverhill-rehearsal-native-[0-9a-f]{12}', project):
        raise ValueError('Invalid fixture identity')
    labels = (info.get('Config') or {}).get('Labels') if kind == 'container' else info.get('Labels')
    if (labels or {}).get(LABEL) != project:
        raise ValueError('Fixture ownership label differs')
    name = info['Name'].lstrip('/')
    if kind == 'container':
        role = (labels or {}).get('com.docker.compose.service')
        valid = (role in ROLES and (labels or {}).get('com.docker.compose.project') == project
                 and name.startswith(project + '-')) or name in {project + '-' + r for r in ROLES}
    else:
        valid = name in {project + '_' + n for n in (VOLUMES if kind == 'volume' else ('backend', 'game'))}
    if not valid:
        raise ValueError('Unexpected fixture name/role; preserve for review')
    return info['Id'] if kind == 'container' else name


def cleanup(project, originals):
    errors = []
    for kind in ('container', 'network', 'volume'):
        try:
            listing = ['ps', '-aq', '--filter', 'label=' + LABEL + '=' + project] if kind == 'container' else [kind, 'ls', '-q', '--filter', 'label=' + LABEL + '=' + project]
            for identity in docker(listing).stdout.split():
                row = json.loads(docker([kind, 'inspect', identity]).stdout)[0]
                target = owned(row, kind, project)
                if kind == 'container' and any(entry.split()[0] == target for entry in originals):
                    raise ValueError('Refusing original container cleanup')
                args = ['rm', '-f', '-v', target] if kind == 'container' else [kind, 'rm', target]
                docker(args, timeout=30)
            if docker(listing).stdout.strip():
                raise ValueError('Owned fixtures remain after cleanup')
        except Exception as error:
            errors.append(kind + ': ' + type(error).__name__ + ': ' + str(error))
    try:
        if inventory() != originals:
            errors.append('Original container inventory/states differ')
    except Exception as error:
        errors.append('Inventory verification failed: ' + str(error))
    return errors


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    path.chmod(0o600)


class Pilot:
    def __init__(self, stage, project, config):
        self.stage, self.project, self.work = stage, project, stage / project
        self.bundle = stage / 'bundle'
        self.deadline = time.monotonic() + 450
        self.dc = DOCKER + ['compose', '--project-directory', str(self.work), '-f', str(self.work / 'compose.yaml')]
        self.config = config
        self.report = dict(status='running', checks=[], failures=[], cleanup_errors=[],
            scope='organizer-only native game wiring; diagnostic engine-issued flag, not a participant solve',
            external_participant_tested=False, production_network_guard_tested=False,
            persistent_storage_tested=False, fixture_ram_volume_limit_mib=sum(VOLUMES.values()))

    def compose(self, *words, timeout=45, **kwargs):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Pilot operation deadline reached')
        return call(self.dc + list(words), timeout=min(timeout, remaining), **kwargs).stdout

    def passed(self, value):
        self.report['checks'].append(value)
        write_json(self.stage / 'report.json', self.report)
        print('PASS: ' + value, flush=True)

    def web(self, code):
        # -I intentionally ignores PYTHONPATH; explicitly add only the read-only config mount.
        return self.compose('exec', '-T', 'web', 'python', '-I', '-B', '-c',
                            "import sys;sys.path.insert(0,'/demo');" + code)

    def verify_services(self):
        for role in ('team1', 'team2'):
            identity = self.compose('ps', '-q', role).strip()
            row = json.loads(docker(['inspect', identity]).stdout)[0]
            owned(row, 'container', self.project)
            host, profile = row['HostConfig'], row['Config']
            team = role[-1]
            expected = {self.project + f'_t{team}source': '/workspace',
                        self.project + f'_t{team}data': '/data'}
            actual = {m['Name']: m['Destination'] for m in row['Mounts'] if m['Type'] == 'volume'}
            if row['Image'] != SERVICE or host['Runtime'] != RUNTIME or profile['User'] != '1000:1000' \
                    or not host['ReadonlyRootfs'] or host['Privileged'] or host['Memory'] != 128 * 1024**2 \
                    or host['NanoCpus'] != 250000000 or host['PidsLimit'] != 64 \
                    or actual != expected or any(m['Type'] == 'bind' for m in row['Mounts']):
                raise ValueError('Application isolation/resource/mount profile differs')
        for name, size in VOLUMES.items():
            row = json.loads(docker(['volume', 'inspect', self.project + '_' + name]).stdout)[0]
            owned(row, 'volume', self.project)
            if row['Driver'] != 'local' or row['Options'] != self.config['volumes'][name]['driver_opts']:
                raise ValueError('Temporary volume RAM cap differs')
        for name in ('backend', 'game'):
            row = json.loads(docker(['network', 'inspect', self.project + '_' + name]).stdout)[0]
            owned(row, 'network', self.project)
            if not row['Internal']:
                raise ValueError('Fixture bridge is not internal')

    def sample(self):
        names = [self.project + '-team1-1', self.project + '-team2-1']
        value = docker(['stats', '--no-stream', '--format', '{{.Name}} {{.MemUsage}} {{.CPUPerc}} {{.PIDs}}', *names]).stdout
        self.report.setdefault('resource_samples_not_peaks', []).append(value.strip().splitlines())

    def snapshot(self):
        return json.loads(self.web("import django,json;django.setup();from ctf_gameserver.web.scoring.models import *;c=GameControl.get_instance();print(json.dumps(dict(tick=c.current_tick,checks=list(StatusCheck.objects.values('task__tick','task__team__net_number','status')),captures=Capture.objects.count(),scores=list(ScoreBoard.objects.filter(flagstore__isnull=True).values('team__net_number','attack','defense','sla','total')))))"))

    def wait(self, predicate, seconds):
        end = min(self.deadline, time.monotonic() + seconds)
        while True:
            current = self.snapshot()
            self.report['last_observation'] = current
            if predicate(current):
                return current
            if time.monotonic() >= end:
                raise TimeoutError('Expected real engine/checker result not observed')
            time.sleep(2)

    def participant_json(self, path):
        if path not in ('scoreboard', 'teams'):
            raise ValueError('Unexpected participant diagnostic endpoint')
        end = min(self.deadline, time.monotonic() + 15)
        while True:
            try:
                # Exercise actual participant Nginx routing/HTTP, not a synthesized DB response.
                return json.loads(self.web("import urllib.request;c=urllib.request.build_opener(urllib.request.ProxyHandler({}));r=c.open(" + repr('http://participant-web:8080/competition/' + path + '.json') + ",timeout=3);raw=r.read(131073);assert len(raw)<=131072;print(raw.decode())"))
            except subprocess.CalledProcessError:
                if time.monotonic() >= end:
                    raise
                time.sleep(.5)

    def public_board(self):
        return self.participant_json('scoreboard')

    def seed(self, team):
        volume = self.project + f'_t{team}source'
        code = "import hashlib,pathlib;source=pathlib.Path('/workspace/server.py').read_bytes();assert hashlib.sha256(source).hexdigest()==" + repr(SOURCE_SHA) + ";p=pathlib.Path('/target/server.py');assert not p.exists();p.write_bytes(source);p.chmod(0o644)"
        # Separate one-shot containers use the same native service profile; no app data is mounted.
        docker(['run', '--rm', '--name', self.project + f'-seed{team}', '--label', LABEL + '=' + self.project,
            '--pull', 'never', '--runtime', RUNTIME, '--network', 'none', '--user', '1000:1000',
            '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
            '--memory', '128m', '--cpus', '.25', '--pids-limit', '64',
            '--mount', f'type=volume,src={volume},dst=/target', SERVICE, 'python', '-I', '-B', '-c', code], timeout=40)

    def run(self):
        # A non-networked keeper retains each tmpfs mount across application restart.
        # Without it, Docker can unmount an unused RAM volume and lose its contents.
        mounts = []
        for name, spec in self.config['volumes'].items():
            docker(['volume', 'create', '--label', LABEL + '=' + self.project,
                '--label', 'com.docker.compose.project=' + self.project,
                '--label', 'com.docker.compose.volume=' + name, '--driver', 'local',
                '--opt', 'type=tmpfs', '--opt', 'device=tmpfs', '--opt', 'o=' + spec['driver_opts']['o'],
                self.project + '_' + name])
            mounts += ['--mount', f'type=volume,src={self.project}_{name},dst=/hold/{name}']
        docker(['run', '-d', '--name', self.project + '-keeper', '--label', LABEL + '=' + self.project,
            '--pull', 'never', '--runtime', RUNTIME, '--network', 'none', '--user', '1000:1000',
            '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
            '--memory', '128m', '--cpus', '.1', '--pids-limit', '64', *mounts,
            SERVICE, 'python', '-I', '-B', '-c', 'import time;time.sleep(540)'])
        self.compose('up', '-d', '--wait', 'db', timeout=70)
        self.compose('run', '--rm', '-T', 'init', timeout=80)
        for team in (1, 2):
            self.seed(team)
        self.compose('up', '-d', '--wait', 'web', 'participant-web', 'team1', 'team2', timeout=90)
        self.verify_services()
        self.report['scoreboard_before'] = self.public_board()
        self.passed('native database, web/participant scoreboard and two bounded non-root runsc services initialize')
        # Execute the imported root-default reset image only as a no-mount identity/deadline probe.
        docker(['run', '--rm', '--name', self.project + '-reset-probe', '--label', LABEL + '=' + self.project,
            '--pull', 'never', '--runtime', RUNTIME, '--network', 'none', '--read-only', '--cap-drop', 'ALL',
            '--security-opt', 'no-new-privileges:true', '--memory', '128m', '--cpus', '.25', '--pids-limit', '64',
            IMAGES['reset'], 'python', '-I', '-B', '-c', 'import os;assert os.getuid()==0;print("root-helper-ok")'], timeout=40)
        self.passed('imported native root-default reset supervisor executes without host/source/data mounts')
        self.web("import django;django.setup();from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl,CheckerTask;c=GameControl.get_instance();assert c.current_tick==-1 and not CheckerTask.objects.exists() and c.start is None;c.start=timezone.now()+timedelta(seconds=5);c.end=c.start+timedelta(seconds=240);c.valid_ticks=5;c.cancel_checks=False;c.save()")
        self.compose('up', '-d', '--wait', 'controller', 'submission', 'checker', timeout=75)
        self.wait(lambda s: {r['task__team__net_number'] for r in s['checks'] if r['task__tick'] == 0 and r['status'] == 0} == {1, 2}, 85)
        self.passed('real native controller and SecretBin checker place engine flags and both teams pass')
        self.sample()
        params = json.loads(self.web("import django,json;django.setup();from ctf_gameserver.web.scoring.models import *;c=GameControl.get_instance();f=Flag.objects.get(task__team__net_number=2,task__tick=0);print(json.dumps(dict(start=c.start.isoformat(),duration=c.tick_duration,valid=c.valid_ticks,tick=f.task.tick,flag_id=f.pk,public_id=f.flagid,team=2,prefix=c.flag_prefix)))"))
        signer = "import os,base64,json,datetime;from ctf_gameserver.lib.flag import generate;p=json.loads(" + repr(json.dumps(params)) + ");expiry=datetime.datetime.fromisoformat(p['start'])+datetime.timedelta(seconds=(p['valid']+p['tick'])*p['duration']);print(generate(expiry,p['flag_id'],p['team'],base64.b64decode(os.environ['CTF_FLAGSECRET']),p['prefix']))"
        flag = self.compose('exec', '-T', 'submission', 'python', '-I', '-B', '-c', signer).strip()
        sender = """import sys,socket,json
p=sys.stdin.buffer.read().strip()
with socket.create_connection(('10.186.0.10',6666),3) as s:
 s.settimeout(3)
 def read(marker):
  out=bytearray()
  while not out.endswith(marker):
   chunk=s.recv(1)
   if not chunk:raise EOFError('Submission closed')
   out.extend(chunk)
   if len(out)>4096:raise ValueError('Submission response bound')
  return bytes(out)
 read(b'\\n\\n');s.sendall(p+b'\\n');reply=read(b'\\n')
 print(json.dumps({'code':reply[len(p)+1:].split(b' ',1)[0].strip().decode()}))
"""
        submitted = json.loads(docker(['run', '--rm', '-i', '--name', self.project + '-sender',
            '--label', LABEL + '=' + self.project, '--pull', 'never', '--network', self.project + '_game',
            '--ip', '10.186.1.254', '--memory', '128m', '--cpus', '.25', '--pids-limit', '32',
            '--user', '1000:1000', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
            IMAGES['app'], 'python', '-I', '-B', '-c', sender], input=flag + '\n').stdout)
        if submitted != {'code': 'OK'}:
            raise ValueError('Diagnostic submission was not accepted')
        self.report['submission_code'] = 'OK'
        self.wait(lambda s: s['captures'] == 1 and any(r['team__net_number'] == 1 and r['attack'] > 0 for r in s['scores']), 85)
        board = self.public_board()
        if not any(row['name'] == 'Rehearsal01' and row['offense'] > 0 for row in board['teams']):
            raise ValueError('Public scoreboard has no attack increase')
        self.report['scoreboard_after'] = board
        self.passed('diagnostic engine flag accepted from team1 identity; capture and public leaderboard offense increase')
        self.wait(lambda s: s['tick'] >= 1, 75)
        published = self.participant_json('teams')
        if published['teams'] != [1, 2] or params['public_id'] not in [value for values in published['flag_ids']['SecretBin']['2'].values() for value in values]:
            raise ValueError('Real opponent flag ID not published by participant HTTP endpoint')
        self.passed('participant HTTP team feed publishes the completed-round opponent flag ID')
        patched = (self.bundle / 'challenge/patched_server.py').read_text(encoding='utf-8')
        self.compose('exec', '-T', 'team2', 'python', '-I', '-B', '-c',
            'import sys;from pathlib import Path;Path("/workspace/server.py").write_text(sys.stdin.read())', input=patched)
        self.compose('restart', '--timeout', '3', 'team2')
        patch_tick = self.snapshot()['tick']
        self.report['patch_tick'] = patch_tick
        self.report['final_state'] = self.wait(lambda s: {r['task__team__net_number'] for r in s['checks'] if r['task__tick'] > patch_tick and r['status'] == 0} == {1, 2}, 90)
        self.passed('later complete legitimate/history checks pass after defensive patch and restart')
        self.sample()
        self.report['status'] = 'passed-native-game-wiring'


def preflight():
    trusted(IMPORT)
    for name in ('platform-lock.json', 'image-import-report.json'):
        trusted(IMPORT / name)
        ordinary(IMPORT / name)
    lock = json.loads((IMPORT / 'platform-lock.json').read_text())
    if lock != {'schema_version': 1, 'architecture': 'arm64', 'images': IMAGES}:
        raise ValueError('Imported native platform lock differs')
    report = json.loads((IMPORT / 'image-import-report.json').read_text())
    if report.get('status') != 'passed-native-image-import' or report.get('platform_lock') != lock:
        raise ValueError('Require the accepted native import report')
    originals = inventory()
    if len(originals) != 46 or docker(['ps', '-q']).stdout.strip():
        raise ValueError('Require 46 stopped originals and no active fixture')
    info = json.loads(docker(['info', '--format', '{{json .}}']).stdout)
    if info['OSType'] != 'linux' or info['Architecture'] not in ('aarch64', 'arm64') or 'runsc' not in info['Runtimes']:
        raise ValueError('Require native ARM Linux Docker and registered runsc')
    if not hasattr(os, 'pidfd_open') or not hasattr(signal, 'pidfd_send_signal'):
        raise ValueError('Kernel-referenced process signalling is required for the independent cleanup')
    if shutil.disk_usage(info['DockerRootDir']).free < max(2 * 1024**3, shutil.disk_usage(info['DockerRootDir']).total // 10) + 256 * 1024**2:
        raise ValueError('Insufficient host reserve for bounded writable layers/logs')
    available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))) * 1024
    if available < 4 * 1024**3:
        raise ValueError('Require at least 4 GiB available RAM before this small fixture')
    networks = docker(['network', 'ls', '-q']).stdout.split()
    if networks:
        rows = json.loads(docker(['network', 'inspect', *networks]).stdout)
        overlaps([c['Subnet'] for row in rows for c in (row.get('IPAM', {}).get('Config') or []) if c.get('Subnet')])
    routes = json.loads(call(['/usr/sbin/ip', '-j', '-4', 'route', 'show', 'table', 'all']).stdout)
    overlaps(row['dst'] for row in routes if row.get('dst') and row['dst'] != 'default')
    return lock, originals


def stop_owner(state):
    """Signal only the recorded process, retaining a kernel reference against PID reuse."""
    descriptor = None
    try:
        pid = state['pid']
        if type(pid) is not int or pid <= 1:
            raise ValueError('Invalid owner process')
        descriptor = os.pidfd_open(pid)
        current = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[19]
        if current != state['start_ticks']:
            return False
        signal.pidfd_send_signal(descriptor, signal.SIGTERM)
        return True
    except (ProcessLookupError, FileNotFoundError):
        return False
    finally:
        if descriptor is not None:
            os.close(descriptor)


def emergency(stage):
    trusted(stage)
    if stage.parent != IMPORT or not re.fullmatch(r'rehearsal-[0-9a-f]{12}', stage.name):
        raise ValueError('Unexpected recovery stage')
    trusted(stage / 'fixture-state.json')
    ordinary(stage / 'fixture-state.json')
    state = json.loads((stage / 'fixture-state.json').read_text())
    expected_project = 'silverhill-rehearsal-native-' + stage.name.removeprefix('rehearsal-')
    if set(state) != {'project', 'originals', 'pid', 'start_ticks'} or state['project'] != expected_project \
            or not isinstance(state['originals'], list) or len(state['originals']) != 46:
        raise ValueError('Recovery ownership state differs; no process signalled')
    # Stop only the recorded organizer pilot process, checking its kernel start identity.
    if stop_owner(state):
        time.sleep(3)
    errors = cleanup(state['project'], state['originals'])
    write_json(stage / 'watchdog-report.json', dict(status='watchdog-cleanup', cleanup_errors=errors))
    return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--manifest-sha')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--cleanup-stage', type=Path)
    args = parser.parse_args()
    host_required(args.expected_host)
    if args.cleanup_stage:
        return emergency(args.cleanup_stage)
    files = bundle(args.bundle, args.manifest_sha)
    lock, originals = preflight()
    old_images = set(docker(['image', 'ls', '--no-trunc', '--format', '{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
    metadata = json.loads(files['platform-images.json'])
    for role, identity in IMAGES.items():
        loaded = json.loads(docker(['image', 'inspect', identity]).stdout)[0]
        if loaded['Id'] != identity or loaded['Os'] != 'linux' or loaded['Architecture'] != 'arm64' \
                or loaded['RootFS']['Layers'] != metadata['roles'][role]['rootfs_diff_ids']:
            raise ValueError('Imported role content/platform differs')
    service = json.loads(docker(['image', 'inspect', SERVICE]).stdout)[0]
    if service['Id'] != SERVICE or service['Architecture'] != 'arm64' or service['Config']['User'] != '1000:1000':
        raise ValueError('Frozen native SecretBin image differs')
    print('Preflight passed: accepted native images, 46 stopped originals, RAM/disk reserve and fresh private subnets.', flush=True)
    if not args.apply:
        return 0
    token = secrets.token_hex(6)
    stage = IMPORT / ('rehearsal-' + token)
    stage.mkdir(mode=0o700)
    root_bundle = stage / 'bundle'
    for name, raw in files.items():
        path = root_bundle / name
        path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(0o755 if name in ('challenge/checker.py', COMPOSE_FILE) else 0o644)
    # An explicit, per-fixture CLI configuration selects only the verified bundled tool.
    # No global installation, package update, daemon restart or legacy-tool fallback.
    DOCKER.extend(['--config', str(root_bundle / 'tools')])
    write_json(stage / 'report.json', dict(status='tool-check-started', containers_started=False))
    print('Private report: ' + str(stage / 'report.json'), flush=True)
    version = docker(['compose', 'version', '--short']).stdout.strip()
    if version != '2.40.3':
        raise ValueError('Bundled Compose version differs')
    # Execute reviewed bytes, not re-open user-writable Python imports after verification.
    for name in ('roster', 'platform_images', 'generate'):
        module = types.ModuleType(name)
        module.__file__ = str(root_bundle / (name + '.py'))
        sys.modules[name] = module
        exec(compile(files[name + '.py'], module.__file__, 'exec'), module.__dict__)
    generate = sys.modules['generate']
    project = 'silverhill-rehearsal-native-' + token
    work = stage / project
    # Use only the verified frozen helper code; no packages are installed on the host.
    with contextlib.redirect_stdout(io.StringIO()):
        generate.generate(work, 2, PORT, lock)
    config = configure(json.loads((work / 'compose.yaml').read_text()), project, root_bundle)
    (work / 'compose.yaml').write_text(json.dumps(config, indent=2), encoding='utf-8')
    path = work / 'config/manifest.json'
    value = json.loads(path.read_text()); value['tick_seconds'] = 60; write_json(path, value)
    path.chmod(0o644)
    path = work / 'config/initialize.py'
    path.write_text(path.read_text().replace("slug='practice-store'", "slug='secretbin'").replace(
        "'name': 'Practice Store'", "'name': 'SecretBin'").replace("'margin': 30", "'margin': 10"), encoding='utf-8')
    state = dict(project=project, originals=originals, pid=os.getpid(),
                 start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19])
    write_json(stage / 'fixture-state.json', state)
    unit = 'silverhill-native-game-' + token
    pilot = Pilot(stage, project, config)
    pilot.report['bundled_compose_version'] = version
    write_json(stage / 'report.json', pilot.report)
    print('Private report: ' + str(stage / 'report.json'), flush=True)
    def interrupted(signum, frame):
        raise InterruptedError('Native game pilot interrupted; cleanup required')
    try:
        call(['/usr/bin/systemd-run', '--unit=' + unit, '--on-active=600s', '--timer-property=AccuracySec=1s',
            '--property=TimeoutStartSec=120s', '--collect', '/usr/bin/python3', '-I', '-B',
            str(root_bundle / 'native_game_stack.py'), '--expected-host', args.expected_host,
            '--cleanup-stage', str(stage)])
        call(['/usr/bin/systemctl', 'is-active', unit + '.timer'])
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
            signal.signal(sig, interrupted)
        signal.alarm(480)
        pilot.run()
    except BaseException as error:
        pilot.report['status'] = 'failed-native-game-wiring'
        pilot.report['failures'].append(type(error).__name__ + ': ' + str(error))
        if isinstance(error, subprocess.CalledProcessError):
            # Keep potentially sensitive diagnostics in the root-only report, not terminal output.
            pilot.report['operation_stderr'] = (error.stderr or '')[-4000:]
        for role in ('db', 'web', 'proxy', 'participant-web', 'controller', 'checker'):
            try:
                pilot.report[role + '_diagnostic'] = call(pilot.dc + ['logs', '--tail', '20', role], check=False).stdout[-4000:]
            except Exception:
                pilot.report[role + '_diagnostic'] = 'diagnostics unavailable'
    finally:
        signal.alarm(0)
        errors = cleanup(project, originals)
        pilot.report['cleanup_errors'] = errors
        if not errors:
            result = call(['/usr/bin/systemctl', 'stop', unit + '.timer'], check=False)
            if result.returncode:
                pilot.report['cleanup_errors'].append('Independent timer stop failed; inspect it')
        try:
            pilot.report['original_inventory_preserved'] = inventory() == originals
            pilot.report['zero_running_containers'] = not bool(docker(['ps', '-q']).stdout.strip())
            images = set(docker(['image', 'ls', '--no-trunc', '--format', '{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
            pilot.report['original_images_preserved'] = old_images <= images
            if not all(pilot.report[key] for key in ('original_inventory_preserved', 'zero_running_containers', 'original_images_preserved')):
                raise ValueError('Final inventory/running/image verification differs')
        except Exception as error:
            pilot.report['cleanup_errors'].append(str(error))
        if pilot.report['cleanup_errors']:
            pilot.report['status'] = 'failed-cleanup'
        write_json(stage / 'report.json', pilot.report)
    public = {key: value for key, value in pilot.report.items() if key not in {'operation_stderr', 'last_observation', 'final_state', 'scoreboard_before', 'scoreboard_after'} and not key.endswith('_diagnostic')}
    print(json.dumps(public, indent=2)); print('Report: ' + str(stage / 'report.json'))
    return 0 if pilot.report['status'] == 'passed-native-game-wiring' else 1


if __name__ == '__main__':
    os.umask(0o077)
    sys.dont_write_bytecode = True
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + type(error).__name__ + ': ' + str(error), file=sys.stderr)
        raise SystemExit(1)
