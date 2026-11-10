import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import event_runtime as runtime
import platform_storage as disks
import event_install


class Lifecycle(unittest.TestCase):
    def candidate(self):
        obj=object.__new__(runtime.Runtime)
        obj.stage=runtime.BASE/'silverhill-event-test';obj.project=obj.stage.name
        obj.plan={'schedule':{'stop_deadline_unix':1794650400}}
        obj.platform_roles=['db','web','participant-web','controller','submission','checker-alpha']
        obj.state={'initialized':True};obj.save=Mock();obj.run=Mock();obj.owned=Mock(return_value=[])
        obj.prerequisites=Mock();obj.arm_timer=Mock()
        return obj

    def test_start_checks_before_arming_and_starting_and_never_initializes(self):
        obj=self.candidate();calls=[]
        obj.prerequisites.side_effect=lambda:calls.append('verify')
        obj.arm_timer.side_effect=lambda:calls.append('timer')
        obj.run.side_effect=lambda *a,**k:calls.append(a)
        value=obj.start()
        self.assertEqual(calls[:2],['verify','timer'])
        self.assertEqual(calls[2],('up','-d','--wait',*obj.platform_roles))
        self.assertFalse(value['applications_auto_started'])
        obj.state['initialized']=False;obj.run.reset_mock()
        with self.assertRaises(ValueError):obj.start()
        obj.run.assert_not_called()

    def test_failed_storage_or_guard_never_arms_or_starts(self):
        obj=self.candidate();obj.prerequisites.side_effect=ValueError('guard/storage mismatch')
        with self.assertRaises(ValueError):obj.start()
        obj.arm_timer.assert_not_called();obj.run.assert_not_called()

    def test_initialize_is_explicit_and_refuses_existing_binding(self):
        obj=self.candidate()
        with self.assertRaises(ValueError):obj.initialize()
        obj.state['initialized']=False;obj.initialize()
        self.assertEqual(obj.run.call_args_list[1].args,('run','--rm','-T','init'))
        self.assertTrue(obj.state['initialized'])

    def test_stop_uses_bound_ids_without_health_checks_or_volume_removal(self):
        obj=self.candidate();obj.owned.return_value=[{'Id':'a'*64,'State':{'Running':True}}]
        obj.state['team_container_ids']=['b'*64]
        calls=[]
        def command(words,**kw):
            calls.append(words)
            return SimpleNamespace(stdout=json.dumps([{'Id':'b'*64,'State':{'Running':True}}]))
        with patch.object(runtime.storage,'command',side_effect=command):result=obj.stop()
        obj.prerequisites.assert_not_called();obj.run.assert_not_called()
        self.assertEqual(calls[1][-2:],['a'*64,'b'*64])
        self.assertIn('stop',calls[1]);self.assertNotIn('rm',calls[1])
        self.assertFalse(result['volumes_removed'])

    def test_stop_refuses_widened_or_missing_bound_ids(self):
        obj=self.candidate();obj.state['team_container_ids']=['other-container-name']
        with patch.object(runtime.storage,'command') as command:
            with self.assertRaises(ValueError):obj.stop()
            command.assert_not_called()

    def test_absolute_timer_cannot_extend_deadline_or_target_other_path(self):
        stage=runtime.BASE/'silverhill-event-test'
        service,timer=runtime.timer_text(stage,1794650400)
        self.assertIn(' stop --stage '+str(stage),service)
        self.assertIn('Restart=on-failure',service)
        self.assertIn('OnCalendar=',timer);self.assertNotIn('OnActiveSec',timer)
        self.assertIn('Persistent=true',timer)
        for bad in (Path('/home/player/event'),runtime.BASE/'bad name'):
            with self.assertRaises(ValueError):runtime.timer_text(bad,1794650400)

    def test_expired_window_refuses_before_any_host_action(self):
        obj=self.candidate();obj.plan['schedule']['stop_deadline_unix']=1
        with patch.object(runtime.storage,'command') as command:
            with self.assertRaisesRegex(ValueError,'expired'):runtime.Runtime.prerequisites(obj)
            command.assert_not_called()

    def test_scoped_transient_init_can_be_stopped_but_wrong_image_or_path_refuses(self):
        obj=self.candidate();image='sha256:'+'a'*64
        obj.config={'services':{'init':{'image':image}}}
        row={'Id':'c'*64,'Name':'/'+obj.project+'-init-run-0123456789ab','Image':image,
             'Config':{'Labels':{'com.docker.compose.service':'init','com.docker.compose.project.working_dir':str(obj.stage)}}}
        replies=[SimpleNamespace(stdout='c'*64),SimpleNamespace(stdout=json.dumps([row]))]
        with patch.object(runtime.storage,'command',side_effect=replies):self.assertEqual(runtime.Runtime.owned(obj),[row])
        row['Image']='sha256:'+'d'*64
        with patch.object(runtime.storage,'command',side_effect=[SimpleNamespace(stdout='c'*64),SimpleNamespace(stdout=json.dumps([row]))]):
            with self.assertRaises(ValueError):runtime.Runtime.owned(obj)


