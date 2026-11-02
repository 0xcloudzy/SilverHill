"""Offline host preparation ordering and synthetic DNS framing; no privileged calls."""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(INFRA));sys.path.insert(0,str(INFRA/'pilot'))
import network_guard as net
import dns_probe
import run_guarded_reboot as guarded


class GuardedBoot(unittest.TestCase):
    def guard(self):return net.Guard({'bridge':'owned','prepare_owned_bridge':True})

    def test_network_identity_failure_precedes_any_host_preparation(self):
        guard=self.guard()
        with patch.object(guard,'identity',side_effect=ValueError('changed identity')),patch.object(net,'command') as call:
            with self.assertRaises(ValueError):guard.prepare({})
            call.assert_not_called()

    def test_already_loaded_module_keeps_global_settings_unchanged(self):
        guard=self.guard()
        with patch.object(guard,'identity'),patch.object(Path,'exists',return_value=True), \
             patch.object(net,'bridge_filtering'),patch.object(Path,'write_text') as write, \
             patch.object(Path,'read_text',return_value='boot-a'),patch.object(net,'command') as call:
            result=guard.prepare({})
        write.assert_not_called();self.assertFalse(result['module_loaded_by_startup'])
        self.assertEqual(len(call.call_args_list),1);self.assertIn('owned',call.call_args.args[0])

    def test_other_bridge_filter_request_blocks_module_load(self):
        guard=self.guard();foreign=SimpleNamespace(parts=('sys','class','net','foreign','bridge','nf_call_iptables'),read_text=lambda:'1')
        with patch.object(guard,'identity'),patch.object(Path,'exists',return_value=False), \
             patch.object(Path,'glob',return_value=[foreign]),patch.object(net,'command') as call:
            with self.assertRaisesRegex(ValueError,'Other bridge'):guard.prepare({})
            call.assert_not_called()

    def test_absent_module_loads_before_only_owned_bridge_flags(self):
        guard=self.guard();events=[]
        def command(args):events.append(args);return Mock()
        with patch.object(guard,'identity'),patch.object(Path,'exists',return_value=False), \
             patch.object(Path,'glob',return_value=[]),patch.object(net,'command',side_effect=command), \
             patch.object(Path,'write_text') as write,patch.object(Path,'read_text',return_value='boot-b'), \
             patch.object(net,'bridge_filtering'):
            result=guard.prepare({})
        self.assertEqual(events[0],['/usr/sbin/modprobe','br_netfilter'])
        self.assertEqual(write.call_count,3);self.assertTrue(result['module_loaded_by_startup'])

    def test_manual_mode_does_not_mutate_host(self):
        guard=net.Guard({'bridge':'owned'})
        with patch.object(guard,'identity'),patch.object(net,'bridge_filtering'),patch.object(net,'command') as call:
            self.assertEqual(guard.prepare({}),{'managed':False})
            call.assert_not_called()

    def test_synthetic_dns_response_has_matching_id_question_and_documentation_address(self):
        name='shcontrol123.invalid';packet=b'\x12\x34'+struct.pack('!HHHHH',0x100,1,0,0,0)+dns_probe.question(name)
        observed,response=dns_probe.answer(packet)
        self.assertEqual(observed,name);self.assertEqual(response[:2],packet[:2])
        self.assertEqual(struct.unpack('!H',response[6:8])[0],1)
        self.assertEqual(response[-4:],bytes([198,51,100,7]))
        for value in ['example.com','shguard'+('x'*64)+'.invalid']:
            with self.assertRaises(ValueError):dns_probe.question(value)

    def test_guarded_fixture_keeps_three_bounded_teams_and_local_dns(self):
        with patch.object(guarded.base,'HERE',INFRA/'pilot/prepared'):
            policy,compose,plan=guarded.fixture()
        self.assertEqual(set(policy['teams']),{'1','2','3'})
        self.assertTrue(policy['network_guard_required'])
        self.assertIsInstance(guarded.base.DISK,Path)
        self.assertEqual(guarded.base.storage.total_mib(plan),384)
        self.assertTrue(all(spec['dns']==['127.0.0.1'] and spec['restart']=='no' for spec in compose['services'].values()))

    def test_dns_tcp_refusal_is_a_negative_result_not_a_harness_error(self):
        connection=Mock();connection.recv.return_value=b''
        context=Mock();context.__enter__=Mock(return_value=connection);context.__exit__=Mock(return_value=False)
        with patch.object(dns_probe.socket,'socket',return_value=context):
            result=dns_probe.query('127.0.0.11','shguard123.invalid','tcp')
        self.assertFalse(result['resolved']);self.assertIsNone(result['rcode'])


if __name__=='__main__':unittest.main()
