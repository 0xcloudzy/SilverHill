"""Real-worker pilot preparation guards; no Docker, cloud or global path mutation."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

INFRA=Path(__file__).resolve().parents[1]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


pilot=load('native_service_controls_tests',INFRA/'pilot/native_service_controls.py')
shell=load('native_service_controls_shell_tests',INFRA/'workspace_shell.py')
broker=load('native_service_controls_broker_tests',INFRA/'team_access.py')


class NativeServiceControls(unittest.TestCase):
    def test_policy_uses_real_broker_mappings_bounded_storage_and_no_network(self):
        policy=pilot.make_policy('sha256:'+'a'*64,shell)
        self.assertEqual(policy['network'],'none');self.assertFalse(policy['network_guard_required'])
        self.assertTrue(policy['storage_required']);self.assertTrue(policy['workspace_access_enabled'])
        for team in ('1','2'):
            item=broker.target(policy,team,'secretbin');shell.selection(policy,team)
            self.assertEqual(item['data_volume'],f'silverhill-team{int(team):03}-secretbin-data')
            self.assertNotIn(item['data_volume'],shell.mounts(policy,team).values())
        with self.assertRaises(ValueError):broker.target(policy,'1','unknown')

    def test_reset_image_requires_root_default_unchanged_layers_and_bounded_entrypoint(self):
        token='a'*16;base={'RootFS':{'Layers':['sha256:base']}}
        image={'Architecture':'arm64','Os':'linux','RootFS':copy.deepcopy(base['RootFS']),
            'Config':{'User':'0:0','Entrypoint':pilot.SUPERVISOR,
                'Cmd':['python','-I','-B','/reset_source.py'],'Labels':{pilot.LABEL:token}}}
        pilot.verify_reset(image,base,token)
        for field,value in [('User','1000:1000'),('Volumes',{'/data':{}}),('Entrypoint',[])]:
            changed=copy.deepcopy(image);changed['Config'][field]=value
            with self.assertRaises(ValueError):pilot.verify_reset(changed,base,token)
        changed=copy.deepcopy(image);changed['RootFS']['Layers'].append('foreign')
        with self.assertRaises(ValueError):pilot.verify_reset(changed,base,token)
        with self.assertRaises(ValueError):pilot.reset_dockerfile('bad\nRUN unwanted')

    def test_supervisor_executes_real_child_with_exact_arguments(self):
        arguments=['argument with spaces','literal;value']
        result=subprocess.run([sys.executable,*pilot.SUPERVISOR[1:],sys.executable,'-I','-B','-c',
            'import json,sys;print(json.dumps(sys.argv[1:]))',*arguments],
            check=True,capture_output=True,text=True,timeout=5)
        self.assertEqual(json.loads(result.stdout),arguments)

    def test_supervisor_reports_real_child_failure(self):
        result=subprocess.run([sys.executable,*pilot.SUPERVISOR[1:],sys.executable,'-I','-B','-c',
            'import sys;sys.exit(7)'],capture_output=True,text=True,timeout=5)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('exit status 7',result.stderr)

    def test_cleanup_identity_rejects_other_containers_and_reset_targets(self):
        name='silverhill-team001-secretbin-reset-helper';image='sha256:'+'a'*64
        info={'Name':'/'+name,'Image':image,'Config':{'Labels':{'silverhill.kind':'reset-helper',
            'silverhill.target':'silverhill-team001-secretbin'}}}
        pilot.ownership(info,name,image,'token',True)
        for field,value in [('Name','/foreign'),('Image',pilot.APP)]:
            changed=copy.deepcopy(info);changed[field]=value
            with self.assertRaises(ValueError):pilot.ownership(changed,name,image,'token',True)
        info['Config']['Labels']['silverhill.target']='silverhill-team002-secretbin'
        with self.assertRaises(ValueError):pilot.ownership(info,name,image,'token',True)

    def test_manifest_refuses_helper_edits_and_extra_paths_before_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);hashes={}
            for name in pilot.FILES:
                source=INFRA/('pilot/'+name if name=='native_workspace_files.py' else name)
                raw=source.read_bytes();(root/name).write_bytes(raw);hashes[name]=pilot.digest(raw)
            (root/'manifest.json').write_text(json.dumps({'schema':1,'files':hashes}))
            self.assertEqual(set(pilot.bundle(root)),pilot.FILES)
            (root/'team_access.py').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Frozen helper changed'):pilot.bundle(root)
            hashes['../foreign.py']='a'*64
            (root/'manifest.json').write_text(json.dumps({'schema':1,'files':hashes}))
            with self.assertRaisesRegex(ValueError,'manifest'):pilot.bundle(root)

    def test_owned_code_cleanup_supports_partial_install_but_preserves_foreign_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'code';instance=pilot.Pilot('token',Path(tmp),{},Mock())
            with patch.object(pilot,'ROOT',root),patch.object(pilot,'trusted'):
                instance.own_dir(root);instance.put(root/'known.py',b'frozen')
                foreign=root/'unrelated.txt';foreign.write_bytes(b'preserve')
                with self.assertRaisesRegex(ValueError,'Unexpected'):instance.remove_owned_tree(root)
                self.assertEqual(foreign.read_bytes(),b'preserve');self.assertTrue((root/'known.py').exists())
                foreign.unlink();instance.remove_owned_tree(root)
                self.assertFalse(root.exists())

    def test_seed_transport_preserves_exact_bytes(self):
        instance=pilot.Pilot('token',Path('/reviewed'),{},Mock())
        raw=b'frozen\r\nsource\r\n';instance.command=Mock(return_value=subprocess.CompletedProcess([],0,raw,b''))
        instance.info=Mock(return_value={'State':{'Running':False,'ExitCode':0}});instance.remove=Mock()
        self.assertEqual(instance.one_shot('seed',binary=True),raw)
        self.assertTrue(instance.command.call_args.kwargs['binary'])

    def test_rpc_obeys_listener_per_team_interval(self):
        instance=pilot.Pilot('token',Path('/reviewed'),{},Mock());instance.last_request[1]=100
        instance.command=Mock(return_value=subprocess.CompletedProcess([],0,'status',''))
        with patch.object(pilot.time,'monotonic',return_value=100),patch.object(pilot.time,'sleep') as sleep:
            self.assertEqual(instance.rpc(1,'status'),'status')
            self.assertAlmostEqual(sleep.call_args.args[0],1.1)

    def test_image_build_failure_retains_log_before_any_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            instance=pilot.Pilot('a'*16,Path(tmp),{},Mock())
            instance.command=Mock(side_effect=[subprocess.CompletedProcess([],1,'','not found'),
                subprocess.CompletedProcess([],1,'build context','builder failed')])
            with self.assertRaisesRegex(ValueError,'reset image build failed'):instance.build_reset()
            self.assertIn('builder failed',(Path(tmp)/'reset-build.log').read_text())
            self.assertFalse(instance.code_installed);self.assertIsNone(instance.reset_image)
            self.assertEqual(instance.expected,{})

    def test_cleanup_removes_reset_writers_before_apps_and_workspaces(self):
        instance=pilot.Pilot('token',Path('/reviewed'),{},Mock());instance.stop_daemon=Mock()
        instance.expected={'silverhill-team001-workspace':(pilot.SHELL,False),
            'silverhill-team001-secretbin':(pilot.APP,False),'silverhill-team001-secretbin-reset-helper':('root-image',True)}
        instance.command=Mock(return_value=subprocess.CompletedProcess([],0,'',''));instance.remove=Mock()
        instance.cleanup(set())
        self.assertEqual([call.args[0] for call in instance.remove.call_args_list],
            ['silverhill-team001-secretbin-reset-helper','silverhill-team001-secretbin','silverhill-team001-workspace'])

    def test_wrong_host_stops_before_bundle_or_docker(self):
        with patch.object(sys,'argv',['pilot','--expected-host','reviewed','--apply']), \
                patch.object(pilot.sys,'platform','linux'),patch.object(pilot.os,'geteuid',return_value=0,create=True), \
                patch.object(pilot.platform,'machine',return_value='aarch64'),patch.object(pilot.socket,'gethostname',return_value='other'), \
                patch.object(pilot,'bundle') as bundle,patch.object(pilot.subprocess,'run') as run:
            with self.assertRaisesRegex(ValueError,'host required'):pilot.main()
            bundle.assert_not_called();run.assert_not_called()


if __name__=='__main__':unittest.main()
