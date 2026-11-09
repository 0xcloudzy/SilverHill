"""Same service/source identity across the prepared workspace and engine mapping."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

INFRA=Path(__file__).resolve().parents[1];sys.path.insert(0,str(INFRA))
import generate
import workspace_shell


def load(name):
    spec=importlib.util.spec_from_file_location(name,INFRA/'pilot'/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


plan=load('participant_rehearsal_plan');game=load('native_game_stack')


class ParticipantPlan(unittest.TestCase):
    project='silverhill-rehearsal-native-012345abcdef'

    def setUp(self):
        self.original=dict(architecture='arm64',network='none',network_guard_required=False,
            workspace_file_transfer_enabled=True,teams={str(t):{'secretbin':dict(container=f'silverhill-team{t:03}-secretbin',
            source_volume=f'silverhill-team{t:03}-secretbin-source',data_volume=f'silverhill-team{t:03}-secretbin-data',image=game.SERVICE)} for t in (1,2)})
        self.policy=plan.policy(self.original,self.project)
        prepared,workspace=workspace_shell.prepare(self.policy,plan.WORKSPACE)
        self.workspace=workspace
        lock=dict(schema_version=1,architecture='arm64',images=game.IMAGES)
        self.game=game.configure(generate.compose(2,self.project,game.PORT,lock),self.project,Path('/review'))

    def configuration(self):return plan.compose(self.game,self.policy,self.workspace,self.project,game.LABEL)

    def test_apps_workspaces_checker_use_same_canonical_sources_and_addresses(self):
        result=self.configuration()
        for team in (1,2):
            app=result['services'][f'team{team}'];workspace=result['services'][f'workspace{team}']
            name=f'silverhill-team{team:03}-secretbin-source'
            self.assertEqual(result['volumes'][f't{team}source']['name'],name)
            self.assertIn(dict(type='volume',source=name,target='/workspace/challenges/secretbin'),workspace['volumes'])
            self.assertEqual(app['networks']['game']['ipv4_address'],f'10.189.{team}.2')
            self.assertEqual(app['container_name'],f'silverhill-team{team:03}-secretbin')
            self.assertEqual(workspace['network_mode'],'none')
        self.assertIn("--ippattern '10.189.%d.2'",result['services']['checker']['command'][-1])
        self.assertTrue(all(row.get('external') for key,row in result['volumes'].items() if key not in plan.MANAGED_VOLUMES))
        self.assertEqual(plan.MANAGED_VOLUMES,{'pgdata':512,'staticfiles':128})

    def test_only_participant_roles_exposed_on_private_game_network_and_no_host_ports(self):
        result=self.configuration();services=result['services']
        self.assertEqual(result['networks']['game'],dict(external=True,name=self.project+'_game'))
        self.assertEqual(result['networks']['backend'],dict(external=True,name=self.project+'_backend'))
        for name in ('db','web','controller','init'):self.assertNotIn('game',services[name].get('networks',{}))
        self.assertFalse(any(s.get('ports') for s in services.values()))
        command=services['submission']['command']
        self.assertEqual(command[command.index('--teamregex')+1],r'^10\.189\.(1|2)\.254$')
        self.assertEqual(command[command.index('--listen')+1],'10.189.0.10:6666')

    def test_unexpected_roles_storage_image_public_ports_and_identity_fail_closed(self):
        mutations=[lambda c:c['services'].update(extra={}),
            lambda c:c['services']['team1'].update(image='unapproved'),
            lambda c:c['services']['web'].update(ports=['8080:8080']),
            lambda c:c['volumes'].update(extra={})]
        for mutate in mutations:
            candidate=copy.deepcopy(self.game);mutate(candidate)
            with self.assertRaises(ValueError):plan.compose(candidate,self.policy,self.workspace,self.project,game.LABEL)
        candidate=copy.deepcopy(self.original);candidate['network_guard_required']=True
        with self.assertRaises(ValueError):plan.policy(candidate,self.project)

    def test_composition_does_not_mutate_accepted_input(self):
        before=copy.deepcopy((self.game,self.workspace,self.original))
        self.configuration();self.assertEqual((self.game,self.workspace,self.original),before)


if __name__=='__main__':unittest.main()
