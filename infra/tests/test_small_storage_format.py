"""Ensure new small formats are explicit and cannot weaken old store contracts."""
import copy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import storage


class SmallFormat(unittest.TestCase):
    def policy(self):
        return {'teams': {'1': {'notes': {
            'source_volume': 'silverhill-team001-notes-source',
            'data_volume': 'silverhill-team001-notes-data'}}}}

    def plan(self):
        return storage.make_plan(self.policy(), 'small', 2, 4, 1024, filesystem_profile=2)

    def test_small_sizes_require_explicit_new_version(self):
        with self.assertRaises(ValueError):
            storage.make_plan(self.policy(), 'old', 2, 4, 1024)
        plan = self.plan()
        self.assertEqual(storage.total_mib(plan), 6)
        for row in plan['volumes']:
            self.assertEqual((row['block_bytes'], row['journal_mib'], row['inodes']), (1024, 1, 1024))
        old = storage.make_plan(self.policy(), 'old', 8, 8, 1024)
        self.assertEqual(old['schema_version'], 1)
        self.assertEqual(set(old['volumes'][0]), {'name', 'size_mib', 'inodes'})

    def test_ambiguous_versions_changed_roles_or_format_are_refused(self):
        for field, value in (('size_mib', 1), ('size_mib', True), ('block_bytes', 4096),
                             ('block_bytes', True), ('journal_mib', 0), ('journal_mib', True), ('inodes', 512)):
            plan = self.plan()
            plan['volumes'][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                storage.validate_plan(plan)
        for version in (1, True, 3):
            plan = self.plan()
            plan['schema_version'] = version
            with self.assertRaises(ValueError):
                storage.validate_plan(plan)
        plan = self.plan()
        del plan['volumes'][0]['journal_mib']
        with self.assertRaises(ValueError):
            storage.validate_plan(plan)

    def test_real_format_metadata_must_keep_journal_and_exact_geometry(self):
        row = self.plan()['volumes'][0]
        info = 'Filesystem features: has_journal extent\nBlock size: 1024\nInode count: 1024\nTotal journal blocks: 1024\n'
        with patch.object(storage, 'command', return_value=SimpleNamespace(stdout=info)):
            storage.verify_small_format(Path('/fixture.img'), row)
        for bad in (info.replace('has_journal ', ''), info.replace('Block size: 1024', 'Block size: 4096'),
                    info.replace('Total journal blocks: 1024', 'Total journal blocks: 512'),
                    info.replace('Inode count: 1024', 'Inode count: 2048'), ''):
            with patch.object(storage, 'command', return_value=SimpleNamespace(stdout=bad)), self.assertRaises(ValueError):
                storage.verify_small_format(Path('/fixture.img'), row)

    def test_format_selects_explicit_small_journal_without_changing_legacy(self):
        small = self.plan()['volumes'][0]
        with patch.object(storage, 'command') as run, patch.object(storage, 'verify_small_format') as verify:
            storage.format_image(Path('/new.img'), small)
            words = run.call_args.args[0]
            self.assertEqual(words[words.index('-b')+1], '1024')
            self.assertNotIn('-J', words)
            verify.assert_called_once_with(Path('/new.img'), small)
        legacy = storage.make_plan(self.policy(), 'old')['volumes'][0]
        with patch.object(storage, 'command') as run, patch.object(storage, 'verify_small_format') as verify:
            storage.format_image(Path('/old-new.img'), legacy)
            words = run.call_args.args[0]
            self.assertEqual(words[words.index('-b')+1], '4096')
            self.assertNotIn('-J', words)
            verify.assert_not_called()


if __name__ == '__main__':
    unittest.main()
