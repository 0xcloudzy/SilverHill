"""Offline storage-first startup guards. Docker, mounts and root operations are mocked."""
import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from unittest.mock import Mock, patch

INFRA=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(INFRA))
import startup, storage, team_access

spec=importlib.util.spec_from_file_location('reboot_pilot',INFRA/'pilot/run_reboot_pilot.py')
reboot=importlib.util.module_from_spec(spec);spec.loader.exec_module(reboot)


class StorageFirstStartup(unittest.TestCase):
    def configuration(self):
        policy=json.loads((INFRA/'pilot/prepared/access-policy.json').read_text())
        compose=json.loads((INFRA/'pilot/prepared/compose.yaml').read_text())
        policy.update(storage_required=True,storage_state='/var/lib/silverhill-storage/test/state.json')
        for item in compose['services'].values():item['restart']='no'
        return policy,compose,storage.make_plan(policy,'test',64,64,512)

    def project(self):
        policy,compose,plan=self.configuration()
        project=startup.Project.__new__(startup.Project)
        project.path=Path('/trusted/project');project.storage=Mock(DOCKER=['docker'])
        project.broker=team_access;project.policy=policy;project.compose=compose;project.plan=plan
        project.expected=startup.validate_project(policy,compose,plan,storage,team_access)
        project.store=Mock()
        return project

    def test_unit_requires_docker_and_runs_verified_startup_in_isolated_python(self):
        unit=startup.unit_text(PurePosixPath('/opt/silverhill/startup.py'),PurePosixPath('/opt/silverhill'),'challenge-a')
        self.assertIn('Requires=docker.service\nAfter=docker.service',unit)
        self.assertIn('RequiresMountsFor=/var/lib/silverhill-storage/challenge-a',unit)
        self.assertIn('/usr/bin/python3 -I /opt/silverhill/startup.py start',unit)
        for path in ['/opt/with space/script.py','/opt/%i/start.py','/opt/../escape.py']:
            with self.assertRaises(ValueError):startup.unit_text(PurePosixPath(path),PurePosixPath('/opt/silverhill'),'test')

    def test_refuse_automatic_restart_extra_mounts_and_compose_escape_fields(self):
        policy,compose,plan=self.configuration()
        startup.validate_project(policy,compose,plan,storage,team_access)
        first=next(iter(compose['services']))
        for field,value in [('restart','unless-stopped'),('privileged',True),('build','.'),
                            ('runtime','runc'),('ports',['8080:8080']),('volumes',['/:/host'])]:
            bad=copy.deepcopy(compose);bad['services'][first][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):startup.validate_project(policy,bad,plan,storage,team_access)

    def test_running_apps_with_missing_storage_are_never_removed_or_replaced(self):
        project=self.project()
        with patch.object(project,'inspect',return_value={'one':{'Id':'one','State':{'Running':True}}}):
            project.store.verify.side_effect=ValueError('missing mount')
            with self.assertRaisesRegex(ValueError,'missing mount'):project.start()
        project.storage.command.assert_not_called();project.store.attach.assert_not_called()

    def test_running_common_workspace_keeps_storage_mounted_when_all_apps_are_stopped(self):
        project=self.project()
        current={name:{'Id':name,'State':{'Running':True}} for name in project.expected}
        with patch.object(project,'inspect',side_effect=[{},current]), \
             patch.object(project,'inspect_workspaces',return_value={'shell':{'Id':'shell-id','State':{'Running':True}}}), \
             patch.object(Path,'read_text',return_value='boot-current'):
            project.start()
        project.store.attach.assert_not_called();project.store.verify.assert_called()
        self.assertFalse(any('rm' in call.args[0] for call in project.storage.command.call_args_list))

    def test_prepare_only_creates_service_containers_without_starting_apps(self):
        project=self.project()
        current={name:{'Id':name,'State':{'Running':False}} for name in project.expected}
        project.storage.command.return_value=SimpleNamespace(stdout='')
        with patch.object(project,'inspect',side_effect=[{},current]),patch.object(Path,'read_text',return_value='boot-current'):
            result=project.prepare()
        commands=[call.args[0] for call in project.storage.command.call_args_list]
        compose=next(args for args in commands if 'compose' in args)
        self.assertEqual(compose[-1],'create');self.assertNotIn('up',compose)
        self.assertEqual(result['status'],'created-not-started')

    def test_prepare_only_never_stops_existing_running_apps(self):
        project=self.project()
        with patch.object(project,'inspect',return_value={'one':{'State':{'Running':True}}}):
            with self.assertRaisesRegex(ValueError,'refuses running'):project.prepare()
        project.storage.command.assert_not_called();project.store.attach.assert_not_called()

    def test_foreign_volume_reference_blocks_recovery_before_removing_stopped_apps(self):
        project=self.project();project.storage.command.return_value=SimpleNamespace(stdout='foreign-id\n')
        with patch.object(project,'inspect',return_value={'own':{'Id':'own-id','State':{'Running':False}}}):
            with self.assertRaisesRegex(ValueError,'Foreign container'):project.start()
        self.assertEqual(len(project.storage.command.call_args_list),1)
        project.store.attach.assert_not_called()

    def test_boot_recovery_attaches_before_compose_start_and_does_not_allocate(self):
        project=self.project();events=[]
        current={name:{'Id':name,'State':{'Running':True}} for name in project.expected}
        project.storage.command.side_effect=lambda args,**kw: events.append('compose' if 'compose' in args else 'inspect-ref') or SimpleNamespace(stdout='')
        project.store.attach.side_effect=lambda:events.append('attach')
        with patch.object(project,'inspect',side_effect=[{},current]), \
             patch.object(Path,'read_text',return_value='new-boot-id'):
            result=project.start()
        self.assertLess(events.index('attach'),events.index('compose'))
        self.assertEqual(result['containers'],3);self.assertEqual(result['boot_id'],'new-boot-id')
        self.assertFalse(any('provision' in str(call) or 'mkfs' in str(call) for call in project.storage.command.call_args_list))

    def test_network_guard_must_be_ready_before_compose_start(self):
        project=self.project();events=[]
        project.policy.update(network_guard_required=True,network_state=str(project.path/'network-state.json'))
        guard=Mock();guard.ensure.side_effect=ValueError('guard incomplete')
        project.broker=Mock(load_network_guard=Mock(return_value=guard))
        project.storage.command.return_value=SimpleNamespace(stdout='')
        with patch.object(project,'inspect',return_value={}):
            with self.assertRaisesRegex(ValueError,'incomplete'):project.start()
        self.assertFalse(any('compose' in call.args[0] for call in project.storage.command.call_args_list))

    def test_protected_boot_prepares_and_verifies_network_before_compose(self):
        project=self.project();events=[]
        project.policy.update(network_guard_required=True,network_state=str(project.path/'network-state.json'))
        guard=Mock()
        guard.prepare.side_effect=lambda *a:events.append('prepare') or {'managed':True}
        guard.ensure.side_effect=lambda *a:events.append('guard')
        project.broker=Mock(load_network_guard=Mock(return_value=guard))
        project.store.attach.side_effect=lambda:events.append('attach')
        project.storage.command.side_effect=lambda args,**kw: (events.append('compose') if 'compose' in args else None) or SimpleNamespace(stdout='')
        current={name:{'Id':name,'State':{'Running':True}} for name in project.expected}
        with patch.object(project,'inspect',side_effect=[{},current]),patch.object(Path,'read_text',return_value='boot-current'):
            result=project.start()
        self.assertEqual(events,['attach','prepare','guard','compose'])
        self.assertTrue(result['network_guard_verified'])

    def test_persistent_guard_uses_fixed_absolute_deadline_not_a_new_relative_timeout(self):
        texts=reboot.guard_units(1793626000)
        timer=texts[reboot.GUARD+'.timer']
        self.assertIn('OnCalendar=',timer);self.assertIn(' UTC\n',timer)
        self.assertIn('Persistent=true',timer);self.assertNotIn('OnBootSec=',timer)
        self.assertIn('ExecStart=/usr/bin/systemctl poweroff',texts[reboot.GUARD+'.service'])

    def test_reboot_fixture_has_no_automatic_docker_restart_or_extra_team(self):
        with patch.object(reboot,'HERE',INFRA/'pilot/prepared'):
            policy,compose,plan=reboot.fixture()
        self.assertEqual(storage.total_mib(plan),384)
        self.assertEqual(set(policy['teams']),{'1','2','3'})
        self.assertEqual({s['restart'] for s in compose['services'].values()},{'no'})
        self.assertEqual(policy['network'],reboot.NETWORK)


if __name__=='__main__':unittest.main()
