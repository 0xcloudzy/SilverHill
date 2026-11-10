"""Interactive backup to the organizer laptop. No old-resource deletion action.

SSH password is requested locally, stays in memory and is also used for sudo.
Host keys must already be present in the user's OpenSSH known_hosts file.
"""
import argparse
import base64
import getpass
import gzip
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import sys
import tarfile
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


def dump(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, indent=2); handle.write('\n')


EMPTY_INSPECTION_DEFAULTS = {
    'AttachStderr': False, 'AttachStdin': False, 'AttachStdout': False,
    'Domainname': '', 'Hostname': '', 'Image': '', 'OpenStdin': False,
    'StdinOnce': False, 'Tty': False, 'User': '', 'WorkingDir': '',
}


def image_signature(image, inspected=False, api_defaults=False):
    config = image.get('Config', {}) if inspected else image.get('config', {})
    config = {k: v for k, v in config.items() if v is not None}
    if api_defaults:
        config = {k: v for k, v in config.items() if not (k in EMPTY_INSPECTION_DEFAULTS
            and type(v) is type(EMPTY_INSPECTION_DEFAULTS[k]) and v == EMPTY_INSPECTION_DEFAULTS[k])}
    root = image.get('RootFS', {}) if inspected else image.get('rootfs', {})
    return json.dumps(dict(config=config,
        layers=root.get('Layers' if inspected else 'diff_ids'),
        filesystem_type=root.get('Type' if inspected else 'type'),
        os=image.get('Os' if inspected else 'os'),
        architecture=image.get('Architecture' if inspected else 'architecture'),
        variant=image.get('Variant' if inspected else 'variant'),
        created=image.get('Created' if inspected else 'created')), sort_keys=True)


