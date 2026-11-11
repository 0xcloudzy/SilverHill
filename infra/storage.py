#!/usr/bin/python3
"""Plan and provision bounded ext4 image-backed team volumes. Linux/root to apply.

Planning is offline. Applying never formats a disk device, resizes a filesystem,
installs packages, edits boot configuration or deletes an existing image.
"""
import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
from pathlib import Path, PurePosixPath

MIB = 1024 * 1024
BASE = PurePosixPath('/var/lib/silverhill-storage')
DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
HOST = re.compile(r'[a-z][a-z0-9-]{0,20}')
VOLUME = re.compile(r'silverhill-team([0-9]{3})-([a-z][a-z0-9-]{0,29})-(source|data)')


def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {'schema_version', 'host', 'root', 'volumes'}:
        raise ValueError('Unexpected storage-plan fields')
    if type(plan['schema_version']) is not int or plan['schema_version'] not in (1, 2):
        raise ValueError('Unsupported storage-plan version')
    if not isinstance(plan['host'], str) or not HOST.fullmatch(plan['host']):
        raise ValueError('Invalid storage host label')
    if plan['root'] != str(BASE / plan['host']):
        raise ValueError('Storage root must be the fixed host-specific directory')
    rows = plan['volumes']
    if not isinstance(rows, list) or not 2 <= len(rows) <= 3000:
        raise ValueError('Expected 2..3000 explicit source/data volumes')
    names, pairs = set(), {}
    for row in rows:
        fields = {'name', 'size_mib', 'inodes'}
        if plan['schema_version'] == 2:
            fields |= {'block_bytes', 'journal_mib'}
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError('Unexpected volume fields')
        name = row['name']
        match = VOLUME.fullmatch(name) if isinstance(name, str) else None
        if not match or not 1 <= int(match[1]) <= 250 or name in names:
            raise ValueError('Invalid or duplicate team volume')
        if plan['schema_version'] == 1:
            if type(row['size_mib']) is not int or not 8 <= row['size_mib'] <= 4096:
                raise ValueError('Each legacy volume needs 8..4096 MiB')
        elif type(row['size_mib']) is not int or row['size_mib'] != {'source': 2, 'data': 4}[match[3]] \
                or type(row['block_bytes']) is not int or row['block_bytes'] != 1024 \
                or type(row['journal_mib']) is not int or row['journal_mib'] != 1 \
                or type(row['inodes']) is not int or row['inodes'] != 1024:
            raise ValueError('Small format requires 2 MiB source/4 MiB data, 1 KiB blocks, 1 MiB journal and 1024 inodes')
        if type(row['inodes']) is not int or not 512 <= row['inodes'] <= 65536 or row['inodes'] % 512:
            raise ValueError('Use 512..65536 inodes, in multiples of 512')
        names.add(name)
        pairs.setdefault((match[1], match[2]), set()).add(match[3])
    if any(roles != {'source', 'data'} for roles in pairs.values()):
        raise ValueError('Each team/service needs separate source and data volumes')
    return plan


def volume_base(policy, team, service):
    namespace = policy.get('volume_namespace', '')
    if not isinstance(namespace, str) or (namespace and not re.fullmatch(r'[a-z][a-z0-9]{0,7}', namespace)):
        raise ValueError('Invalid explicit storage namespace')
    scoped = (namespace + '-' if namespace else '') + service
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,29}', scoped):
        raise ValueError('Namespaced service exceeds the storage identity bound')
    return f'silverhill-team{int(team):03}-{scoped}'


def make_plan(policy, host, source_mib=64, data_mib=128, inodes=4096, *, filesystem_profile=1):
    if type(filesystem_profile) is not int or filesystem_profile not in (1, 2):
        raise ValueError('Unknown explicit filesystem profile')
    rows = []
    for team, services in policy['teams'].items():
        if not isinstance(team, str) or not team.isdecimal() or str(int(team)) != team:
            raise ValueError('Invalid team mapping')
        for service, selected in services.items():
            for role in ('source', 'data'):
                name = volume_base(policy, team, service) + '-' + role
                if selected[role + '_volume'] != name:
                    raise ValueError('Storage mapping differs from team/service identity')
                row = dict(name=name, size_mib=source_mib if role == 'source' else data_mib, inodes=inodes)
                if filesystem_profile == 2:
                    row.update(block_bytes=1024, journal_mib=1)
                rows.append(row)
    return validate_plan(dict(schema_version=filesystem_profile, host=host, root=str(BASE / host),
                              volumes=sorted(rows, key=lambda row: row['name'])))


