"""Workspace-only runtime configuration and safe failure recovery; no real daemon."""
import copy
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace_runtime as runtime


def base():return {'runtimes':{'runsc':{'path':'/usr/bin/runsc'}},'log-driver':'json-file'}


class WorkspaceRuntime(unittest.TestCase):
    def test_proposal_preserves_base_and_other_settings(self):
        before=base();snapshot=copy.deepcopy(before);after=runtime.proposal(before)
        self.assertEqual(before,snapshot)
        self.assertEqual(after['runtimes']['runsc'],before['runtimes']['runsc'])
        self.assertEqual(after['runtimes'][runtime.RUNTIME],runtime.ENTRY)
        self.assertEqual(after['log-driver'],'json-file');runtime.validate_config(after)

    def test_default_or_application_profile_broadening_is_refused(self):
        variants=[]
        bad=base();bad['default-runtime']='runsc';variants.append(bad)
        for change in ({'runtimeArgs':['--host-uds=all']},{'path':'runc'},{'runtimeType':'something'}):
            bad=base();bad['runtimes']['runsc'].update(change);variants.append(bad)
        for bad in variants:
            with self.assertRaises(ValueError):runtime.proposal(bad)

    def test_existing_workspace_profile_is_never_overwritten(self):
        with self.assertRaisesRegex(ValueError,'already exists'):runtime.proposal(runtime.proposal(base()))

    def test_workspace_profile_is_exactly_open_only(self):
        for args in ([],['--host-uds=all'],['--host-uds=create'],['--host-uds=open','--network=host']):
            bad=runtime.proposal(base());bad['runtimes'][runtime.RUNTIME]['runtimeArgs']=args
            with self.assertRaises(ValueError):runtime.validate_config(bad)

    def test_loaded_engine_registration_must_match(self):
        config=runtime.proposal(base())
        info={'DefaultRuntime':'runc','Runtimes':copy.deepcopy(config['runtimes'])}
        runtime.verify_engine(config,info)
        variants=[]
        bad=copy.deepcopy(info);bad['DefaultRuntime']='runsc';variants.append(bad)
        bad=copy.deepcopy(info);del bad['Runtimes'][runtime.RUNTIME];variants.append(bad)
        bad=copy.deepcopy(info);bad['Runtimes']['runsc']['runtimeArgs']=['--host-uds=open'];variants.append(bad)
        bad=copy.deepcopy(info);bad['Runtimes'][runtime.RUNTIME]['path']='runc';variants.append(bad)
        for bad in variants:
            with self.assertRaises(ValueError):runtime.verify_engine(config,bad)

    def test_wrong_host_fails_before_commands_or_file_checks(self):
        with patch.object(sys,'platform','linux'),patch.object(runtime.os,'geteuid',return_value=0,create=True), \
             patch.object(runtime.platform,'machine',return_value='aarch64'), \
             patch.object(runtime.socket,'gethostname',return_value='other'),patch.object(runtime,'command') as command:
            with self.assertRaisesRegex(ValueError,'Reviewed'):runtime.install('expected',True)
            command.assert_not_called()

    def failed_reload(self,concurrent=False):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);config=folder/'daemon.json';original=(json.dumps(base())+'\n').encode();config.write_bytes(original)
            reloads=[]
            external=b'{"external-administrator-change":true}\n'
            def command(words,**kwargs):
                if '--version' in words:return 'runsc version release-20261102.0\nspec: 1.2.1\n'
                if 'flags' in words:return '-host-uds value none|open|create|all'
                if 'info' in words:return json.dumps({'DefaultRuntime':'runc','Runtimes':base()['runtimes']})
                if 'ps' in words:return 'old-id\n' if '-aq' in words else ''
                if '--validate' in words:return 'configuration OK'
                if words==['systemctl','reload','docker']:
                    reloads.append(True)
                    if len(reloads)==1:
                        if concurrent:config.write_bytes(external)
                        raise OSError('simulated reload failure')
                    return ''
                self.fail('Unexpected command: '+repr(words))
            fake_fcntl=SimpleNamespace(flock=Mock(),LOCK_EX=1,LOCK_NB=2)
            with patch.object(sys,'platform','linux'),patch.object(runtime.os,'geteuid',return_value=0,create=True), \
                 patch.object(runtime.platform,'machine',return_value='aarch64'), \
                 patch.object(runtime.socket,'gethostname',return_value='expected'), \
                 patch.object(runtime.os,'O_NOFOLLOW',getattr(runtime.os,'O_NOFOLLOW',0),create=True), \
                 patch.object(runtime,'CONFIG',config),patch.object(runtime,'BACKUP_ROOT',folder/'backups'), \
                 patch.object(runtime,'trusted'),patch.object(runtime,'command',side_effect=command), \
                 patch.object(runtime,'atomic_write',side_effect=lambda blob,mode:config.write_bytes(blob)) as write, \
                 patch.object(runtime,'wait_loaded'),patch.object(runtime.signal,'signal'), \
                 patch.object(runtime.signal,'SIGHUP',getattr(runtime.signal,'SIGHUP',1),create=True), \
                 patch.dict(sys.modules,{'fcntl':fake_fcntl}):
                with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(ValueError,'registration failed'):
                    runtime.install('expected',True)
                report=json.loads(next((folder/'backups').glob('*/report.json')).read_text())
                self.assertEqual(config.read_bytes(),external if concurrent else original)
                self.assertEqual(write.call_count,1 if concurrent else 2)
                self.assertEqual(len(reloads),1 if concurrent else 2)
                return report

    def test_reload_failure_restores_exact_original_bytes(self):
        report=self.failed_reload()
        self.assertEqual(report['status'],'failed');self.assertIn('restored',report['rollback'])

    def test_concurrent_admin_change_is_preserved_on_failure(self):
        report=self.failed_reload(concurrent=True)
        self.assertIn('another writer',report['rollback_error'])


if __name__=='__main__':unittest.main()