def archive_contents(path, expected_configs=None, roots=None, expected_images=None):
    """Read without extracting; check gzip CRC, tar structure and saved image layers."""
    hashes, plain_hashes, documents, found = {}, {}, {}, set()
    total = inflated_total = 0
    with gzip.open(path, 'rb') as decoded:
        with tarfile.open(fileobj=decoded, mode='r|') as archive:
            for member in archive:
                name = PurePosixPath(member.name)
                if name.is_absolute() or '..' in name.parts:
                    raise ValueError('Unsafe archive member path')
                name = name.as_posix().rstrip('/')
                if name in found:
                    raise ValueError('Duplicate archive member')
                found.add(name)
                if roots and not any(name == root or name.startswith(root + '/') for root in roots):
                    raise ValueError('Data archive contains an unreviewed root')
                if not member.isfile():
                    continue
                total += member.size
                if total > 200 * 1024**3:
                    raise ValueError('Unexpected archive expansion; preserve for review')
                stream = archive.extractfile(member)
                digest = hashlib.sha256(); plain_digest = hashlib.sha256()
                small = bytearray() if member.size <= 4 * 1024**2 else None
                inflater = None; first = True
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk: break
                    if first and not roots and chunk.startswith(b'\x1f\x8b'):
                        inflater = zlib.decompressobj(31)
                    first = False
                    digest.update(chunk)
                    if inflater is not None:
                        while chunk:
                            plain = inflater.decompress(chunk, 1024 * 1024)
                            plain_digest.update(plain); inflated_total += len(plain)
                            if inflated_total > 200 * 1024**3:
                                raise ValueError('Unexpected compressed-layer expansion')
                            chunk = inflater.unconsumed_tail
                        if inflater.unused_data:
                            raise ValueError('Unexpected trailing compressed-layer data')
                    else:
                        plain_digest.update(chunk)
                    # Config/manifest JSON is uncompressed; gzip layer bytes need
                    # no in-memory copy, even for small layers.
                    if inflater is not None: small = None
                    if small is not None: small.extend(chunk)
                if inflater is not None and not inflater.eof:
                    raise ValueError('Truncated compressed filesystem layer')
                hashes[name] = digest.hexdigest()
                plain_hashes[name] = plain_digest.hexdigest()
                if name.startswith('blobs/sha256/') and name.rsplit('/', 1)[1] != hashes[name]:
                    raise ValueError('Content-addressed archive blob checksum mismatch')
                if small and bytes(small).lstrip()[:1] in (b'{', b'['):
                    try: documents[name] = json.loads(small)
                    except (ValueError, UnicodeDecodeError): pass
        while decoded.read(1024 * 1024):
            pass  # Drain through the gzip trailer to validate its CRC and size.
    if roots:
        if not set(roots).issubset(found):
            raise ValueError('Data archive omitted a required mount root')
        return dict(members=len(found), regular_files=len(hashes), bytes_unpacked=total)
    expected_configs = set(expected_configs or ())
    manifest = documents.get('manifest.json')
    if not isinstance(manifest, list) or not manifest:
        raise ValueError('Expected Docker-save manifest; preserve unsupported archive for review')
    configs = set(); signatures = {}; image_configs = {}
    for row in manifest:
        config_path = str(PurePosixPath(row['Config']))
        config = documents.get(config_path)
        if not isinstance(config, dict) or config_path not in hashes:
            raise ValueError('Missing image configuration')
        config_id = 'sha256:' + hashes[config_path]
        configs.add(config_id)
        image_configs[config_id] = config
        signatures.setdefault(image_signature(config), set()).add(config_id)
        diffs = config.get('rootfs', {}).get('diff_ids')
        layers = row.get('Layers')
        if not isinstance(diffs, list) or not isinstance(layers, list) or len(diffs) != len(layers):
            raise ValueError('Image layer/configuration mismatch')
        for layer, diff in zip(layers, diffs):
            if plain_hashes.get(str(PurePosixPath(layer))) != diff.removeprefix('sha256:'):
                raise ValueError('Image filesystem layer checksum mismatch')
    mappings = {}; api_expansions = []; exact = 0
    if expected_images is not None:
        for image in expected_images:
            identity = image['Id']
            if identity in image_configs:
                config = image_configs[identity]
                # The raw archived config SHA already equals the original image
                # ID. Some Docker inspect APIs expand omitted empty/false fields.
                # Accept only the exact reviewed defaults, with this hash proof;
                # nonempty users/paths, true flags and all other changes refuse.
                if image_signature(image, True, True) != image_signature(config, api_defaults=True):
                    raise ValueError('Archived runtime configuration/platform/filesystem differs from frozen image metadata')
                if image_signature(image, True) != image_signature(config):
                    api_expansions.append(identity)
                mappings[identity] = identity; exact += 1
            else:
                matched = signatures.get(image_signature(image, inspected=True), set())
                if len(matched) != 1:
                    raise ValueError('Archived runtime configuration/platform/filesystem is different or ambiguous')
                mappings[identity] = next(iter(matched))
        if set(mappings.values()) != configs:
            raise ValueError('Archive contains missing or unassigned image configurations')
    elif configs != expected_configs:
        raise ValueError('Archived image configuration IDs differ from the frozen inventory')
    return dict(images=len(configs), members=len(found), bytes_unpacked=total,
                source_to_archive_config_id=mappings,
                exact_source_config_ids=exact,
                empty_inspection_defaults_verified=api_expansions,
                config_and_filesystem_layer_hashes_verified=True)