def total_mib(plan):
    return sum(row['size_mib'] for row in validate_plan(plan)['volumes'])


def require_capacity(plan, free_bytes, total_bytes):
    # Leave both an absolute organizer reserve and 10% of the backing filesystem.
    reserve = max(2048 * MIB, total_bytes // 10)
    if free_bytes - total_mib(plan) * MIB < reserve:
        raise ValueError('Insufficient backing-disk space after the host reserve')
    return reserve


def trusted(path, directory=False):
    if not path.is_absolute():
        raise ValueError('Expected an absolute organizer path')
    for item in (path, *path.parents):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Storage configuration must be root-owned and not team-writable')
    if directory and not path.is_dir():
        raise ValueError('Expected an organizer directory')


def command(args, timeout=30, check=True):
    return subprocess.run([str(arg) for arg in args], capture_output=True, text=True,
                          timeout=timeout, check=check)


def mount_record(path):
    result = command(['/usr/bin/findmnt', '--json', '--mountpoint', path,
                      '--output', 'TARGET,SOURCE,FSTYPE,OPTIONS'], check=False)
    if result.returncode == 1 and not result.stdout.strip():
        return None
    result.check_returncode()
    rows = json.loads(result.stdout)['filesystems']
    if len(rows) != 1 or rows[0]['target'] != str(path):
        raise ValueError('Expected an exact, unique storage mountpoint')
    return rows[0]


def image_info(path, row):
    trusted(path)
    info = path.lstat()
    size = row['size_mib'] * MIB
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o077:
        raise ValueError('Image must be a private, ordinary organizer file')
    if info.st_size != size or info.st_blocks * 512 < size:
        raise ValueError('Image size/allocation differs; sparse images are refused')
    if 'block_bytes' in row:
        verify_small_format(path, row)
    return command(['/usr/sbin/blkid', '-p', '-s', 'UUID', '-o', 'value', path]).stdout.strip()


def verify_small_format(path, row):
    """Verify the real format; a successful mkfs exit alone can omit journaling."""
    raw = command(['/usr/sbin/dumpe2fs', '-h', path]).stdout
    fields = {k.strip(): v.strip() for k, v in
              (line.split(':', 1) for line in raw.splitlines() if ':' in line)}
    try:
        valid = 'has_journal' in fields['Filesystem features'].split() \
            and int(fields['Block size']) == row['block_bytes'] \
            and int(fields['Inode count']) == row['inodes'] \
            and int(fields['Total journal blocks']) * row['block_bytes'] == row['journal_mib'] * MIB
    except (KeyError, ValueError):
        valid = False
    if not valid:
        raise ValueError('Filesystem block size, inode count or retained journal differs from the small format')


def format_image(path, row):
    words = ['/usr/sbin/mkfs.ext4', '-q', '-F', '-b', str(row.get('block_bytes', 4096)),
             '-m', '0', '-N', str(row['inodes']),
             '-E', 'nodiscard,lazy_itable_init=0,lazy_journal_init=0']
    # On a 2 MiB ext4 image the formatter rejects explicit -J size=1,
    # although its automatic small-filesystem sizing creates that exact
    # 1024-block journal. Require the declared result below, never accept
    # successful formatting that omitted or resized the journal.
    command([*words, path], timeout=60)
    if 'block_bytes' in row:
        verify_small_format(path, row)


def check_mount(row, path, image, expected_uuid):
    if image_info(image, row) != expected_uuid:
        raise ValueError('Backing image UUID changed')
    record = mount_record(path)
    if not record or record['fstype'] != 'ext4' or not re.fullmatch(r'/dev/loop[0-9]+', record['source']):
        raise ValueError('Expected a mounted ext4 loop device; refusing an ordinary directory')
    if not {'rw', 'nodev', 'nosuid'} <= set(record['options'].split(',')):
        raise ValueError('Required storage mount restrictions are missing')
    loops = json.loads(command(['/usr/sbin/losetup', '--json', '--list', '--output',
                                'NAME,BACK-FILE']).stdout)['loopdevices']
    matches = [loop for loop in loops if loop['name'] == record['source']]
    if len(matches) != 1 or matches[0]['back-file'] != str(image):
        raise ValueError('Mounted device does not refer to the expected backing image')
    actual_uuid = command(['/usr/sbin/blkid', '-s', 'UUID', '-o', 'value', record['source']]).stdout.strip()
    if actual_uuid != expected_uuid:
        raise ValueError('Mounted filesystem UUID changed')
    owner = path.lstat()
    if not stat.S_ISDIR(owner.st_mode) or (owner.st_uid, owner.st_gid) != (1000, 1000):
        raise ValueError('Filesystem root must belong to application UID/GID 1000')
    usage = os.statvfs(path)
    if usage.f_blocks * usage.f_frsize > row['size_mib'] * MIB or not 0 < usage.f_files <= row['inodes']:
        raise ValueError('Filesystem block/inode bounds differ from the plan')
    if 'block_bytes' in row and usage.f_frsize != row['block_bytes']:
        raise ValueError('Mounted block size differs from the small format')
    return dict(name=row['name'], size_bytes=usage.f_blocks * usage.f_frsize,
                available_bytes=usage.f_bavail * usage.f_frsize,
                inodes=usage.f_files, available_inodes=usage.f_favail)


class Store:
    def __init__(self, state):
        if not isinstance(state, dict) or set(state) != {'plan', 'id', 'phase', 'uuids'}:
            raise ValueError('Unexpected storage-state fields')
        self.plan = validate_plan(state['plan'])
        if str(uuid.UUID(state['id'])) != state['id'] or state['phase'] not in ('preparing', 'ready'):
            raise ValueError('Invalid storage identity/state')
        names = {row['name'] for row in self.plan['volumes']}
        if not isinstance(state['uuids'], dict) or not set(state['uuids']) <= names:
            raise ValueError('Unexpected filesystem identity')
        for value in state['uuids'].values():
            if str(uuid.UUID(value)) != value:
                raise ValueError('Invalid filesystem UUID')
        if state['phase'] == 'ready' and set(state['uuids']) != names:
            raise ValueError('Ready state is missing filesystem identities')
        self.state, self.root = state, Path(self.plan['root'])

    @classmethod
    def load(cls, path):
        trusted(path)
        store = cls(json.loads(path.read_text(encoding='utf-8')))
        if path != store.root / 'state.json':
            raise ValueError('State must live inside its fixed storage root')
        trusted(store.root, directory=True)
        return store

    def paths(self, row):
        return self.root / 'images' / (row['name'] + '.img'), self.root / 'mounts' / row['name']

    def save(self):
        temporary = self.root / 'state.next'
        with temporary.open('x', encoding='utf-8') as output:
            os.chmod(temporary, 0o600)
            json.dump(self.state, output, indent=2)
            output.write('\n'); output.flush(); os.fsync(output.fileno())
        temporary.replace(self.root / 'state.json')
        descriptor = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def volume(self, row):
        info = json.loads(command(DOCKER + ['volume', 'inspect', row['name']]).stdout)[0]
        _, folder = self.paths(row)
        expected = {'type': 'none', 'device': str(folder), 'o': 'bind'}
        if info['Name'] != row['name'] or info['Driver'] != 'local' or info.get('Options') != expected \
                or (info.get('Labels') or {}).get('silverhill.storage') != self.state['id']:
            raise ValueError('Docker volume backing or ownership changed')
        return info

    def verify(self, names=None):
        if self.state['phase'] != 'ready':
            raise ValueError('Provisioning is incomplete; manual review required')
        if names is not None and (not names or not set(names) <= {row['name'] for row in self.plan['volumes']}):
            raise ValueError('Requested volumes are not in this storage plan')
        results = []
        for row in self.plan['volumes']:
            if names is not None and row['name'] not in names:
                continue
            image, folder = self.paths(row)
            trusted(image.parent, directory=True)
            trusted(folder.parent, directory=True)
            self.volume(row)
            results.append(check_mount(row, folder, image, self.state['uuids'][row['name']]))
        return results

    def no_containers(self):
        for row in self.plan['volumes']:
            if command(DOCKER + ['ps', '-aq', '--filter', 'volume=' + row['name']]).stdout.strip():
                raise ValueError('Remove only the consuming project containers before detaching storage')

    def detach(self):
        self.no_containers()  # Check every volume before detaching any of them.
        self.verify()
        for row in reversed(self.plan['volumes']):
            command(['/usr/bin/umount', self.paths(row)[1]])

    def attach(self):
        if self.state['phase'] != 'ready':
            raise ValueError('Cannot attach incomplete storage')
        self.no_containers()
        for row in self.plan['volumes']:
            image, folder = self.paths(row)
            self.volume(row)
            if image_info(image, row) != self.state['uuids'][row['name']]:
                raise ValueError('Backing image UUID changed')
            if not mount_record(folder):
                trusted(folder, directory=True)
                if any(folder.iterdir()):
                    raise ValueError('Refusing to hide files in an unmounted directory')
                command(['/usr/bin/mount', '-t', 'ext4', '-o', 'loop,nodev,nosuid', image, folder])
            check_mount(row, folder, image, self.state['uuids'][row['name']])
        return self.verify()


def provision(plan, max_total_mib):
    validate_plan(plan)
    if type(max_total_mib) is not int or not 1 <= max_total_mib <= 160 * 1024 \
            or total_mib(plan) > max_total_mib:
        raise ValueError('Explicit allocation ceiling exceeded (absolute maximum 160 GiB)')
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Provision storage only as root on the reviewed Linux host')
    for tool in ('mkfs.ext4', 'mount', 'umount', 'findmnt', 'losetup', 'blkid', 'dumpe2fs', 'docker'):
        if not shutil.which(tool):
            raise ValueError('Required existing tool is missing: ' + tool)
    parent = Path(str(BASE))
    trusted(parent.parent, directory=True)
    if not parent.exists():
        parent.mkdir(mode=0o700)
    trusted(parent, directory=True)
    root = Path(plan['root'])
    if root.exists() or root.is_symlink():
        raise ValueError('Refusing to overwrite existing storage, even an incomplete attempt')
    capacity = shutil.disk_usage(parent)
    require_capacity(plan, capacity.free, capacity.total)
    for row in plan['volumes']:
        result = command(DOCKER + ['volume', 'inspect', row['name']], check=False)
        if result.returncode == 0:
            raise ValueError('Refusing to reuse an existing Docker volume')
        # Distinguish an absent volume from a broken/unreachable Docker daemon.
        command(DOCKER + ['info', '--format', '{{.ServerVersion}}'])
    root.mkdir(mode=0o700)
    for folder in ('images', 'mounts'):
        (root / folder).mkdir(mode=0o700)
    store = Store(dict(plan=plan, id=str(uuid.uuid4()), phase='preparing', uuids={}))
    store.save()
    # Failures intentionally retain images/state. Never reformat or delete them on retry.
    for row in plan['volumes']:
        image, folder = store.paths(row)
        descriptor = os.open(image, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            os.posix_fallocate(descriptor, 0, row['size_mib'] * MIB)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        format_image(image, row)
        store.state['uuids'][row['name']] = image_info(image, row)
        store.save()
        folder.mkdir(mode=0o000)
        command(['/usr/bin/mount', '-t', 'ext4', '-o', 'loop,nodev,nosuid', image, folder])
        os.chown(folder, 1000, 1000); folder.chmod(0o755)
        check_mount(row, folder, image, store.state['uuids'][row['name']])
        command(DOCKER + ['volume', 'create', '--driver', 'local', '--label',
                         'silverhill.storage=' + store.state['id'], '--opt', 'type=none',
                         '--opt', 'device=' + str(folder), '--opt', 'o=bind', row['name']])
        store.volume(row)
    store.state['phase'] = 'ready'
    store.save()
    store.verify()
    return store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    planning = commands.add_parser('plan')
    planning.add_argument('--policy', type=Path, required=True)
    planning.add_argument('--host', required=True)
    planning.add_argument('--out', type=Path, required=True)
    planning.add_argument('--source-mib', type=int, default=64)
    planning.add_argument('--data-mib', type=int, default=128)
    planning.add_argument('--inodes', type=int, default=4096)
    planning.add_argument('--filesystem-profile', type=int, choices=(1, 2), default=1)
    applying = commands.add_parser('provision')
    applying.add_argument('--plan', type=Path, required=True)
    applying.add_argument('--max-total-mib', type=int, required=True)
    for action in ('verify', 'attach', 'detach'):
        commands.add_parser(action).add_argument('--state', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'plan':
        policy = json.loads(args.policy.read_text(encoding='utf-8-sig'))
        plan = make_plan(policy, args.host, args.source_mib, args.data_mib, args.inodes,
                         filesystem_profile=args.filesystem_profile)
        with args.out.open('x', encoding='utf-8') as output:
            json.dump(plan, output, indent=2); output.write('\n')
        print(json.dumps(dict(prepared=str(args.out), volumes=len(plan['volumes']),
                              allocation_mib=total_mib(plan), started=False)))
        return
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Storage operations require the reviewed Linux root session')
    if args.action == 'provision':
        trusted(args.plan)
        store = provision(json.loads(args.plan.read_text(encoding='utf-8')), args.max_total_mib)
        print(json.dumps(dict(state=str(store.root / 'state.json'), verified=store.verify())))
    else:
        store = Store.load(args.state)
        print(json.dumps(getattr(store, args.action)()))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        print(f'Storage refused or operation failed: {error}', file=sys.stderr)
        raise SystemExit(1)
