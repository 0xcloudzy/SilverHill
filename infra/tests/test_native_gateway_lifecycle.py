"""Private gateway unit lifetime, ownership and verified asynchronous retirement."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lifecycle_test',INFRA/'pilot/native_gateway_lifecycle.py')
trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)


class GatewayLifecycle(unittest.TestCase):
    def test_worker_has_own_network_mount_namespaces_hard_lifetime_and_descendant_cleanup(self):
        stage=trial.ROOT/'lifecycle-012345abcdef';words=trial.service_command(stage)
        for value in ('--wait','--pipe','--property=RuntimeMaxSec=180s',
                      '--property=TimeoutStopSec=15s','--property=KillMode=control-group',
                      '--property=MemoryMax=384M','--property=TasksMax=96'):
            self.assertIn(value,words)
        offset=words.index('/usr/bin/unshare')
        self.assertEqual(words[offset:offset+5],['/usr/bin/unshare','--mount','--net','--propagation','private'])
        cleanup=[w for w in words if w.startswith('--property=ExecStopPost=')]
        self.assertEqual(len(cleanup),1)
        self.assertIn('--cleanup-stage '+str(stage),cleanup[0])
        self.assertFalse(any(w in words for w in ('sh','bash','--shell')))

    def test_foreign_service_path_refuses_before_command_creation(self):
        for path in (Path('/tmp/lifecycle-012345abcdef'),trial.ROOT/'lifecycle-bad',trial.ROOT/'lifecycle-012345abcde;id'):
            with self.assertRaises(ValueError):trial.service_command(path)

    def test_state_rejects_foreign_cleanup_identity_module_options_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'lifecycle-012345abcdef';stage.mkdir()
            state=dict(unit='silverhill-gateway-012345abcdef',originals=[f'{n:064x} exited' for n in range(46)],module_plan=['udp_tunnel','wireguard'])
            path=stage/'state.json'
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'):
                path.write_text(json.dumps(state));self.assertEqual(trial.read_state(stage),state)
                for key,value in (('unit','another-service'),('module_plan',['wireguard;bad']),
                                  ('module_plan',['wireguard','wireguard']),('originals',['unexpected']*46)):
                    bad=copy.deepcopy(state);bad[key]=value;path.write_text(json.dumps(bad))
                    with self.subTest(key=key,value=value),self.assertRaises(ValueError):trial.read_state(stage)

    def test_kernel_retirement_waits_for_actual_absence(self):
        old=SimpleNamespace(call=Mock(side_effect=[SimpleNamespace(stdout=''),SimpleNamespace(returncode=0),
                                                  SimpleNamespace(stdout=''),SimpleNamespace(returncode=1)]))
        with tempfile.TemporaryDirectory() as directory,patch.object(trial.time,'sleep') as sleep:
            trial.verify_stopped(old,Path(directory),'sh-test-gw','sh-vpn-host')
        sleep.assert_called_once_with(.05)

    def test_remaining_interface_and_unexpected_inspection_error_are_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            for result in (SimpleNamespace(returncode=0),SimpleNamespace(returncode=2)):
                old=SimpleNamespace(call=Mock(side_effect=[SimpleNamespace(stdout=''),result]))
                with self.assertRaises(ValueError):trial.verify_stopped(old,Path(directory),'sh-test-gw','sh-vpn-host',seconds=0)

    def test_host_cleanup_never_deletes_network_objects_and_blocks_module_removal_on_drift(self):
        state=dict(originals=['original'],images=['frozen'],firewall='same',bridge='original',
                   links=[],routes='[]',named_namespaces='',module_plan=['wireguard'],before_modules=[])
        old=SimpleNamespace(inventory=lambda:['original'],images=lambda:['frozen'],write=Mock(),retire_modules=Mock())
        snapshot=SimpleNamespace(firewall_snapshot=lambda:'changed',module_state=lambda:'original')
        with tempfile.TemporaryDirectory() as directory,patch.object(trial,'read_state',return_value=state), \
                patch.object(trial,'helpers',return_value=(old,None,snapshot)):
            result=trial.cleanup(Path(directory))
        self.assertEqual(result['status'],'failed-cleanup')
        self.assertFalse(result['host_network_deletion_attempted']);old.retire_modules.assert_not_called()

    def test_worker_refuses_host_namespace_before_mount_module_or_interface_mutation(self):
        old=SimpleNamespace(call=Mock())
        state=dict(host_namespace_ids={'mnt':123,'net':123})
        with patch.object(trial,'helpers',return_value=(old,None,None)),patch.object(trial,'read_state',return_value=state), \
                patch.object(Path,'stat',return_value=SimpleNamespace(st_ino=123)):
            with self.assertRaisesRegex(ValueError,'outside disposable'):trial.worker(Path('/review'))
        old.call.assert_not_called()


if __name__=='__main__':unittest.main()