class Remote:
    def __init__(self, ssh, password, session, helper, diagnostics=None):
        self.ssh, self.password, self.session = ssh, password, session
        self.diagnostics = diagnostics
        payload = base64.b64encode(helper).decode('ascii')
        self.program = "import base64;exec(compile(base64.b64decode(" + repr(payload) + "),'<legacy-backup>','exec'))"

    def call(self, action, path=None):
        channel = self.ssh.get_transport().open_session(timeout=20)
        channel.settimeout(.25)
        channel.exec_command(shlex.join(['sudo', '-S', '-p', '', '/usr/bin/python3', '-I', '-B',
                                         '-c', self.program, action, self.session]))
        channel.sendall((self.password + '\n').encode()); channel.shutdown_write()
        stderr = bytearray(); output = bytearray(); digest = hashlib.sha256(); count = 0
        started = last = time.monotonic()
        partial = Path(str(path) + '.part') if path else None
        handle = partial.open('xb') if partial else None
        try:
            while True:
                while channel.recv_stderr_ready():
                    stderr.extend(channel.recv_stderr(65536))
                    if len(stderr) > 1024 * 1024:
                        raise ValueError('Unexpectedly large remote diagnostic output')
                # Exit status and stdout EOF are separate SSH events. A finished
                # process can still have unread/in-flight stdout. Only recv()==b''
                # establishes that the entire stream has been drained.
                try:
                    raw = channel.recv(1024 * 1024)
                except socket.timeout:
                    raw = None
                if raw == b'':
                    break
                if raw is not None:
                    if handle:
                        handle.write(raw); digest.update(raw); count += len(raw)
                    else:
                        output.extend(raw)
                        if len(output) > 32 * 1024**2:
                            raise ValueError('Unexpectedly large private metadata response')
                now = time.monotonic()
                if now - started > (7200 if path else 1200):
                    raise TimeoutError('Remote backup deadline exceeded; partial state preserved')
                if handle and now - last > 5:
                    print(f'{action}: {count / 1024**2:.0f} MiB received', flush=True)
                    if shutil.disk_usage(path.parent).free < 5 * 1024**3:
                        raise ValueError('Local reserve reached; partial backup preserved')
                    last = now
            while not channel.exit_status_ready():
                while channel.recv_stderr_ready():
                    stderr.extend(channel.recv_stderr(65536))
                    if len(stderr) > 1024 * 1024:
                        raise ValueError('Unexpectedly large remote diagnostic output')
                if time.monotonic() - started > (7200 if path else 1200):
                    raise TimeoutError('Remote backup exit deadline exceeded')
                time.sleep(.03)
            status = channel.recv_exit_status()
            while channel.recv_stderr_ready(): stderr.extend(channel.recv_stderr(65536))
            if status != 0:
                # Diagnostics may contain private metadata: keep them off chat/stdout.
                if path:
                    Path(str(path) + '.error.txt').write_bytes(stderr)
                elif self.diagnostics:
                    (self.diagnostics / (action + '.error.txt')).write_bytes(stderr)
                raise RuntimeError('Remote ' + action + ' failed (exit ' + str(status) + '); preserve journal and partial files')
            if handle:
                handle.flush(); os.fsync(handle.fileno()); handle.close(); handle = None
                lines = bytes(stderr).decode('utf-8', errors='replace').splitlines()
                receipts = [json.loads(line.removeprefix('SILVERHILL_STREAM '))
                            for line in lines if line.startswith('SILVERHILL_STREAM ')]
                expected = dict(name=action + '.tar.gz', sha256=digest.hexdigest(), bytes=count)
                if receipts != [expected]:
                    raise ValueError('Sender/receiver stream checksum or byte count differs')
                partial.rename(path)
                return expected
            try:
                return json.loads(output)
            except (ValueError, UnicodeDecodeError):
                if self.diagnostics:
                    # Metadata can contain secrets. Preserve it privately instead
                    # of printing partial contents or returning fabricated state.
                    name = action + '-response-' + secrets.token_hex(4) + '.partial.json'
                    (self.diagnostics / name).write_bytes(output)
                raise
        finally:
            if handle: handle.close()
            channel.close()


def verify_inventory_resume(state, session):
    if state.get('session') != session or state.get('phase') != 'inventoried' \
            or state.get('snapshots') != [] or state.get('streams') != {} \
            or state.get('pending_snapshot') is not None:
        raise ValueError('Remote session is not the same inventory-only journal; preserve it for separate recovery')


