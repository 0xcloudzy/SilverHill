"""Explicit own-fixture source restoration; unknown edits and data stay untouched."""
import base64
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('source_recovery_test',INFRA/'pilot/participant_source_recovery.py')
recovery=importlib.util.module_from_spec(spec);spec.loader.exec_module(recovery)


class SourceRecovery(unittest.TestCase):
    def test_prior_run_requires_matching_frozen_driver_and_successful_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            prior=Path(directory)/'participant-67716fb3c461';(prior/'bundle/challenge').mkdir(parents=True)
            driver=prior/'bundle/native_participant_stack.py';driver.write_bytes(b'frozen driver')
            (prior/'bundle/challenge/patched_server.py').write_bytes(b'known patch')
            (prior/'state.json').write_text(json.dumps(dict(token='67716fb3c461',project='silverhill-rehearsal-native-67716fb3c461')))
            (prior/'worker-report.json').write_text(json.dumps(dict(status='failed',submission_code='OK',checks=['passed']*4,
                failures=['Network guard hook priority changed or is incomplete'])))
            clean={k:True for k in ('original_inventory_preserved','original_images_preserved','zero_running_containers',
                                   'original_network_state_restored','temporary_access_removed')}
            clean['cleanup_errors']=[];path=prior/'cleanup-report.json';path.write_text(json.dumps(clean))
            with patch.object(recovery,'FAILED_DRIVER_SHA',recovery.digest(b'frozen driver')):
                recovery.validate_prior(prior,Mock())
                clean['original_network_state_restored']=False;path.write_text(json.dumps(clean))
                with self.assertRaisesRegex(ValueError,'cleanup is not accepted'):recovery.validate_prior(prior,Mock())
                driver.write_bytes(b'changed driver')
                with self.assertRaisesRegex(ValueError,'frozen failed revision5'):recovery.validate_prior(prior,Mock())

    def test_only_assigned_team_specific_changes_are_recognized(self):
        self.assertEqual(recovery.approved_before(1,b'starter',b'patch'),b'starter\n# combined participant edit\n')
        self.assertEqual(recovery.approved_before(2,b'starter',b'patch'),b'patch')
        with self.assertRaises(ValueError):recovery.approved_before(3,b'starter',b'patch')
        with self.assertRaises(ValueError):recovery.restore_program('bad;command')
        self.assertNotIn('/data',recovery.INSPECT+recovery.restore_program('a'*64))

    def test_successful_backup_is_on_disk_before_any_source_modification(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);prior=stage/'participant-67716fb3c461'
            for root in (stage,prior):
                (root/'bundle/challenge').mkdir(parents=True);(root/'bundle/challenge/patched_server.py').write_bytes(b'known patch')
            report={};starter=b'known starter';restored=[]
            fixture=SimpleNamespace(SEED='original seed')
            access=SimpleNamespace(work=stage,fixture=fixture)
            access.create=lambda role,team:(role,team,fixture.SEED)
            def run(command,**kw):
                role,team,program=command;self.assertEqual(role,'seed')
                current=recovery.approved_before(team,starter,b'known patch')
                if program==recovery.INSPECT:
                    return json.dumps({k:base64.b64encode(v).decode() for k,v in dict(starter=starter,current=current).items()}).encode()
                self.assertEqual((stage/f'prior-team{team}-source.py').read_bytes(),current)
                self.assertIn(recovery.digest(current),program);restored.append(team);return 'known-source-restored\n'
            access.one_shot=run
            parts=dict(store=SimpleNamespace(verify=Mock(),no_containers=Mock()),base=SimpleNamespace(SOURCE_HASH=recovery.digest(starter)),write_report=Mock())
            with patch.object(recovery,'validate_prior'):
                recovery.recover(access,parts,stage,prior,report,Mock(),Mock())
            self.assertEqual(restored,[1,2]);self.assertEqual(fixture.SEED,'original seed')
            self.assertTrue(all(r['restored'] for r in report['source_recovery']))

    def test_unknown_edit_is_preserved_without_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);prior=stage/'participant-67716fb3c461'
            for root in (stage,prior):
                (root/'bundle/challenge').mkdir(parents=True);(root/'bundle/challenge/patched_server.py').write_bytes(b'known patch')
            fixture=SimpleNamespace(SEED='original');access=SimpleNamespace(work=stage,fixture=fixture,create=Mock(return_value='read-only helper'))
            access.one_shot=Mock(return_value=json.dumps({k:base64.b64encode(v).decode() for k,v in dict(starter=b'starter',current=b'unknown author work').items()}).encode())
            parts=dict(store=SimpleNamespace(verify=Mock(),no_containers=Mock()),base=SimpleNamespace(SOURCE_HASH=recovery.digest(b'starter')),write_report=Mock())
            with patch.object(recovery,'validate_prior'),self.assertRaisesRegex(ValueError,'Unknown source edit'):
                recovery.recover(access,parts,stage,prior,{},Mock(),Mock())
            access.one_shot.assert_called_once();self.assertFalse((stage/'prior-team1-source.py').exists())
            self.assertEqual(fixture.SEED,'original')

    @unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0,'Linux root for isolated UID1000 temporary-file probe')
    def test_actual_uid1000_restore_program_refuses_changed_source_and_atomically_restores_known_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);root.chmod(0o755);workspace=root/'workspace';workspace.mkdir();targetdir=root/'target';targetdir.mkdir()
            starter=b'# frozen starter\n';current=starter+b'\n# combined participant edit\n'
            (workspace/'server.py').write_bytes(starter);target=targetdir/'server.py';target.write_bytes(current)
            os.chown(targetdir,1000,1000);os.chown(target,1000,1000)
            def dropped():os.setgroups([]);os.setgid(1000);os.setuid(1000)
            def run(program):
                program=program.replace("Path('/workspace/server.py')",repr(workspace/'server.py').replace('PosixPath','Path')).replace("Path('/target/server.py')",repr(target).replace('PosixPath','Path'))
                return subprocess.run([sys.executable,'-I','-B','-c',program,recovery.digest(starter)],capture_output=True,timeout=5,preexec_fn=dropped)
            refused=run(recovery.restore_program('0'*64));self.assertNotEqual(refused.returncode,0)
            self.assertEqual(target.read_bytes(),current)
            completed=run(recovery.restore_program(recovery.digest(current)))
            self.assertEqual(completed.returncode,0,completed.stderr.decode());self.assertEqual(target.read_bytes(),starter)
            self.assertEqual(target.stat().st_uid,1000)
            self.assertFalse((targetdir/'.silverhill-known-source-restore').exists())


if __name__=='__main__':unittest.main()
