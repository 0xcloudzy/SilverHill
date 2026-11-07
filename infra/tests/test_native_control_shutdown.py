"""Shutdown-only fixture guards and real Linux root processes; no cloud/Docker."""
import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

INFRA = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_shutdown_tests', INFRA / 'pilot/native_control_shutdown.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
NATIVE_ROOT = sys.platform == 'linux' and os.geteuid() == 0


class NativeControlShutdown(unittest.TestCase):
    def raw(self):
        return {name: (INFRA / name).read_bytes() for name in probe.HASHES}

    def test_bundle_accepts_frozen_sources_and_refuses_changed_code(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, raw in self.raw().items():
                (root / name).write_bytes(raw)
            self.assertEqual(probe.bundle(root), self.raw())
            (root / 'workspace_control.py').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'digest differs'):
                probe.bundle(root)

    def test_access_disabled_policy_is_rejected_by_actual_parser(self):
        control_spec = importlib.util.spec_from_file_location('shutdown_policy_control', INFRA / 'workspace_control.py')
        control = importlib.util.module_from_spec(control_spec)
        control_spec.loader.exec_module(control)
        with self.assertRaisesRegex(ValueError, 'Workspace control is disabled'):
            control.parse(b'status secretbin\n', probe.policy(), '1')
        self.assertFalse(probe.policy()['service_control_enabled'])

    def test_inventory_queries_only_and_refuses_running_containers(self):
        with patch.object(probe.subprocess, 'check_output', side_effect=['', 'id1\nid2\n']) as run:
            self.assertEqual(probe.inventory(), {'id1', 'id2'})
            self.assertEqual([call.args[0] for call in run.call_args_list],
                [probe.DOCKER + ['ps', '-q'], probe.DOCKER + ['ps', '-aq', '--no-trunc']])
        with patch.object(probe.subprocess, 'check_output', return_value='running\n') as run:
            with self.assertRaisesRegex(ValueError, 'Running containers'):
                probe.inventory()
            self.assertEqual(run.call_count, 1)

    def test_existing_runtime_is_preserved_before_process_launch(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(probe.subprocess, 'Popen') as launch:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, 'Existing path'):
                probe.run_case(root, root, 'idle')
            launch.assert_not_called()

    def test_launch_is_isolated_python_and_rejects_unknown_case(self):
        root = Path('/test')
        args = probe.launch_args(root, root / 'rpc', 'idle')
        self.assertEqual(args[:3], [sys.executable, '-I', '-B'])
        with self.assertRaises(ValueError):
            probe.launch_args(root, root / 'rpc', 'other')

    def test_wrong_host_or_architecture_refuses_before_inventory(self):
        with patch.object(sys, 'argv', ['probe', '--expected-host', 'other', '--apply']), \
                patch.object(probe.sys, 'platform', 'linux'), \
                patch.object(probe.os, 'geteuid', return_value=0, create=True), \
                patch.object(probe.platform, 'machine', return_value='aarch64'), \
                patch.object(probe.platform, 'node', return_value='other'), \
                patch.object(probe, 'inventory') as inventory:
            with self.assertRaisesRegex(ValueError, 'Reviewed root ARM64'):
                probe.main()
            inventory.assert_not_called()

    @unittest.skipUnless(NATIVE_ROOT, 'Real production trust checks require local Linux root')
    def test_complete_driver_writes_real_process_results_without_docker(self):
        with tempfile.TemporaryDirectory(prefix='sh-stop-', dir='/root') as temp:
            deploy = Path(temp)
            (deploy / 'reports').mkdir(mode=0o700)
            original_handlers = {sig: signal.getsignal(sig) for sig in
                (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM)}
            try:
                with patch.object(probe, 'DEPLOY', deploy), patch.object(probe, 'bundle', return_value=self.raw()), \
                        patch.object(probe, 'CANONICAL', (deploy / 'never-installed',)), \
                        patch.object(probe, 'inventory', return_value={str(n) for n in range(46)}), \
                        patch.object(probe.platform, 'machine', return_value='aarch64'), \
                        patch.object(probe.platform, 'node', return_value='hack0n2025-vm'), \
                        patch.object(sys, 'argv', ['probe', '--expected-host', 'hack0n2025-vm', '--apply']):
                    self.assertEqual(probe.main(), 0)
                reports = list((deploy / 'reports').glob('native-shutdown-*/report.json'))
                self.assertEqual(len(reports), 1)
                report = json.loads(reports[0].read_text())
                self.assertEqual(report['status'], 'passed-native-controller-shutdown')
                self.assertEqual(len(report['checks']), 2)
                self.assertEqual(report['cleanup_errors'], [])
                self.assertTrue(report['original_inventory_preserved'])
                self.assertTrue(all(not Path(path).exists() for path in report['runtime_paths']))
            finally:
                signal.alarm(0)
                for sig, handler in original_handlers.items():
                    signal.signal(sig, handler)

    @unittest.skipUnless(NATIVE_ROOT, 'Real production trust checks require local Linux root')
    def test_actual_controller_idle_and_inflight_repeated_sigterm(self):
        with tempfile.TemporaryDirectory(prefix='sh-stop-', dir='/root') as temp:
            work = Path(temp)
            probe.install(work, self.raw())
            for mode in ('idle', 'drain'):
                result = probe.run_case(work, work / mode, mode)
                self.assertEqual(result['returncode'], 0)
                self.assertFalse(result['forced_termination'])
                self.assertFalse((work / mode).exists())

    @unittest.skipUnless(NATIVE_ROOT, 'Real production trust checks require local Linux root')
    def test_pre_fix_loop_fails_visibly_and_preserves_residual_state(self):
        with tempfile.TemporaryDirectory(prefix='sh-stop-', dir='/root') as temp:
            work = Path(temp)
            raw = self.raw()
            self.assertIn(b'while not stop():', raw['workspace_control.py'])
            raw['workspace_control.py'] = raw['workspace_control.py'].replace(b'while not stop():', b'while True:')
            probe.install(work, raw)
            with self.assertRaises(subprocess.TimeoutExpired):
                probe.run_case(work, work / 'residual', 'idle')
            self.assertTrue((work / 'residual/team001/control.sock').exists())

    @unittest.skipUnless(NATIVE_ROOT, 'Real production trust checks require local Linux root')
    def test_independent_deadline_kills_idle_child_without_driver_signal(self):
        with tempfile.TemporaryDirectory(prefix='sh-stop-', dir='/root') as temp:
            work = Path(temp)
            probe.install(work, self.raw())
            child = subprocess.Popen(probe.launch_args(work, work / 'deadline', 'idle'),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                probe.wait_for((work / 'deadline/team001/control.sock').exists, child, 'Listener startup failed')
                self.assertEqual(child.wait(timeout=10), -signal.SIGALRM)
                self.assertTrue((work / 'deadline').exists())
            finally:
                if child.poll() is None:
                    child.kill()
                child.communicate(timeout=2)


if __name__ == '__main__':
    unittest.main()
