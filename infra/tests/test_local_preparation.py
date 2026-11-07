"""Fast offline enrollment/access-boundary checks. No Docker, AWS, real keys or network."""
import copy
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import storage
import generate
import peers
import roster
import ssh_gate
import team_access
import workspaces
import reset_source


class LocalPreparation(unittest.TestCase):
    def setUp(self):
        network_patch=patch.object(team_access,'load_network_guard')
        self.network_loader=network_patch.start();self.addCleanup(network_patch.stop)
        storage_patch = patch.object(team_access, 'load_storage')
        self.storage_loader = storage_patch.start()
        self.addCleanup(storage_patch.stop)
        self.scratch = tempfile.TemporaryDirectory(prefix='silverhill-local-tests-')
        self.root = Path(self.scratch.name).resolve()
        if self.root.parent != Path(tempfile.gettempdir()).resolve():
            raise RuntimeError('Unexpected test temporary directory')
        self.addCleanup(self.scratch.cleanup)

    def counts(self):
        # Synthetic distribution totalling 70 teams/144 devices; not the real registration roster.
        return roster.normalize([{'team':n,'devices':1 if n==1 else 6 if n==70 else 3 if n==69 else 2}
                                 for n in range(1,71)])

    def plan(self):
        enrollment=self.root/'roster.json'
        enrollment.write_text(json.dumps({'teams':[{'team':k,'devices':v} for k,v in self.counts().items()]}))
        specs=self.root/'services.json'
        specs.write_text(json.dumps({'services':[dict(slug=name,image='sha256:'+'a'*64,
            command=['python','/workspace/server.py'],port=8080+i,memory_mib=128,cpus=.25)
            for i,name in enumerate(['notes','store'])]}))
        out=self.root/'planned'
        with redirect_stdout(io.StringIO()):
            workspaces.prepare(enrollment,specs,out,'challenge-a',1,70)
        return out,json.loads((out/'access-policy.json').read_text())

    def good_container(self,policy,selected,team='70',service='notes'):
        return {'Name':'/'+selected['container'],'Image':selected['image'],'State':{'Running':True},
            'Config':{'User':'1000:1000','Labels':{'silverhill.kind':'team-service','silverhill.team':team,'silverhill.service':service}},
            'HostConfig':{'Runtime':'runsc','Privileged':False,'ReadonlyRootfs':True,'CapDrop':['ALL'],
                'CapAdd':None,'SecurityOpt':['no-new-privileges:true'],'Memory':128*1024*1024,
                'PidsLimit':64,'NanoCpus':250000000,'Dns':['127.0.0.1']},
            'NetworkSettings':{'Networks':{policy['network']:{}}},
            'Mounts':[{'Type':'volume','Destination':dest,'Name':selected[key],'RW':True} for dest,key in
                      [('/workspace','source_volume'),('/data','data_volume')]]}

    def test_variable_roster_total(self):
        counts=self.counts()
        self.assertEqual((len(counts),sum(counts.values()),counts[1],counts[70]),(70,144,1,6))

    def test_reject_ambiguous_or_out_of_bounds_rosters(self):
        for rows in [[{'team':1,'devices':1},{'team':1,'devices':2}],
                     [{'team':1,'devices':1},{'team':3,'devices':2}],
                     [{'team':1,'devices':True},{'team':2,'devices':1}],
                     [{'team':1,'devices':7},{'team':2,'devices':1}],
                     [{'team':n,'devices':1} for n in range(1,252)]]:
            with self.subTest(rows=rows[:2]),self.assertRaises(ValueError): roster.normalize(rows)

    def test_eighty_teams_and_submission_identity(self):
        configuration=generate.compose(80,'silverhill-rehearsal-test',19091)
        self.assertEqual(len([key for key in configuration['services'] if re.fullmatch(r'team\d+',key)]),80)
        command=configuration['services']['submission']['command']
        identity=re.compile(command[command.index('--teamregex')+1])
        self.assertEqual(identity.fullmatch('10.78.80.254').group(1),'80')
        self.assertIsNone(identity.fullmatch('10.78.81.254'))
        with self.assertRaises(ValueError): generate.compose(251,'bad',19091)

    def test_gateway_bounds_include_eighty_and_ninety_nine_not_two_hundred_fifty_one(self):
        self.assertEqual(roster.gateway_namespace('sh-gateway-80'),'sh-gateway-80')
        self.assertEqual(roster.gateway_namespace('sh-gateway-250'),'sh-gateway-250')
        for value in ['sh-gateway-251','sh-gateway-080','sh-gateway-0','other-70']:
            with self.assertRaises(ValueError): roster.gateway_namespace(value)

    def test_only_actual_device_configs_created_and_no_overwrite(self):
        out=self.root/'private'
        counter=iter(range(1000))
        def synthetic_keys():
            n=next(counter)
            return f'NOT_A_REAL_PRIVATE_KEY_{n}',f'NOT_A_REAL_PUBLIC_KEY_{n}'
        with patch.object(peers,'keypair',side_effect=synthetic_keys), \
             patch.object(peers.subprocess,'check_output',return_value='NOT_A_REAL_PSK'),redirect_stdout(io.StringIO()):
            peers.generate(out,'example.invalid:51820',counts=self.counts())
            self.assertEqual(len(list(out.glob('team*/device*.conf'))),144)
            self.assertTrue((out/'team70/device06.conf').is_file())
            self.assertFalse((out/'team01/device02.conf').exists())
            self.assertIn('AllowedIPs = 10.79.70.6/32',(out/'server.wg.conf').read_text())
            with self.assertRaises(FileExistsError): peers.generate(out,'example.invalid:51820',counts=self.counts())

    def test_two_services_keep_each_teams_storage_and_limits_separate(self):
        out,policy=self.plan()
        configuration=json.loads((out/'compose.yaml').read_text())
        self.assertEqual(len(configuration['services']),140)
        self.assertEqual(len(configuration['volumes']),280)
        storage_plan=json.loads((out/'storage-plan.json').read_text())
        self.assertEqual(len(storage_plan['volumes']),280)
        self.assertEqual(storage.total_mib(storage_plan),26880)
        self.assertTrue(policy['storage_required'])
        self.assertEqual(json.loads((out/'plan.json').read_text())['actual_devices'],144)
        for item in configuration['services'].values():
            self.assertEqual(item['runtime'],'runsc')
            self.assertEqual(item['user'],'1000:1000')
            self.assertEqual(item['restart'],'no')
            self.assertNotIn('ports',item)
        with self.assertRaises(ValueError): team_access.target(policy,'70','unknown')

    def test_placeholder_images_fail_before_writing(self):
        source=Path(__file__).parents[1]/'examples/services.example.json'
        with self.assertRaises(ValueError): workspaces.service_specs(source)

    def test_no_host_shell_arguments_or_team_override(self):
        self.assertEqual(ssh_gate.request('shell notes'),['shell','notes'])
        for value in ['bash','shell notes;id','shell notes --team 1','logs $(id)',
                      'shell notes\nrestart store','shell --privileged','sh -c whoami']:
            with self.subTest(value=value),self.assertRaises(ValueError): ssh_gate.request(value)
        self.assertEqual(team_access.caller_team(12345,'silverhill-team070'),'70')
        with self.assertRaises(ValueError): team_access.caller_team(0,'silverhill-team070')

    def test_runtime_cross_team_and_host_mount_changes_are_rejected(self):
        _,policy=self.plan(); selected=team_access.target(policy,'70','notes')
        policy['participant_access_enabled']=True
        original=self.good_container(policy,selected)
        team_access.validate_container(original,selected,policy,'70','notes')
        bad=[]
        for field,value in [('Runtime','runc'),('Privileged',True),('ReadonlyRootfs',False),('Memory',0),('NanoCpus',0)]:
            item=copy.deepcopy(original); item['HostConfig'][field]=value; bad.append(item)
        item=copy.deepcopy(original); item['Config']['Labels']['silverhill.team']='1'; bad.append(item)
        item=copy.deepcopy(original); item['Mounts'][0]['Name']='silverhill-team001-notes-source'; bad.append(item)
        item=copy.deepcopy(original); item['Mounts'][0]['RW']=False; bad.append(item)
        item=copy.deepcopy(original); item['Mounts'].append(copy.deepcopy(item['Mounts'][0])); bad.append(item)
        item=copy.deepcopy(original); item['Mounts'].append({'Type':'bind','Destination':'/host','Source':'/'}); bad.append(item)
        item=copy.deepcopy(original); item['NetworkSettings']['Networks']['backend']={}; bad.append(item)
        item=copy.deepcopy(original); item['HostConfig']['Dns']=['8.8.8.8']; bad.append(item)
        for item in bad:
            with self.assertRaises(ValueError): team_access.validate_container(item,selected,policy,'70','notes')
        with patch.object(team_access.subprocess,'check_output',return_value=json.dumps(bad[0]).join(['[',']']).encode()), \
             patch.object(team_access.subprocess,'run') as execute:
            with self.assertRaises(ValueError): team_access.execute(policy,selected,'70','notes','shell')
            execute.assert_not_called()

    def test_shell_runs_as_app_user_inside_only_own_container(self):
        _,policy=self.plan(); selected=team_access.target(policy,'70','notes')
        policy['participant_access_enabled']=True
        with patch.object(team_access.subprocess,'check_output',return_value=json.dumps([self.good_container(policy,selected)]).encode()), \
             patch.object(team_access.subprocess,'run') as execute,patch.object(team_access.sys.stdin,'isatty',return_value=False):
            team_access.execute(policy,selected,'70','notes','shell')
            args=execute.call_args.args[0]
            self.assertEqual(args[-1],'/bin/sh')
            self.assertEqual(args[args.index('--user')+1],'1000:1000')
            self.assertIn(selected['container'],args)
            self.assertNotIn('--privileged',args)
            self.storage_loader.assert_called_once_with(Path(policy['storage_state']))
            self.storage_loader.return_value.verify.assert_called_once_with(
                {selected['source_volume'],selected['data_volume']})

    def test_prepared_policy_cannot_open_participant_access(self):
        _,policy=self.plan(); selected=team_access.target(policy,'70','notes')
        with patch.object(team_access.subprocess,'check_output') as inspect:
            with self.assertRaisesRegex(ValueError,'disabled'):
                team_access.execute(policy,selected,'70','notes','shell')
            inspect.assert_not_called()

    def test_reset_restores_code_without_touching_data(self):
        seed=self.root/'seed'; source=self.root/'workspace'; data=self.root/'data'
        for folder in [seed,source,data]: folder.mkdir()
        (seed/'app.py').write_text('original')
        (source/'app.py').write_text('patched')
        (source/'extra.py').write_text('extra')
        (data/'keep.txt').write_text('persistent-data')
        with patch.object(reset_source.os,'chown',create=True): reset_source.restore(seed,source)
        self.assertEqual((source/'app.py').read_text(),'original')
        self.assertFalse((source/'extra.py').exists())
        self.assertEqual((data/'keep.txt').read_text(),'persistent-data')

    def test_restart_rate_limit_prevents_docker_action(self):
        _,policy=self.plan(); selected=team_access.target(policy,'70','notes')
        lock=io.StringIO('99'); locking=Mock(LOCK_EX=1,LOCK_NB=2)
        with patch.object(team_access.time,'time',return_value=100),patch.object(team_access.subprocess,'run') as execute:
            with self.assertRaises(ValueError): team_access.mutate(policy,selected,selected['container'],'restart',lock,locking)
            execute.assert_not_called()

    def test_reset_helper_headroom_keeps_data_unmounted_and_app_stopped_after_failure(self):
        _,policy=self.plan(); selected=team_access.target(policy,'70','notes')
        locking=Mock(LOCK_EX=1,LOCK_NB=2)
        calls=[]
        def docker(args,**kwargs):
            calls.append(args)
            if '--attach' in args:
                raise subprocess.CalledProcessError(2,args)
            return Mock(returncode=0)
        with patch.object(team_access,'trusted'),patch.object(team_access,'remove_reset_helper') as cleanup, \
             patch.object(team_access.subprocess,'run',side_effect=docker):
            with self.assertRaises(subprocess.CalledProcessError):
                team_access.mutate(policy,selected,selected['container'],'reset-source',io.StringIO(),locking)
        helper=next(args for args in calls if 'create' in args)
        # Real gVisor startup exceeded 32 host thread slots; retain a finite tested ceiling.
        self.assertEqual(helper[helper.index('--pids-limit')+1],'64')
        self.assertEqual(helper[helper.index('--runtime')+1],'runsc')
        self.assertEqual(helper[helper.index('--network')+1],'none')
        self.assertEqual(helper[helper.index('--memory')+1],'128m')
        mounts=[helper[index+1] for index,value in enumerate(helper) if value=='--mount']
        self.assertEqual([value for value in mounts if value.startswith('type=volume,')],
                         [f'type=volume,src={selected["source_volume"]},dst=/workspace'])
        self.assertNotIn(selected['data_volume'],' '.join(helper))
        self.assertNotIn(team_access.DOCKER+['start',selected['container']],calls)
        self.assertEqual(cleanup.call_count,2)


if __name__=='__main__': unittest.main()
