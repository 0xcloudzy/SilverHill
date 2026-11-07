"""Source-transfer opt-in, identity/profile ordering and actual Linux admission locks."""
import contextlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

INFRA = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location('transfer_test_' + name, INFRA / (name + '.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module
transfer, gate, old_gate, broker = (load(name) for name in ('team_transfer', 'transfer_gate', 'ssh_gate', 'team_access'))
LINUX_ROOT = sys.platform == 'linux' and os.geteuid() == 0


class WorkspaceTransfer(unittest.TestCase):
    def setup_execution(self):
        workspace = Mock()
        workspace.selection.return_value = {'container': 'silverhill-team001-workspace'}
        workspace.mounts.return_value = {'/workspace/challenges/example': 'silverhill-team001-example-source'}
        engine = Mock(DOCKER=['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock'])
        engine.load_workspace_module.return_value = workspace
        policy = dict(participant_access_enabled=True, workspace_access_enabled=True,
            workspace_file_transfer_enabled=True, storage_required=True, storage_state='/trusted/state.json')
        info = dict(Id='a' * 64, State={'Running': True, 'Paused': False})
        return workspace, engine, policy, info

    def test_exact_subsystem_only_and_other_requests_use_unchanged_gate(self):
        for value in gate.SUBSYSTEMS | {item + ' ' for item in gate.SUBSYSTEMS}:
            executable, words = gate.dispatch(value)
            self.assertEqual(executable, '/usr/bin/sudo')
            self.assertEqual(words, ['sudo', '-n', '--', '/opt/silverhill/team_transfer.py'])
        for value in ('internal-sftp -R', 'internal-sftp; id', 'internal-sftp\n', 'internal-sftp\t',
                'internal-sftp  ', 'internal-sftp \n', ' internal-sftp', 'scp -t /etc/passwd'):
            self.assertEqual(gate.dispatch(value)[0], '/opt/silverhill/ssh_gate.py')
            with self.assertRaises(ValueError): old_gate.request(value)
        self.assertEqual(gate.dispatch('')[0], '/opt/silverhill/ssh_gate.py')
        self.assertEqual(old_gate.request(''), ['workspace'])

    def test_default_or_missing_flags_refuse_before_host_or_workspace_queries(self):
        for field in ('participant_access_enabled', 'workspace_access_enabled', 'workspace_file_transfer_enabled', 'storage_required'):
            _, engine, policy, _ = self.setup_execution()
            policy.pop(field)
            with patch.object(transfer.subprocess, 'check_output') as query:
                with self.assertRaises(ValueError): transfer.execute(policy, '1', engine)
            query.assert_not_called(); engine.load_workspace_module.assert_not_called()

    def test_validated_immutable_workspace_and_only_source_storage_precede_protocol(self):
        workspace, engine, policy, info = self.setup_execution()
        with patch.object(transfer, 'admission', return_value=contextlib.nullcontext(123)), \
                patch.object(transfer.subprocess, 'check_output', return_value=json.dumps([info]).encode()), \
                patch.object(transfer.subprocess, 'run') as run:
            transfer.execute(policy, '1', engine)
        workspace.validate.assert_called_once_with(info, policy, '1')
        engine.load_storage.return_value.verify.assert_called_once_with({'silverhill-team001-example-source'})
        args = run.call_args.args[0]
        self.assertIn(info['Id'], args)
        self.assertNotIn('silverhill-team001-workspace', args)
        self.assertNotIn('-t', args)
        self.assertIn('1000:1000', args)
        self.assertIn(transfer.SERVER, args)
        self.assertEqual(run.call_args.kwargs, {'check': True, 'timeout': 315, 'pass_fds': (123,)})
        self.assertNotIn('/bin/sh', args)

    def test_changed_profile_or_paused_stopped_workspace_never_starts_protocol(self):
        for state, bad_profile in [({'Running': True, 'Paused': True}, False),
                ({'Running': False, 'Paused': False}, False), ({'Running': True}, True)]:
            workspace, engine, policy, info = self.setup_execution(); info['State'] = state
            if bad_profile: workspace.validate.side_effect = ValueError('Unassigned mount')
            with patch.object(transfer, 'admission', return_value=contextlib.nullcontext()), \
                    patch.object(transfer.subprocess, 'check_output', return_value=json.dumps([info]).encode()), \
                    patch.object(transfer.subprocess, 'run') as run:
                with self.assertRaises(ValueError): transfer.execute(policy, '1', engine)
            run.assert_not_called()

    def test_protocol_failure_is_reported_without_host_shell_or_fallback(self):
        _, engine, policy, info = self.setup_execution()
        with patch.object(transfer, 'admission', return_value=contextlib.nullcontext()), \
                patch.object(transfer.subprocess, 'check_output', return_value=json.dumps([info]).encode()), \
                patch.object(transfer.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, ['docker'])) as run:
            with self.assertRaises(subprocess.CalledProcessError): transfer.execute(policy, '1', engine)
        self.assertEqual(run.call_count, 1)

    def test_command_has_fixed_deadline_start_directory_and_denied_link_copy_requests(self):
        args = transfer.command(['docker'], 'a' * 64)
        self.assertIn('timeout=300', args[args.index('-c') + 1])
        self.assertEqual(args[args.index('-d') + 1], '/workspace/challenges')
        self.assertEqual(args[args.index('-P') + 1], 'symlink,hardlink,copy-data,users-groups-by-id')

    @unittest.skipUnless(LINUX_ROOT, 'actual root-owned Linux admission locks')
    def test_two_aggregate_team_slots_and_release_after_exception(self):
        with tempfile.TemporaryDirectory(dir='/root') as directory, patch.object(transfer, 'SLOTS', Path(directory)/'locks'):
            with transfer.admission('1', broker):
                with transfer.admission('1', broker):
                    with self.assertRaisesRegex(ValueError, 'Two file transfers'):
                        with transfer.admission('1', broker): pass
                    with transfer.admission('2', broker): pass
            with self.assertRaises(RuntimeError):
                with transfer.admission('1', broker): raise RuntimeError('client failed')
            with transfer.admission('1', broker): pass

    @unittest.skipUnless(LINUX_ROOT, 'Linux nofollow/link ownership checks')
    def test_symlink_or_hardlinked_slot_is_refused(self):
        with tempfile.TemporaryDirectory(dir='/root') as directory:
            root=Path(directory); slots=root/'locks';slots.mkdir(mode=0o700)
            target=root/'target';target.write_text('');target.chmod(0o600)
            link=slots/'team001-transfer-0.lock';link.symlink_to(target)
            with patch.object(transfer,'SLOTS',slots):
                with self.assertRaises(OSError):
                    with transfer.admission('1',broker):pass
                link.unlink();os.link(target,link)
                with self.assertRaisesRegex(ValueError,'Untrusted'):
                    with transfer.admission('1',broker):pass

    @unittest.skipUnless(LINUX_ROOT, 'Linux inherited admission descriptor')
    def test_attach_child_keeps_slot_after_parent_context_releases_it(self):
        child=None
        with tempfile.TemporaryDirectory(dir='/root') as directory, patch.object(transfer,'SLOTS',Path(directory)/'locks'):
            try:
                with transfer.admission('1',broker) as descriptor:
                    child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(20)'],pass_fds=(descriptor,))
                with transfer.admission('1',broker):
                    with self.assertRaises(ValueError):
                        with transfer.admission('1',broker):pass
                child.terminate();child.wait(timeout=3)
                with transfer.admission('1',broker):
                    with transfer.admission('1',broker):pass
            finally:
                if child is not None and child.poll() is None:child.kill();child.wait()


if __name__ == '__main__': unittest.main()