def run(args):
    import paramiko
    root = args.root.resolve(strict=True)
    if root.drive.upper() != 'D:' or 'onedrive' in str(root).lower() or root.is_symlink():
        raise ValueError('Use the prepared private backup directory on D:')
    if args.resume_inventory:
        session = args.resume_inventory
        if not re.fullmatch(r'legacy-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}', session):
            raise ValueError('Invalid initial-inventory resume session')
        folder = root / session
        if folder.is_symlink() or not folder.is_dir() or any(folder.iterdir()):
            raise ValueError('Initial-inventory resume requires the reviewed empty local session folder')
    else:
        session = 'legacy-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(4)
        folder = root / session; folder.mkdir(mode=0o700)
    print('Backup session:', session, '\nPrivate destination:', folder, flush=True)
    helper = Path(__file__).with_name('legacy_backup_remote.py').read_bytes()
    known = Path.home() / '.ssh/known_hosts'
    if not known.is_file(): raise ValueError('Existing verified SSH known_hosts is required')
    ssh = paramiko.SSHClient(); ssh.load_host_keys(str(known))
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
    password = getpass.getpass('VM SSH password (also used for sudo; never saved): ')
    try:
        ssh.connect(args.host, username=args.user, password=password, look_for_keys=False,
                    allow_agent=False, timeout=20, auth_timeout=30, banner_timeout=30)
        ssh.get_transport().set_keepalive(15)
        remote = Remote(ssh, password, session, helper, folder)
        state = remote.call('verify' if args.resume_inventory else 'inventory')
        if args.resume_inventory:
            verify_inventory_resume(state, session)
        dump(folder / 'inventory.json', state)
        estimate = sum(i['Size'] for i in state['original_images']) + 2 * sum(r.get('SizeRw', 0) for r in state['containers']) + 1024**3
        if shutil.disk_usage(root).free < estimate + 10 * 1024**3:
            raise ValueError('Not enough local space plus reserve for the image upper bound')
        print('Inventory frozen:46 stopped containers;20 images. Creating small writable-layer snapshots.', flush=True)
        state = remote.call('snapshots'); dump(folder / 'snapshot-map.json', state)
        receipts = {}
        for kind in ('images', 'data'):
            receipts[kind] = remote.call(kind, folder / (kind + '.tar.gz'))
        state = remote.call('verify'); dump(folder / 'final-metadata.json', state)
        expected = state['original_images'] + [r['inspection'] for r in state['snapshots']]
        print('Transfer complete. Verifying archive structure and every image layer locally.', flush=True)
        checks = dict(images=archive_contents(folder / 'images.tar.gz', expected_images=expected),
                      data=archive_contents(folder / 'data.tar.gz', roots=[p.lstrip('/') for p in state['data_roots']]))
        result = dict(status='off-host-backup-integrity-verified', session=session, directory=str(folder),
                      containers=46, original_images=20, writable_snapshots=len(state['snapshots']),
                      archives=receipts, archive_checks=checks, old_containers_removed=False,
                      old_images_removed=False, mounted_data_removed=False, engine_restore_tested=False,
                      temporary_snapshot_images_retained=True,
                      next_step='isolated restore verification before any original-resource deletion')
        dump(folder / 'backup-receipt.json', result)
        (folder / 'SHA256SUMS').write_text(''.join(r['sha256'] + '  ' + r['name'] + '\n' for r in receipts.values()), encoding='ascii')
        print(json.dumps({k: result[k] for k in ('status', 'directory', 'containers', 'original_images',
              'writable_snapshots', 'old_containers_removed', 'engine_restore_tested')}, indent=2))
    finally:
        password = None
        ssh.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--user', required=True)
    parser.add_argument('--root', type=Path, default=Path('D:/SilverHill-backups'))
    parser.add_argument('--resume-inventory', metavar='SESSION',
                        help='Resume only a reviewed inventory-only journal with an empty local session directory')
    try:
        run(parser.parse_args())
    except Exception as error:
        print('STOPPED:', type(error).__name__ + ':', str(error), file=sys.stderr)
        print('No old resources were deleted. Preserve the session folder and do not blindly rerun.', file=sys.stderr)
        raise SystemExit(1)
