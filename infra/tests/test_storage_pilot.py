"""Offline pilot bounds and isolated-broker import checks; no Docker daemon or AWS."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

INFRA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INFRA))
spec = importlib.util.spec_from_file_location('run_storage_pilot', INFRA / 'pilot/run_storage_pilot.py')
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class StoragePilotPreparation(unittest.TestCase):
    def test_cleanup_refuses_a_root_other_than_the_explicit_fixture(self):
        with patch.object(pilot.storage, 'command') as run:
            with self.assertRaisesRegex(ValueError, 'cleanup target'):
                pilot.clean_store(SimpleNamespace(root=Path('/unexpected')))
        run.assert_not_called()

    def test_shutdown_timer_must_be_poweroff_and_within_the_finite_window(self):
        pilot.shutdown_window('MODE=poweroff\nUSEC=1600000000\n', 1000)
        for text in ('', 'MODE=reboot\nUSEC=1600000000\n',
                     'MODE=poweroff\nUSEC=1100000000\n',
                     'MODE=poweroff\nUSEC=2000000000\n'):
            with self.assertRaises(ValueError): pilot.shutdown_window(text, 1000)

    def test_fixture_is_six_finite_filesystems_and_384_mib_total(self):
        plan = pilot.fixture_plan()
        self.assertEqual(pilot.storage.total_mib(plan), 384)
        self.assertEqual(len(plan['volumes']), 6)
        self.assertEqual({row['inodes'] for row in plan['volumes']}, {512})
        self.assertTrue(all('-diskprobe-' in row['name'] for row in plan['volumes']))

    def test_container_and_reset_keep_finite_limits_no_network_and_separate_data(self):
        owned = []
        with patch.object(pilot.storage, 'command') as run:
            pilot.create(1, owned, 'fixture-owner')
        args = run.call_args.args[0]
        self.assertEqual(args[args.index('--runtime') + 1], 'runsc')
        self.assertEqual(args[args.index('--network') + 1], 'none')
        self.assertEqual(args[args.index('--restart') + 1], 'no')
        self.assertEqual(args[args.index('--pids-limit') + 1], '64')
        self.assertNotIn('--privileged', args)
        with patch.object(pilot.storage, 'command') as run:
            pilot.reset(1, 'fixture-owner')
        helper = run.call_args_list[1].args[0]
        self.assertNotIn('silverhill-team001-diskprobe-data', ' '.join(helper))
        self.assertEqual(run.call_args_list[-1].args[0][-2:], ['start', pilot.NAMES[0]])

    def test_reset_failure_still_restarts_the_application(self):
        calls = []
        def execute(args, **kwargs):
            calls.append(args)
            if 'run' in args:
                raise subprocess.CalledProcessError(125, args)
        with patch.object(pilot.storage, 'command', side_effect=execute):
            with self.assertRaises(subprocess.CalledProcessError): pilot.reset(1, 'fixture-owner')
        self.assertEqual(calls[-1][-2:], ['start', pilot.NAMES[0]])

    def test_broker_loads_trusted_storage_module_under_isolated_python(self):
        # Loading a sibling with ordinary `import storage` fails under -I.
        code = '''import importlib.util, pathlib
spec = importlib.util.spec_from_file_location('broker', pathlib.Path(__import__('sys').argv[1]))
broker = importlib.util.module_from_spec(spec); spec.loader.exec_module(broker)
broker.trusted = lambda *args, **kwargs: None
try:
    broker.load_storage(pathlib.Path(__import__('sys').argv[1]).parent / 'nonexistent-silverhill-state.json')
except FileNotFoundError:
    print('trusted storage module loaded')
'''
        result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(INFRA / 'team_access.py')],
                                text=True, capture_output=True, check=True, timeout=10)
        self.assertEqual(result.stdout.strip(), 'trusted storage module loaded')


if __name__ == '__main__':
    unittest.main()
