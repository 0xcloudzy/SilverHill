#!/usr/bin/python3
"""Prepare/run a fixed four-case reset-helper PID-limit experiment. No participant accounts.

--prepare is local/file-only. --run requires Linux/root and a shutdown timer.
No packages, Docker configuration, original containers or production limits change.
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

NAME = 'silverhill-reset-startup-20261102-1'
IMAGE = 'sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
HELPER_HASH = 'fc3ea24b28befa5e6a41fddcd5a5319f5354d29db6aa6e9d0f5fd45f6a04012c'
STATE = Path('/var/lib')/NAME
CASES = (32, 64, 64, 32)
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']


def run(args, *, check=True, timeout=20):
    return subprocess.run([str(x) for x in args], capture_output=True, text=True,
                          timeout=timeout, check=check)


def excerpt(text, limit=16384):
    return text if len(text) <= limit else text[:limit//2]+'\n[omitted]\n'+text[-limit//2:]


def read_cgroup(container_id):
    """Best effort only: a failed sandbox's cgroup may disappear before sampling."""
    if not re.fullmatch('[0-9a-f]{64}', container_id):
        raise ValueError('Invalid container ID')
    root = Path('/sys/fs/cgroup')
    paths = [root/'system.slice'/f'docker-{container_id}.scope', root/'docker'/container_id]
    for path in paths:
        if not path.is_dir():
            continue
        sample = {}
        for name in ['pids.current', 'pids.peak', 'pids.max', 'pids.events',
                     'memory.current', 'memory.peak', 'memory.events']:
            try:
                sample[name] = (path/name).read_text()[:2048].strip()
            except OSError:
                pass
        return sample
    return {}


def merge_samples(summary, sample):
    # Keep maximum counters too; a final zero must not overwrite evidence of pressure.
    for key, value in sample.items():
        if key.endswith('.events'):
            old = dict(line.split() for line in summary.get(key, '').splitlines())
            new = dict(line.split() for line in value.splitlines())
            for event, count in new.items():
                old[event] = str(max(int(old.get(event, '0')), int(count)))
            summary[key] = '\n'.join(f'{event} {count}' for event,count in sorted(old.items()))
        elif value.isdigit():
            summary[key] = str(max(int(summary.get(key, '0')), int(value)))
        else:
            summary[key] = value


def summarize(cases):
    def passed(case):
        return case.get('start_exit') == 0 and case.get('source_restored') is True \
            and case.get('unmounted_data_preserved') is True
    low = [case for case in cases if case['pids_limit'] == 32]
    high = [case for case in cases if case['pids_limit'] == 64]
    if len(low) != 2 or len(high) != 2:
        return 'incomplete experiment; no conclusion'
    if all(not passed(case) for case in low) and all(passed(case) for case in high):
        return '32 failed twice and 64 passed twice; supports PID-limit hypothesis; full access/reset validation still required'
    if all(passed(case) for case in cases):
        return 'failure not reproduced; original reset issue remains unexplained'
    return 'mixed results; no confirmed cause or fix'


