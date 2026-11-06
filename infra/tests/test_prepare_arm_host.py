"""Installer refusal gates; never invokes apt, Docker mutation or a remote host."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_arm_host as installer


class ArmPrerequisites(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.info = {'CgroupVersion': '2', 'DefaultRuntime': 'runc', 'Runtimes': {'runc': {}}}
        self.rows = []
        def command(words, capture=False, timeout=60):
            if words[:2] == ['/usr/bin/dpkg', '--print-architecture']: return 'arm64\n'
            if words[:len(installer.DOCKER)+1] == installer.DOCKER+['info']: return json.dumps(self.info)
            self.fail('Unexpected command: '+repr(words))
        patches = [patch.object(sys, 'argv', ['installer', '--expected-host', 'pilot']),
            patch.object(installer.sys, 'platform', 'linux'),
            patch.object(installer.os, 'geteuid', return_value=0, create=True),
            patch.object(installer.socket, 'gethostname', return_value='pilot'),
            patch.object(installer.platform, 'machine', return_value='aarch64'),
            patch.object(installer.platform, 'freedesktop_os_release',
                         return_value={'ID':'ubuntu','VERSION_ID':'24.04'}, create=True),
            patch.object(installer, 'trusted_parent'),
            patch.object(installer, 'DAEMON', self.root/'daemon.json'),
            patch.object(installer, 'KEY', self.root/'archive.gpg'),
            patch.object(installer, 'REPO', self.root/'gvisor.list'),
            patch.object(installer.shutil, 'which', return_value=None),
            patch.object(installer.shutil, 'disk_usage', return_value=SimpleNamespace(free=4*1024**3)),
            patch.object(installer, 'container_rows', side_effect=lambda:self.rows),
            patch.object(installer, 'run', side_effect=command),
            contextlib.redirect_stdout(io.StringIO())]
        for item in patches: self.stack.enter_context(item)

    def test_default_is_read_only(self):
        installer.main()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_wrong_host_refuses_before_commands(self):
        with patch.object(installer.socket, 'gethostname', return_value='someone-else'), \
                patch.object(installer, 'run') as command:
            with self.assertRaisesRegex(ValueError, 'Host name'): installer.main()
            command.assert_not_called()

    def test_running_workloads_refuse(self):
        self.rows = [{'running':True}]
        with self.assertRaisesRegex(ValueError, 'Containers are running'): installer.main()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_changed_daemon_config_preserved(self):
        content='{"live-restore":true}\n'
        installer.DAEMON.write_text(content)
        with self.assertRaisesRegex(ValueError, 'Docker settings changed'): installer.main()
        self.assertEqual(installer.DAEMON.read_text(), content)

    def test_existing_gvisor_state_preserved(self):
        installer.REPO.write_text('existing repository\n')
        with self.assertRaisesRegex(ValueError, 'partial gVisor'): installer.main()
        self.assertEqual(installer.REPO.read_text(), 'existing repository\n')

    def test_unreviewed_runtime_refuses(self):
        self.info['Runtimes']['other'] = {}
        with self.assertRaisesRegex(ValueError, 'configuration differs'): installer.main()
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == '__main__': unittest.main()
