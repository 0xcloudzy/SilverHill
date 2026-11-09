"""Manual rehearsal boundary checks; these are not external-device acceptance."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('manual_session_test',INFRA/'pilot/native_laptop_session.py')
manual=importlib.util.module_from_spec(spec);spec.loader.exec_module(manual)


class LaptopSession(unittest.TestCase):
    def test_single_global_source_and_fixed_bounded_session(self):
        result=manual.settings('4.187.169.60','103.25.231.104/32')
        self.assertEqual(result['play_seconds'],1200);self.assertEqual(result['worker_seconds'],1500)
        for endpoint,cidr in [('127.0.0.1','103.25.231.104/32'),('4.187.169.60','0.0.0.0/0'),
                              ('4.187.169.60','10.0.0.1/32'),('4.187.169.60;echo bad','103.25.231.104/32')]:
            with self.assertRaises(ValueError):manual.settings(endpoint,cidr)

    def test_export_contains_only_assigned_participant_material_with_strict_host_key(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'host_key.pub').write_text('ssh-ed25519 synthetic-public')
            (work/'client1').write_bytes(b'synthetic-private-team1')
            files=manual.participant_files('synthetic-wg-config',SimpleNamespace(work=work))
        self.assertEqual(set(files),{'SilverHill-Laptop.conf','team-key','ssh_config','known_hosts','submit_flag.py','prepare-key.ps1'})
        self.assertIn(b'StrictHostKeyChecking yes',files['ssh_config'])
        self.assertIn(b'User silverhill-team001',files['ssh_config'])
        self.assertEqual(files['team-key'],b'synthetic-private-team1')
        compile(files['submit_flag.py'],'submit_flag.py','exec')
        self.assertNotIn(b'generate(',files['submit_flag.py']);self.assertNotIn(b'flagsecret',files['submit_flag.py'].lower())

    def test_larger_lifetime_is_explicit_and_only_changes_fixture_deadlines(self):
        common=SimpleNamespace(listener_args=lambda config:['timeout','540s','sshd'])
        faults=SimpleNamespace(WATCHDOG='signal.alarm(540)')
        parts=dict(common=common,faults=faults);manual.longer_helpers(parts)
        self.assertEqual(common.listener_args(None),['timeout','1500s','sshd'])
        self.assertEqual(faults.WATCHDOG,'signal.alarm(1500)')
        with self.assertRaises(ValueError):manual.longer_helpers(parts)

    def test_detached_unit_keeps_independent_cleanup_and_resource_limits(self):
        native=manual.native_module(INFRA/'pilot')
        state=dict(unit='test')
        with patch.object(native,'state_at',return_value=state):command=manual.service_command(native,Path('/root/fixture'))
        self.assertIn('--no-block',command);self.assertNotIn('--wait',command)
        self.assertIn('--property=RuntimeMaxSec=1500s',command)
        self.assertIn('--property=KillMode=control-group',command)
        self.assertIn('--property=MemoryMax=512M',command)
        self.assertTrue(any('ExecStopPost=' in w and 'native_laptop_session.py --cleanup-stage' in w for w in command))

    def test_changed_credential_archive_is_preserved_and_cleanup_failure_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);payload=stage/'pickup.tar.gz';payload.write_bytes(b'changed')
            state={'token':'abc123abc123','laptop':dict(client_cidr='103.25.231.104/32')}
            (stage/'laptop-settings.json').write_text(json.dumps(state['laptop']))
            (stage/'pickup.json').write_text(json.dumps(dict(path=str(payload),sha256='unmatched',uid=1000,inode=payload.stat().st_ino)))
            (stage/'worker-report.json').write_text(json.dumps(dict(status='failed',failures=['real failure'])))
            native=SimpleNamespace(state_at=Mock(return_value=state),trusted=Mock(),ROOT=stage,
                cleanup=Mock(return_value=dict(cleanup_errors=[],private_keys_retired=True)),write=lambda p,v:p.write_text(json.dumps(v)))
            with patch.object(manual,'ingress_remove'):
                self.assertTrue(manual.cleanup(native,stage))
            self.assertEqual(payload.read_bytes(),b'changed')
            result=json.loads((stage/'report.json').read_text())
            self.assertEqual(result['status'],'failed-cleanup');self.assertEqual(result['failures'],['real failure'])

    def test_clean_cleanup_does_not_mask_a_real_worker_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);(stage/'laptop-settings.json').write_text('{}')
            (stage/'worker-report.json').write_text(json.dumps(dict(status='failed',failures=['checker startup failed'])))
            native=SimpleNamespace(state_at=Mock(return_value={}),trusted=Mock(),ROOT=stage,
                cleanup=Mock(return_value=dict(cleanup_errors=[],private_keys_retired=True)),write=lambda p,v:p.write_text(json.dumps(v)))
            with patch.object(manual,'ingress_remove'):self.assertFalse(manual.cleanup(native,stage))
            self.assertEqual(json.loads((stage/'report.json').read_text())['status'],'failed')

    def test_ingress_rules_are_scoped_to_one_udp_port_and_one_source(self):
        chain,rules,jump=manual.ingress_expected(dict(token='abc123abc123',laptop={'client_cidr':'103.25.231.104/32'}))
        self.assertEqual(chain,'SHLABC123ABC123')
        self.assertEqual(rules,[['-s','103.25.231.104/32','-j','ACCEPT'],['-j','DROP']])
        self.assertIn('51820',jump);self.assertEqual(jump[:4],['-p','udp','-m','udp'])

    def test_cleanup_closes_gateway_before_removing_public_source_restriction(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);(stage/'laptop-settings.json').write_text('{}')
            (stage/'gateway-runtime.json').write_text(json.dumps({'config':{'namespace':'sh-test-gw'}}))
            (stage/'worker-report.json').write_text(json.dumps(dict(status='manual-session-ended',failures=[])))
            events=[];gateway=SimpleNamespace(stop=lambda:events.append('gateway-closed'))
            def cleanup(value):
                events.append('remaining-cleanup');return dict(cleanup_errors=[],private_keys_retired=True)
            native=SimpleNamespace(state_at=Mock(return_value=dict(project='test',names={'gw':'sh-test-gw'})),trusted=Mock(),ROOT=stage,
                helpers=Mock(return_value={'gateway':SimpleNamespace(Gateway=Mock(return_value=gateway))}),
                cleanup=cleanup,write=lambda p,v:p.write_text(json.dumps(v)))
            with patch.object(manual,'ingress_remove',side_effect=lambda *args:events.append('restriction-removed')):
                self.assertFalse(manual.cleanup(native,stage))
            self.assertEqual(events,['gateway-closed','restriction-removed','remaining-cleanup'])


if __name__=='__main__':unittest.main()
