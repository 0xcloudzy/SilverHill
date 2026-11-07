"""Import frozen ARM game images only. Never starts containers or changes networking."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import types
from pathlib import Path

ARCHIVE = 'game-platform-arm64-20261108-1.tar'
METADATA = 'game-platform-arm64-20261108-1.images.json'
ARCHIVE_BYTES = 278343168
ARCHIVE_SHA = '3df512080f9c6d8a51f1abd17fd548110c3f203b94c8f47c4314c7dc43845e58'
METADATA_SHA = '571c0f4d286719fb6249f4ce7cc2d483bbfcc25bc35c552261869b0d402f22ea'
HELPER_SHA = '9850f625953bb944fd59aa057d274a0ec54f19301d5c152fd763229cbe190014'
# All 34 unique exported layers were decompressed and their diff-ID hashes verified locally.
UNPACKED_BYTES = 828445184
DELIVERY = Path('/home/hackon0013/silverhill/artifacts/game-platform-import-20261108-1')
DEPLOY = Path('/opt/silverhill-pilots/arm-game-20261108')
ROLES = {'app', 'postgres', 'nginx', 'reset'}
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
ENV = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
       'LANG': 'C.UTF-8', 'HOME': '/root'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Expected one ordinary staged file: ' + str(path))
    return info


def bundle(directory):
    if regular(directory / METADATA).st_size > 65536:
        raise ValueError('Oversized image metadata')
    raw = (directory / METADATA).read_bytes()
    if digest(raw) != METADATA_SHA:
        raise ValueError('Frozen image metadata changed')
    metadata = json.loads(raw)
    if set(metadata['roles']) != ROLES or metadata['archive'] != ARCHIVE \
            or metadata['archive_sha256'] != ARCHIVE_SHA or metadata['archive_bytes'] != ARCHIVE_BYTES \
            or metadata['architecture'] != 'arm64' or metadata['os'] != 'linux':
        raise ValueError('Frozen image bundle identity differs')
    path = directory / ARCHIVE
    if regular(path).st_size != ARCHIVE_BYTES:
        raise ValueError('Incomplete or changed image archive size')
    checksum = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024**2):
            checksum.update(chunk)
    if checksum.hexdigest() != ARCHIVE_SHA:
        raise ValueError('Image archive checksum differs')
    with tarfile.open(path) as archive:
        rows = json.loads(archive.extractfile('manifest.json').read())
        if len(rows) != 4:
            raise ValueError('Expected exactly four image manifests')
        seen = set()
        for role, expected in metadata['roles'].items():
            matches = [row for row in rows if row.get('RepoTags') == [expected['tag']]]
            if len(matches) != 1 or expected['tag'] in seen:
                raise ValueError('Unexpected/duplicate image tag; preserve original tags')
            seen.add(expected['tag'])
            member = archive.getmember(matches[0]['Config'])
            if not member.isfile() or member.size > 1024**2:
                raise ValueError('Unsafe image config member')
            raw = archive.extractfile(member).read()
            config = json.loads(raw)
            if 'sha256:' + digest(raw) != expected['config_digest'] \
                    or config['architecture'] != 'arm64' or config['os'] != 'linux' \
                    or config['rootfs']['diff_ids'] != expected['rootfs_diff_ids']:
                raise ValueError('Archive image config/platform/layers differ: ' + role)
    return metadata


def verify_image(info, expected):
    if info.get('Id') not in {expected['config_digest'], expected['containerd_image_id']} \
            or info.get('Os') != 'linux' or info.get('Architecture') != 'arm64' \
            or info['RootFS']['Layers'] != expected['rootfs_diff_ids']:
        raise ValueError('Loaded native image identity differs')
    config = info['Config']
    if config.get('User', '') != expected['user'] \
            or (config.get('Volumes') or {}) != (expected['volumes'] or {}) \
            or (config.get('Entrypoint') or []) != (expected['entrypoint'] or []) \
            or (config.get('Cmd') or []) != (expected['command'] or []):
        raise ValueError('Loaded image user/volume/command profile differs')


def require_capacity(free, total):
    reserve = max(2 * 1024**3, total // 10)
    required = 2 * UNPACKED_BYTES + reserve
    if free < required:
        raise ValueError('Insufficient Docker backing-disk space including temporary import and host reserve')
    return required


def command(words, timeout=20):
    return subprocess.run(DOCKER + list(words), capture_output=True, text=True,
                          check=True, timeout=timeout, env=ENV).stdout


def inventory():
    return set(command(['ps', '-a', '--no-trunc', '--format', '{{.ID}} {{.Names}} {{.State}}']).splitlines())


def image_inventory():
    return set(command(['image', 'ls', '--no-trunc', '--format', '{{.Repository}}:{{.Tag}} {{.ID}}']).splitlines())


def retained(before, after, old_images, new_images):
    old_ids = {row.rsplit(' ', 1)[1] for row in old_images}
    new_ids = {row.rsplit(' ', 1)[1] for row in new_images}
    old_named = {row for row in old_images if not row.split(' ', 1)[0].endswith(':<none>')}
    if before != after or not old_ids <= new_ids or not old_named <= new_images:
        raise ValueError('Original container/image inventory changed; preserve state for review')


def host_required(expected):
    if sys.platform != 'linux' or os.geteuid() != 0 or platform.machine() not in ('aarch64', 'arm64') \
            or socket.gethostname() != expected or expected != 'hack0n2025-vm':
        raise ValueError('Expected the reviewed ARM64 Linux sudo host')


def interrupted(signum, frame):
    raise InterruptedError('Image import interrupted; inspect retained report/images before retrying')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    host_required(args.expected_host)
    if args.artifacts != DELIVERY or args.artifacts.resolve() != DELIVERY:
        raise ValueError('Use the exact organized delivery directory')
    metadata = bundle(args.artifacts)
    helper = Path(__file__).resolve().with_name('platform_images.py')
    if regular(helper).st_size > 65536:
        raise ValueError('Oversized platform-lock helper')
    raw = helper.read_bytes()
    if digest(raw) != HELPER_SHA:
        raise ValueError('Platform-lock helper differs')
    pins = types.ModuleType('frozen_platform_images')
    exec(compile(raw, str(helper), 'exec'), pins.__dict__)
    server = command(['info', '--format', '{{.OSType}} {{.Architecture}}']).split()
    if len(server) != 2 or server[0] != 'linux' or pins.architecture(server[1]) != 'arm64':
        raise ValueError('Docker daemon is not native Linux ARM64')
    before, old_images = inventory(), image_inventory()
    if len(before) != 46 or command(['ps', '-q']).strip():
        raise ValueError('Require all 46 original containers preserved and none running')
    for expected in metadata['roles'].values():
        if command(['image', 'ls', '-q', '--filter', 'reference=' + expected['tag']]).strip():
            raise ValueError('Import tag already exists; preserve and review before retrying')
    docker_root = Path(command(['info', '--format', '{{.DockerRootDir}}']).strip())
    if not docker_root.is_absolute() or not docker_root.is_dir():
        raise ValueError('Unexpected Docker backing directory')
    usage = shutil.disk_usage(docker_root)
    required = require_capacity(usage.free, usage.total)
    for path in (DEPLOY.parent, *DEPLOY.parent.parents):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Pilot report parent is not trusted')
    if DEPLOY.exists() or DEPLOY.is_symlink():
        raise ValueError('An import stage already exists; preserve report and review before retrying')
    print(json.dumps({'status': 'import-preflight-passed', 'original_stopped_containers': 46,
                      'disk_free_bytes': usage.free, 'required_free_bytes': required,
                      'archive_sha256': ARCHIVE_SHA}), flush=True)
    if not args.apply:
        print('Read-only preflight; no images loaded.'); return 0
    DEPLOY.mkdir(mode=0o700)
    report_path = DEPLOY / 'image-import-report.json'
    report = dict(status='import-started', scope='image import and native identity freeze only',
                  archive_sha256=ARCHIVE_SHA, original_container_count=46,
                  containers_started=False, network_changed=False, native_game_tested=False)
    def save():
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        report_path.chmod(0o600)
    save()
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        signal.signal(sig, interrupted)
    signal.alarm(240)
    try:
        command(['image', 'load', '-i', str(args.artifacts / ARCHIVE)], timeout=180)
        images = {}
        for role, expected in metadata['roles'].items():
            info = json.loads(command(['image', 'inspect', expected['tag']]))[0]
            verify_image(info, expected); images[role] = info
        retained(before, inventory(), old_images, image_inventory())
        lock = pins.freeze('arm64', {role: item['Id'] for role, item in images.items()},
                           lambda ref: next(item for item in images.values() if item['Id'] == ref))
        pins.verify_loaded(lock, images, server[1])
        lock_path = DEPLOY / 'platform-lock.json'
        with lock_path.open('x', encoding='utf-8') as output:
            output.write(json.dumps(lock, indent=2) + '\n')
        report.update(status='passed-native-image-import', loaded_roles=4, platform_lock=lock,
                      platform_lock_path=str(lock_path), original_inventory_preserved=True,
                      zero_running_containers=True)
    except BaseException as error:
        report.update(status='failed-image-import', error=type(error).__name__ + ': ' + str(error),
                      partial_images_retained=True)
        if isinstance(error, subprocess.CalledProcessError):
            report['operation_stderr'] = (error.stderr or '')[-1500:]
    finally:
        signal.alarm(0)
        try:
            retained(before, inventory(), old_images, image_inventory())
            report.update(original_inventory_preserved=True,
                          zero_running_containers=not bool(command(['ps', '-q']).strip()))
            if not report['zero_running_containers']:
                raise ValueError('Running containers detected')
        except BaseException as error:
            report.update(status='failed-inventory-verification', inventory_error=str(error))
        save()
    print(json.dumps(report, indent=2)); print('Report: ' + str(report_path))
    return 0 if report['status'] == 'passed-native-image-import' else 1


if __name__ == '__main__':
    os.umask(0o077)
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + str(error), file=sys.stderr); raise SystemExit(1)
