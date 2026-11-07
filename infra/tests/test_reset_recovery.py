"""Offline reset fault boundaries; Docker calls are mocked, not runtime evidence."""
import copy
import io
import json
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import team_access as broker


class ResetRecovery(unittest.TestCase):
    def setUp(self):
        self.policy=json.loads((Path(__file__).resolve().parents[1]/'pilot/prepared/access-policy.json').read_text())
        self.selected=self.policy['teams']['1']['probe']
        self.name=self.selected['container']
        self.identity='a'*64
        self.info={'Id':self.identity,'Name':'/'+broker.reset_helper_name(self.name),
            'Image':self.policy['reset_image'], 'Config':{'Labels':{
                'silverhill.kind':'reset-helper','silverhill.target':self.name}}}

    def test_remove_confirmed_helper_by_id_then_confirm_absence(self):
        with patch.object(broker.subprocess,'check_output',side_effect=[
                (self.identity+'\n').encode(),json.dumps([self.info]).encode(),b'']), \
             patch.object(broker.subprocess,'run') as run:
            broker.remove_reset_helper(self.policy,self.selected,self.name)
        self.assertEqual(run.call_args.args[0],broker.DOCKER+['rm','-f',self.identity])

    def test_changed_owner_or_image_never_removed(self):
        for change in ['target','image','id','name']:
            bad=copy.deepcopy(self.info)
            if change=='target':bad['Config']['Labels']['silverhill.target']='another-team'
            elif change=='image':bad['Image']='sha256:'+'b'*64
            elif change=='id':bad['Id']='b'*64
            else:bad['Name']='/other'
            with self.subTest(change=change), \
                 patch.object(broker.subprocess,'check_output',side_effect=[
                     self.identity.encode(),json.dumps([bad]).encode()]), \
                 patch.object(broker.subprocess,'run') as run:
                with self.assertRaisesRegex(ValueError,'ownership'):
                    broker.remove_reset_helper(self.policy,self.selected,self.name)
                run.assert_not_called()

    def test_daemon_failure_or_helper_remaining_is_not_absence(self):
        failures=[subprocess.CalledProcessError(1,['docker']),
                  subprocess.TimeoutExpired(['docker'],10)]
        for error in failures:
            with patch.object(broker.subprocess,'check_output',side_effect=error), \
                 patch.object(broker.subprocess,'run') as run:
                with self.assertRaises(type(error)):
                    broker.remove_reset_helper(self.policy,self.selected,self.name)
                run.assert_not_called()
        with patch.object(broker.subprocess,'check_output',side_effect=[
                self.identity.encode(),json.dumps([self.info]).encode(),self.identity.encode()]), \
             patch.object(broker.subprocess,'run'):
            with self.assertRaisesRegex(ValueError,'still present'):
                broker.remove_reset_helper(self.policy,self.selected,self.name)

    def test_timeout_and_termination_clean_helper_without_restarting_app(self):
        for error in [subprocess.TimeoutExpired(['docker'],60),InterruptedError('terminated')]:
            events=[]
            def run(args,**kwargs):
                action='attach' if '--attach' in args else args[len(broker.DOCKER)];events.append(action)
                if action=='attach':raise error
            with self.subTest(error=type(error).__name__),patch.object(broker,'trusted'), \
                 patch.object(broker,'remove_reset_helper',side_effect=lambda *a:events.append('cleanup')), \
                 patch.object(broker.subprocess,'run',side_effect=run):
                with self.assertRaises(type(error)):
                    broker.mutate(self.policy,self.selected,self.name,'reset-source',io.StringIO(),Mock(LOCK_EX=1,LOCK_NB=2))
            self.assertEqual(events,['cleanup','create','stop','attach','cleanup'])

    def test_delayed_create_failure_never_starts_a_source_writer(self):
        with patch.object(broker,'trusted'),patch.object(broker,'remove_reset_helper'), \
             patch.object(broker.subprocess,'run',side_effect=subprocess.TimeoutExpired(['docker','create'],15)) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                broker.mutate(self.policy,self.selected,self.name,'reset-source',io.StringIO(),Mock(LOCK_EX=1,LOCK_NB=2))
        self.assertEqual(len(run.call_args_list),1)
        self.assertIn('create',run.call_args.args[0])

    def test_uncertain_cleanup_leaves_app_stopped(self):
        with patch.object(broker,'trusted'), \
             patch.object(broker,'remove_reset_helper',side_effect=[None,ValueError('unknown helper')]), \
             patch.object(broker.subprocess,'run') as run:
            with self.assertRaisesRegex(ValueError,'unknown helper'):
                broker.mutate(self.policy,self.selected,self.name,'reset-source',io.StringIO(),Mock(LOCK_EX=1,LOCK_NB=2))
        self.assertNotIn(broker.DOCKER+['start',self.name],[call.args[0] for call in run.call_args_list])

    def test_next_restart_recovers_leftover_before_start(self):
        events=[]
        with patch.object(broker,'remove_reset_helper',side_effect=lambda *a:events.append('cleanup')), \
             patch.object(broker.subprocess,'run',side_effect=lambda *a,**kw:events.append('restart')):
            broker.mutate(self.policy,self.selected,self.name,'restart',io.StringIO(),Mock(LOCK_EX=1,LOCK_NB=2))
        self.assertEqual(events,['cleanup','restart'])

    def test_term_raises_for_cleanup_and_ignores_repeated_term(self):
        with patch.object(broker.signal,'signal') as handler:
            with self.assertRaises(InterruptedError):broker.interrupted(signal.SIGTERM,None)
        handler.assert_called_once_with(signal.SIGTERM,signal.SIG_IGN)


if __name__=='__main__':unittest.main()