def prepare():
    here = Path(__file__).resolve().parent
    helper = here.parent/'reset_source.py'
    content = helper.read_text(encoding='utf-8-sig').replace('\r\n', '\n').encode()
    if hashlib.sha256(content).hexdigest() != HELPER_HASH:
        raise RuntimeError('Probe requires the unchanged original helper')
    output = here/(NAME+'.tar.gz')
    if output.exists():
        raise FileExistsError('Preserve the existing prepared experiment')
    files = {'probe_reset_startup.py': Path(__file__).read_text().replace('\r\n', '\n').encode(),
             'reset_source.py': content}
    files['manifest.json'] = (json.dumps({key: hashlib.sha256(value).hexdigest()
                                       for key,value in files.items()}, indent=2)+'\n').encode()
    with tarfile.open(output, 'w:gz', format=tarfile.USTAR_FORMAT) as archive:
        for filename,data in files.items():
            entry = tarfile.TarInfo(NAME+'/'+filename)
            entry.mode = 0o644
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    print(json.dumps({'bundle': str(output), 'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                      'cloud_started': False}))


def experiment():
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise RuntimeError('Linux/root only; run manually on the existing development instance')
    if not Path('/run/systemd/shutdown/scheduled').is_file():
        raise RuntimeError('Schedule shutdown first; do not extend an existing deadline')
    if STATE.exists() or STATE.is_symlink():
        raise RuntimeError('Fresh state required; preserve all prior experiments')
    here = Path(__file__).resolve().parent
    manifest = json.loads((here/'manifest.json').read_text())
    for filename,digest in manifest.items():
        if Path(filename).name != filename or hashlib.sha256((here/filename).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Bundle checksum mismatch')
    if hashlib.sha256((here/'reset_source.py').read_bytes()).hexdigest() != HELPER_HASH:
        raise RuntimeError('Original reset helper changed')
    if not shutil.which('runsc') or 'runsc' not in json.loads(run(DOCKER+['info', '--format', '{{json .Runtimes}}']).stdout):
        raise RuntimeError('Existing gVisor runtime required; no installation/reconfiguration allowed')
    run(DOCKER+['image', 'inspect', IMAGE])
    volume = NAME+'-source'
    names = [f'{NAME}-{index}-p{limit}' for index,limit in enumerate(CASES,1)]
    for name in names:
        if run(DOCKER+['inspect', name], check=False).returncode == 0:
            raise RuntimeError('Experiment container already exists')
    if run(DOCKER+['volume', 'inspect', volume], check=False).returncode == 0:
        raise RuntimeError('Experiment volume already exists')
    original = set(run(DOCKER+['ps', '-q', '--no-trunc']).stdout.split())
    STATE.mkdir(mode=0o700)
    report = {'status': 'running', 'cases': [], 'cleanup_errors': [],
              'original_running_count': len(original), 'runsc_version': run(['runsc','--version']).stdout.strip(),
              'helper_sha256': HELPER_HASH, 'started_unix': time.time(),
              'scope': 'synthetic reset helper startup only; no production limits changed'}
    mounted = volume_created = False
    owned = []
    try:
        seed = STATE/'seed'
        seed.mkdir(mode=0o755)
        (seed/'index.html').write_text('starter\n')
        helper = STATE/'reset_source.py'
        shutil.copyfile(here/'reset_source.py', helper)
        helper.chmod(0o755)
        storage = STATE/'storage'
        storage.mkdir()
        run(['mount', '-t', 'tmpfs', '-o', 'size=16m,nosuid,nodev,mode=0755', 'tmpfs', storage])
        mounted = True
        source = storage/'source'
        source.mkdir(mode=0o755)
        os.chown(source, 1000, 1000)
        data = storage/'data-marker.txt'
        data.write_text('retained-data\n')  # Deliberately never mounted into the helper.
        run(DOCKER+['volume','create','--driver','local','--opt','type=none',
                    '--opt',f'device={source}','--opt','o=bind',volume])
        volume_created = True
        for index,limit in enumerate(CASES,1):
            name = names[index-1]
            for path in source.iterdir():
                if path.is_dir() or path.is_symlink():
                    raise RuntimeError('Unexpected synthetic fixture entry')
                path.unlink()
            (source/'patched.txt').write_text('edited\n')
            os.chown(source/'patched.txt',1000,1000)
            case = {'index': index, 'pids_limit': limit, 'cgroup_observed': {},
                    'sampling_note': 'maximum observed counters/usage; absent samples are not proof of no pressure'}
            report['cases'].append(case)
            print(f'Startup comparison {index}/4: PID ceiling {limit}', flush=True)
            created = run(DOCKER+['create','--name',name,'--pull','never','--runtime','runsc','--network','none',
                '--read-only','--cap-drop','ALL','--cap-add','CHOWN','--cap-add','DAC_OVERRIDE','--cap-add','FOWNER',
                '--security-opt','no-new-privileges:true','--memory','128m','--cpus','0.25','--pids-limit',str(limit),
                '--log-opt','max-size=1m','--log-opt','max-file=1',
                '--mount',f'type=volume,src={volume},dst=/workspace',
                '--mount',f'type=bind,src={seed},dst=/seed,readonly',
                '--mount',f'type=bind,src={helper},dst=/reset_source.py,readonly',
                IMAGE,'python','-I','-B','/reset_source.py'])
            container_id = created.stdout.strip()
            if not re.fullmatch('[0-9a-f]{64}', container_id):
                raise RuntimeError('Invalid created container identity')
            owned.append(container_id)
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                child = subprocess.Popen(DOCKER+['start','-a',container_id], stdout=stdout, stderr=stderr)
                try:
                    deadline = time.monotonic()+20
                    while child.poll() is None:
                        merge_samples(case['cgroup_observed'], read_cgroup(container_id))
                        if time.monotonic() >= deadline:
                            child.kill()
                            case['timed_out'] = True
                            break
                        time.sleep(.02)
                finally:
                    if child.poll() is None:
                        child.kill()
                    child.wait(timeout=5)
                case['start_exit'] = child.returncode
                stdout.seek(0); stderr.seek(0)
                case['stdout'] = excerpt(stdout.read(65536).decode(errors='replace'))
                case['stderr'] = excerpt(stderr.read(65536).decode(errors='replace'))
            inspected = json.loads(run(DOCKER+['inspect',container_id]).stdout)[0]
            case['state'] = {key: inspected['State'].get(key) for key in ['Running','ExitCode','OOMKilled','Error']}
            logs = run(DOCKER+['logs','--tail','50',container_id],check=False)
            case['logs'] = {'stdout': excerpt(logs.stdout), 'stderr': excerpt(logs.stderr)}
            case['source_restored'] = (source/'index.html').is_file() and \
                (source/'index.html').read_text() == 'starter\n' and not (source/'patched.txt').exists()
            case['unmounted_data_preserved'] = data.read_text() == 'retained-data\n'
            run(DOCKER+['rm','-f',container_id])
            owned.remove(container_id)
        report['status'] = 'experiment-completed'  # Does not mean the reset feature passed.
        report['finding'] = summarize(report['cases'])
    except BaseException as error:
        report['status'] = 'experiment-failed'
        report['error'] = f'{type(error).__name__}: {error}'
        if isinstance(error,subprocess.CalledProcessError):
            report['command_stderr'] = excerpt(error.stderr or '')
    finally:
        def clean(args):
            try:
                run(args)
            except Exception as error:
                report['cleanup_errors'].append(str(error))
        for identity in owned:
            clean(DOCKER+['rm','-f',identity])
        if volume_created:
            clean(DOCKER+['volume','rm',volume])
        if mounted:
            clean(['umount',STATE/'storage'])
        try:
            report['original_running_preserved'] = original <= set(run(DOCKER+['ps','-q','--no-trunc']).stdout.split())
            if not report['original_running_preserved']:
                report['cleanup_errors'].append('An originally running container is no longer running')
        except Exception as error:
            report['cleanup_errors'].append(str(error))
        if report['cleanup_errors']:
            report['status'] = 'cleanup-failed'
        report['finished_unix'] = time.time()
        text = json.dumps(report,indent=2)+'\n'
        (STATE/'report.json').write_text(text)
        import pwd
        owner = pwd.getpwnam('ubuntu')
        output = Path(owner.pw_dir)/(NAME+'-report.json')
        output.write_text(text)
        output.chmod(0o600)
        os.chown(output,owner.pw_uid,owner.pw_gid)
        print(text,flush=True)
    return 0 if report['status']=='experiment-completed' else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--run',action='store_true')
    args = parser.parse_args()
    def interrupted(signum,frame):
        raise InterruptedError(f'Interrupted by signal {signum}')
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGINT,interrupted)
    try:
        if args.prepare:
            prepare()
        else:
            raise SystemExit(experiment())
    except Exception as error:
        print(f'Probe refused: {error}',file=sys.stderr)
        raise SystemExit(1)
