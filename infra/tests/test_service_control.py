"""Offline broker lifecycle boundaries; no claim of real SSH/gVisor execution."""
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import team_access as broker
import ssh_gate


class ServiceControl(unittest.TestCase):
    def setUp(self):
        self.policy=json.loads((Path(__file__).resolve().parents[1]/'pilot/prepared/access-policy.json').read_text())
        self.policy['service_control_enabled']=True
        self.selected=self.policy['teams']['1']['probe']; self.name=self.selected['container']

    def mutate(self, action, running=True):
        broker.mutate(self.policy,self.selected,self.name,action,io.StringIO(),
                      Mock(LOCK_EX=1,LOCK_NB=2),was_running=running)

    def test_only_exact_start_and_stop_commands_are_accepted(self):
        for action in ('start','stop'):
            self.assertEqual(ssh_gate.request(action+' probe'),[action,'probe'])
        for request in ('start probe;id','stop probe --team 2','start ../../host','stop probe\nstart other'):
            with self.assertRaises(ValueError): ssh_gate.request(request)

    def test_disabled_control_and_unknown_action_make_no_docker_calls(self):
        self.policy['service_control_enabled']=False
        with patch.object(broker,'remove_reset_helper') as cleanup,patch.object(broker.subprocess,'run') as run:
            for action in ('start','stop','anything'):
                with self.assertRaises(ValueError): self.mutate(action)
            run.assert_not_called(); cleanup.assert_not_called()

    def test_control_uses_only_assigned_container_and_cleanup_precedes_start(self):
        for action in ('start','stop'):
            events=[]
            with patch.object(broker,'remove_reset_helper',side_effect=lambda *a:events.append('cleanup')), \
                 patch.object(broker.subprocess,'run',side_effect=lambda args,**kw:events.append(args)):
                self.mutate(action)
            self.assertEqual(events[0],'cleanup')
            expected=broker.DOCKER+[action]+(['--timeout','5'] if action=='stop' else [])+[self.name]
            self.assertEqual(events[1],expected)
            self.assertEqual(len(events),2)

    def test_stopped_service_reset_does_not_start_it_or_mount_application_data(self):
        with patch.object(broker,'trusted'),patch.object(broker,'remove_reset_helper'), \
             patch.object(broker.subprocess,'run') as run:
            self.mutate('reset-source',running=False)
        calls=[call.args[0] for call in run.call_args_list]
        self.assertNotIn(broker.DOCKER+['start',self.name],calls)
        helper=next(args for args in calls if 'create' in args)
        self.assertNotIn(self.selected['data_volume'],' '.join(helper))

    def test_start_and_stop_share_the_existing_operation_rate_limit(self):
        for action in ('start','stop'):
            with patch.object(broker.time,'time',return_value=100),patch.object(broker.subprocess,'run') as run:
                with self.assertRaisesRegex(ValueError,'15 seconds'):
                    broker.mutate(self.policy,self.selected,self.name,action,io.StringIO('99'),Mock(LOCK_EX=1,LOCK_NB=2))
                run.assert_not_called()

    def test_reset_error_or_timeout_does_not_restart_application(self):
        helper=broker.reset_helper_name(self.name)
        for failure in (subprocess.CalledProcessError(2,['reset-helper']),subprocess.TimeoutExpired(['reset-helper'],60)):
            with self.subTest(failure=type(failure).__name__):
                def command(args,**kwargs):
                    if args==broker.DOCKER+['start','--attach',helper]:raise failure
                with patch.object(broker,'trusted'),patch.object(broker,'remove_reset_helper') as cleanup, \
                        patch.object(broker.subprocess,'run',side_effect=command) as run:
                    with self.assertRaises(type(failure)):
                        broker.reset_operation(self.policy,self.selected,self.name,was_running=True)
                self.assertNotIn(broker.DOCKER+['start',self.name],[call.args[0] for call in run.call_args_list])
                cleanup.assert_called_once_with(self.policy,self.selected,self.name)

    def test_uncertain_reset_cleanup_blocks_application_restart(self):
        with patch.object(broker,'trusted'),patch.object(broker,'remove_reset_helper',side_effect=ValueError('cleanup uncertain')), \
                patch.object(broker.subprocess,'run') as run:
            with self.assertRaisesRegex(ValueError,'cleanup uncertain'):
                broker.reset_operation(self.policy,self.selected,self.name,was_running=True)
        self.assertNotIn(broker.DOCKER+['start',self.name],[call.args[0] for call in run.call_args_list])

    def test_successful_reset_restores_only_confirmed_prior_running_state(self):
        for running in (True,False):
            events=[]
            with patch.object(broker,'trusted'),patch.object(broker,'remove_reset_helper',side_effect=lambda *a:events.append('cleanup')), \
                    patch.object(broker.subprocess,'run',side_effect=lambda args,**kwargs:events.append(args)):
                broker.reset_operation(self.policy,self.selected,self.name,was_running=running)
            start=broker.DOCKER+['start',self.name]
            self.assertEqual(start in events,running)
            if running:self.assertLess(events.index('cleanup'),events.index(start))


if __name__=='__main__': unittest.main()
