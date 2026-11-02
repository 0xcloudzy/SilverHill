"""Offline checks for allocation bounds, mount identity and access refusal. No mounts/AWS."""
import copy
import json
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import storage
import team_access


class BoundedStorage(unittest.TestCase):
    def plan(self):
        return storage.make_plan({'teams': {str(n): {'notes': {
            'source_volume': f'silverhill-team{n:03}-notes-source',
            'data_volume': f'silverhill-team{n:03}-notes-data'}} for n in (1, 2, 3)}}, 'challenge-a')

    def store(self):
        plan = self.plan()
        return storage.Store(dict(plan=plan, id='11111111-1111-4111-8111-111111111111',
            phase='ready', uuids={row['name']: '22222222-2222-4222-8222-222222222222'
                                 for row in plan['volumes']}))

    def test_planning_never_calls_privileged_tools_and_reports_total(self):
        with patch.object(storage, 'command') as run:
            plan = self.plan()
        run.assert_not_called()
        self.assertEqual(storage.total_mib(plan), 576)
        self.assertEqual(len({row['name'] for row in plan['volumes']}), 6)
        self.assertEqual({row['inodes'] for row in plan['volumes']}, {4096})

    def test_reject_traversal_duplicates_unpaired_names_and_boolean_limits(self):
        bad = []
        for field, value in [('root', '/'), ('host', '../escape'), ('schema_version', True)]:
            plan = self.plan(); plan[field] = value; bad.append(plan)
        for field, value in [('name', '../../host'), ('size_mib', True), ('size_mib', 4097),
                             ('inodes', 513), ('inodes', 0)]:
            plan = self.plan(); plan['volumes'][0][field] = value; bad.append(plan)
        plan = self.plan(); plan['volumes'].append(copy.deepcopy(plan['volumes'][0])); bad.append(plan)
        plan = self.plan(); plan['volumes'].pop(); bad.append(plan)
        for plan in bad:
            with self.subTest(plan=plan), self.assertRaises(ValueError): storage.validate_plan(plan)

    def test_capacity_reserves_host_space_before_any_allocation(self):
        plan = self.plan()
        self.assertEqual(storage.require_capacity(plan, 3000 * storage.MIB, 10000 * storage.MIB), 2048 * storage.MIB)
        for available, total in [(2500, 10000), (10000, 100000)]:
            with self.assertRaises(ValueError):
                storage.require_capacity(plan, available * storage.MIB, total * storage.MIB)

    def test_explicit_allocation_ceiling_is_checked_before_host_commands(self):
        with patch.object(storage, 'command') as run:
            for ceiling in (575, True, 160 * 1024 + 1):
                with self.assertRaises(ValueError): storage.provision(self.plan(), ceiling)
        run.assert_not_called()

    def test_sparse_or_aliased_images_are_refused_before_filesystem_commands(self):
        row = self.plan()['volumes'][0]
        size = row['size_mib'] * storage.MIB
        info = SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_nlink=1,
                               st_size=size, st_blocks=size // 512)
        with patch.object(storage, 'trusted'), patch.object(Path, 'lstat', return_value=info), \
             patch.object(storage, 'command') as run:
            info.st_blocks = 0
            with self.assertRaisesRegex(ValueError, 'sparse'): storage.image_info(Path('/image'), row)
            info.st_blocks = size // 512; info.st_nlink = 2
            with self.assertRaisesRegex(ValueError, 'ordinary'): storage.image_info(Path('/image'), row)
        run.assert_not_called()

    def test_allocation_failure_keeps_incomplete_journal_and_never_formats(self):
        with tempfile.TemporaryDirectory(prefix='silverhill-storage-test-') as directory:
            base = storage.PurePosixPath(Path(directory).as_posix()) / 'stores'
            with patch.object(storage, 'BASE', base):
                plan = self.plan()
                calls = []
                def execute(args, **kwargs):
                    calls.append(args)
                    return SimpleNamespace(returncode=1 if 'inspect' in args else 0, stdout='')
                def journal(store):
                    (store.root / 'state.json').write_text(json.dumps(store.state), encoding='utf-8')
                with patch.object(storage.sys, 'platform', 'linux'), \
                     patch.object(storage.os, 'geteuid', return_value=0, create=True), \
                     patch.object(storage.os, 'O_NOFOLLOW', 0, create=True), \
                     patch.object(storage.os, 'posix_fallocate', side_effect=OSError('allocation failed'), create=True), \
                     patch.object(storage, 'trusted'), patch.object(storage.shutil, 'which', return_value='/existing/tool'), \
                     patch.object(storage.shutil, 'disk_usage', return_value=SimpleNamespace(free=10*1024*storage.MIB, total=20*1024*storage.MIB)), \
                     patch.object(storage, 'command', side_effect=execute), \
                     patch.object(storage.Store, 'save', autospec=True, side_effect=journal):
                    with self.assertRaisesRegex(OSError, 'allocation failed'): storage.provision(plan, 576)
                state = json.loads((Path(plan['root']) / 'state.json').read_text(encoding='utf-8'))
                self.assertEqual(state['phase'], 'preparing')
                self.assertEqual(len(list((Path(plan['root']) / 'images').iterdir())), 1)
                self.assertFalse(any('mkfs.ext4' in str(args[0]) for args in calls))

    def test_missing_mount_never_falls_back_to_the_host_directory(self):
        row = self.plan()['volumes'][0]
        with patch.object(storage, 'image_info', return_value='expected'), \
             patch.object(storage, 'mount_record', return_value=None), \
             patch.object(storage, 'command') as run:
            with self.assertRaisesRegex(ValueError, 'ordinary directory'):
                storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')
        run.assert_not_called()

    def test_mount_must_use_exact_loop_image_uuid_options_owner_and_bounds(self):
        row = self.plan()['volumes'][0]
        record = dict(target='/mount', source='/dev/loop7', fstype='ext4', options='rw,nosuid,nodev,relatime')
        owner = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=1000, st_gid=1000)
        usage = SimpleNamespace(f_blocks=32768, f_frsize=4096, f_bavail=30000, f_files=4096, f_favail=4000)
        def execute(args, **kwargs):
            value = json.dumps({'loopdevices': [{'name': '/dev/loop7', 'back-file': str(Path('/image'))}]}) \
                if 'losetup' in str(args[0]) else 'expected\n'
            return SimpleNamespace(stdout=value)
        with patch.object(storage, 'image_info', return_value='expected'), \
             patch.object(storage, 'mount_record', return_value=record), \
             patch.object(storage, 'command', side_effect=execute), \
             patch.object(Path, 'lstat', return_value=owner), \
             patch.object(storage.os, 'statvfs', return_value=usage, create=True):
            self.assertEqual(storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')['inodes'], 4096)
            for field, value in [('source', '/dev/sda1'), ('fstype', 'tmpfs'), ('options', 'rw,nodev')]:
                original = record[field]; record[field] = value
                with self.assertRaises(ValueError): storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')
                record[field] = original
            owner.st_uid = 0
            with self.assertRaises(ValueError): storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')
            owner.st_uid = 1000; usage.f_files = 4097
            with self.assertRaises(ValueError): storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')
        with patch.object(storage, 'image_info', return_value='changed'):
            with self.assertRaisesRegex(ValueError, 'UUID changed'):
                storage.check_mount(row, Path('/mount'), Path('/image'), 'expected')

    def test_wrong_loop_backing_file_is_refused(self):
        with patch.object(storage, 'image_info', return_value='expected'), \
             patch.object(storage, 'mount_record', return_value=dict(source='/dev/loop1', fstype='ext4', options='rw,nodev,nosuid')), \
             patch.object(storage, 'command', return_value=SimpleNamespace(stdout=json.dumps({
                 'loopdevices': [{'name': '/dev/loop1', 'back-file': '/other-team.img'}]}))):
            with self.assertRaisesRegex(ValueError, 'backing image'):
                storage.check_mount(self.plan()['volumes'][0], Path('/mount'), Path('/image'), 'expected')

    def test_detach_checks_every_container_reference_before_unmount(self):
        store = self.store()
        with patch.object(storage, 'command', side_effect=[SimpleNamespace(stdout=''), SimpleNamespace(stdout='existing-container')]) as run, \
             patch.object(store, 'verify') as verify:
            with self.assertRaisesRegex(ValueError, 'consuming project'): store.detach()
        self.assertTrue(all('ps' in call.args[0] for call in run.call_args_list))
        verify.assert_not_called()

    def test_incomplete_state_or_foreign_volume_never_becomes_ready(self):
        store = self.store(); store.state['phase'] = 'preparing'
        with patch.object(storage, 'command') as run:
            with self.assertRaisesRegex(ValueError, 'incomplete'): store.verify()
            with self.assertRaisesRegex(ValueError, 'incomplete'): store.attach()
        run.assert_not_called()
        store = self.store(); row = store.plan['volumes'][0]
        changed = dict(Name=row['name'], Driver='local', Options={}, Labels={'silverhill.storage': store.state['id']})
        with patch.object(storage, 'command', return_value=SimpleNamespace(stdout=json.dumps([changed]))):
            with self.assertRaisesRegex(ValueError, 'backing or ownership'): store.volume(row)

    def test_broker_refuses_missing_storage_before_inspecting_or_starting_app(self):
        selected = dict(source_volume='source', data_volume='data')
        policy = dict(participant_access_enabled=True, storage_required=True, storage_state='/missing/state.json')
        with patch.object(team_access, 'load_storage', side_effect=ValueError('missing bounded storage')), \
             patch.object(team_access.subprocess, 'check_output') as inspect, \
             patch.object(team_access.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'missing bounded storage'):
                team_access.execute(policy, selected, '1', 'notes', 'reset-source')
        inspect.assert_not_called(); run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