class PlatformStorage(unittest.TestCase):
    def contract(self):
        return {'stop_must_delete_volumes':False,'volumes':[
            {'name':'silverhill-event-test-pgdata','role':'scoring-database','limit_mib':512,'persistent':True},
            {'name':'silverhill-event-test-staticfiles','role':'collected-static','limit_mib':64,'persistent':True}]}

    def test_exact_namespace_and_limits_and_state_identity(self):
        plan=disks.plan('silverhill-event-test',self.contract())
        self.assertEqual(plan['root'],'/var/lib/silverhill-event-platform/silverhill-event-test')
        with self.assertRaises(ValueError):disks.storage.validate_plan(plan)
        state={'plan':plan,'id':'11111111-1111-4111-8111-111111111111','phase':'preparing','uuids':{}}
        self.assertEqual(disks.Store(state).plan,plan)
        changed=copy.deepcopy(state);changed['plan']['root']='/var/lib/docker'
        with self.assertRaises(ValueError):disks.Store(changed)
        changed=copy.deepcopy(state);changed['phase']='ready'
        with self.assertRaises(ValueError):disks.Store(changed)

    def test_static_inode_profile_covers_real_assets_without_more_disk(self):
        selected=disks.plan('silverhill-event-test',self.contract())
        row=next(r for r in selected['volumes'] if r['name'].endswith('-staticfiles'))
        self.assertEqual(selected['schema_version'],2)
        self.assertEqual(row['size_mib'],64)
        self.assertEqual(row['inodes'],8192)
        self.assertGreater(row['inodes'],5738+1000)

    def test_old_profile_is_readable_but_never_silently_upgraded(self):
        selected=disks.plan('silverhill-event-test',self.contract())
        selected['schema_version']=1
        next(r for r in selected['volumes'] if r['name'].endswith('-staticfiles'))['inodes']=4096
        state=dict(plan=selected,id='11111111-1111-4111-8111-111111111111',phase='preparing',uuids={})
        self.assertEqual(disks.Store(state).plan,selected)
        changed=copy.deepcopy(state)
        next(r for r in changed['plan']['volumes'] if r['name'].endswith('-staticfiles'))['inodes']=8192
        with self.assertRaises(ValueError):disks.Store(changed)


    def test_bad_name_role_limit_and_duplicate_refused(self):
        for change in ({'name':'silverhill-team001-secretbin-data'},{'role':'unknown'},
                       {'persistent':False},{'limit_mib':True},{'limit_mib':0}):
            value=self.contract();value['volumes'][0].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):disks.plan('silverhill-event-test',value)
        value=self.contract();value['volumes'][1]=copy.deepcopy(value['volumes'][0])
        with self.assertRaises(ValueError):disks.plan('silverhill-event-test',value)

    def test_insufficient_explicit_budget_refuses_before_files_or_commands(self):
        plan=disks.plan('silverhill-event-test',self.contract())
        with patch.object(disks.storage,'command') as command:
            with self.assertRaises(ValueError):disks.provision(plan,575)
            command.assert_not_called()

    def test_installer_wrong_host_refuses_before_copy(self):
        with patch.object(event_install.socket,'gethostname',return_value='wrong-host'),patch.object(event_install.shutil,'copytree') as copytree:
            with self.assertRaises(ValueError):event_install.install(Path('/tmp/silverhill-event-test'),'expected-host')
            copytree.assert_not_called()




class PrivateDiagnostics(unittest.TestCase):
    @unittest.skipUnless(hasattr(__import__('os'),'O_NOFOLLOW'),'Linux/root diagnostic creation')
    def test_actual_failed_compose_output_is_saved_privately_and_error_propagates(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            obj=object.__new__(runtime.Runtime)
            obj.stage=Path(folder);obj.project='silverhill-event-test';obj.compose=Path('/pinned/compose')
            failure=subprocess.CalledProcessError(1,['compose','run'],output='migration output',stderr='No space left on device')
            with patch.object(runtime.storage,'command',side_effect=failure):
                with self.assertRaises(subprocess.CalledProcessError):obj.run('run','--rm','-T','init')
            record=json.loads((obj.stage/'last-operation-error.json').read_text())
            self.assertEqual(record['stderr'],'No space left on device')
            self.assertEqual(record['stdout'],'migration output')



if __name__=='__main__':unittest.main()
