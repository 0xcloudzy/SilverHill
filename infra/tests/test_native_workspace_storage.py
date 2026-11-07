"""Offline pilot bootstrap boundaries; never allocates/mounts filesystems."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import storage
spec=importlib.util.spec_from_file_location('native_workspace_setup',ROOT/'pilot/prepare_native_workspace_storage.py')
setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)


class NativeWorkspaceStorage(unittest.TestCase):
    def test_fixed_plan_bounds_two_teams_and_separates_source_data(self):
        with patch.object(storage,'command') as command:
            plan=setup.make_plan(storage)
        command.assert_not_called()
        self.assertEqual(storage.total_mib(plan),256)
        self.assertEqual(plan['root'],'/var/lib/silverhill-storage/azure-ws-pilot')
        self.assertEqual({row['name'] for row in plan['volumes']},
            {f'silverhill-team{team:03}-secretbin-{role}' for team in (1,2) for role in ('source','data')})
        self.assertTrue(all(row['size_mib']==64 and row['inodes']==4096 for row in plan['volumes']))

    def test_modified_helper_is_not_executed(self):
        with tempfile.TemporaryDirectory() as tmp:
            helper=Path(tmp)/'storage.py'
            helper.write_text('raise RuntimeError("unreviewed code executed")\n')
            with self.assertRaisesRegex(ValueError,'frozen version'):
                setup.load_helper(helper)
        # This historical bootstrap belongs to the immutable two-team archive.
        # The newer expanded-team helper must not silently replace its installed version.
        self.assertEqual(setup.STORAGE_SHA256,'46f1edb4222664613fece2afbbb54ce74f5e87210dd1165d25466c8a68e0763c')
        with self.assertRaisesRegex(ValueError,'frozen version'):
            setup.load_helper(ROOT/'storage.py')

    def test_wrong_host_prevents_helper_load_or_commands(self):
        with patch.object(sys,'argv',['setup','--expected-host','expected','--apply']), \
             patch.object(sys,'platform','linux'), \
             patch.object(setup.os,'geteuid',return_value=0,create=True), \
             patch.object(setup.platform,'machine',return_value='aarch64'), \
             patch.object(setup.socket,'gethostname',return_value='different'), \
             patch.object(setup,'load_helper') as load,patch.object(setup,'command') as command:
            with self.assertRaisesRegex(ValueError,'Host name differs'):setup.main()
            load.assert_not_called();command.assert_not_called()

    def test_running_containers_prevent_allocation_and_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); helper=SimpleNamespace(total_mib=lambda plan:256,trusted=Mock(),provision=Mock())
            plan={'root':str(base/'storage'),'volumes':[]}
            with patch.object(sys,'argv',['setup','--expected-host','expected','--apply']), \
                 patch.object(sys,'platform','linux'), \
                 patch.object(setup.os,'geteuid',return_value=0,create=True), \
                 patch.object(setup.platform,'machine',return_value='aarch64'), \
                 patch.object(setup.socket,'gethostname',return_value='expected'), \
                 patch.object(setup,'DEPLOY',base/'deployment'), \
                 patch.object(setup,'load_helper',return_value=helper), \
                 patch.object(setup,'make_plan',return_value=plan), \
                 patch.object(setup,'command',side_effect=['id\n','id\n']) as command:
                with self.assertRaisesRegex(ValueError,'Running containers'):setup.main()
                self.assertEqual(len(command.call_args_list),2)
                helper.provision.assert_not_called()
                self.assertFalse((base/'deployment').exists())


if __name__=='__main__':unittest.main()
