"""Boundaries of the pending two-peer combined rehearsal; no cloud access."""
import ast
import copy
import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('participant_stack_test',INFRA/'pilot/native_participant_stack.py')
trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)


class ParticipantStack(unittest.TestCase):
    def test_native_theme_install_copies_assets_and_changes_only_participant_proxy(self):
        import shutil
        import generate
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d);bundle=stage/'bundle';bundle.mkdir()
            shutil.copyfile(INFRA/'participant_theme.py',bundle/'participant_theme.py')
            shutil.copytree(INFRA/'participant_ui',bundle/'participant_ui')
            config=stage/'test-project/config';config.mkdir(parents=True)
            original=generate.compose(2,'test-project',19091)
            with patch.object(trial,'trusted'):
                result=trial.install_participant_theme(stage,'test-project',original)
            self.assertTrue((config/'participant-ui/guide.html').is_file())
            self.assertIn('/guide/',(config/'participant-nginx.conf').read_text())
            for role in original['services']:
                if role!='participant-web':self.assertEqual(result['services'][role],original['services'][role])
            for key in ('image','read_only','user','networks'):
                self.assertEqual(result['services']['participant-web'][key],original['services']['participant-web'][key])
            with patch.object(trial,'trusted'),self.assertRaises(ValueError):
                trial.install_participant_theme(stage,'test-project',original)

    def test_theme_bundle_paths_allow_only_explicit_single_level_assets(self):
        for name in ('participant_theme.py','participant_ui/index.html','participant_ui/guide.html',
                     'participant_ui/main.conf','templates/event_settings.py'):
            self.assertEqual(trial.bundle_member_name(name),name)
        for name in ('../key','participant_ui/../key','/etc/passwd','participant_ui/..',
                     'participant_ui/nested/index.html','participant_ui\\index.html'):
            with self.subTest(name=name),self.assertRaises(ValueError):trial.bundle_member_name(name)

    def state(self):
        return dict(token='012345abcdef',project='silverhill-rehearsal-native-012345abcdef',
            unit='silverhill-participant-012345abcdef',originals=[f'{n:064x} old-container-{n} exited' for n in range(46)],
            names={r:'sh-p-012345abcdef-'+r for r in ('gw','under','c1','c2')})

    def test_stage_identity_cannot_select_foreign_unit_or_original_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'participant-012345abcdef';stage.mkdir();path=stage/'state.json'
            state=self.state()
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'):
                path.write_text(json.dumps(state));self.assertEqual(trial.state_at(stage),state)
                for key,value in (('unit','sshd'),('project','old-ctfd'),('token','different'),('originals',['bad']*46),('names',{'gw':'foreign'})):
                    bad=copy.deepcopy(state);bad[key]=value;path.write_text(json.dumps(bad))
                    with self.subTest(key=key),self.assertRaises(ValueError):trial.state_at(stage)

    def test_service_has_independent_deadline_group_cleanup_and_no_power_commands(self):
        stage=trial.ROOT/'participant-012345abcdef'
        with patch.object(trial,'state_at',return_value=self.state()):words=trial.service_command(stage)
        self.assertIn('--property=RuntimeMaxSec=480s',words)
        self.assertIn('--property=TimeoutStopSec=180s',words)
        self.assertIn('--property=KillMode=control-group',words)
        self.assertIn('--property=MemoryMax=512M',words)
        self.assertIn('--property=TasksMax=256',words)
        self.assertIn('--property=LimitFSIZE=infinity',words)
        self.assertFalse(any(v.startswith('--property=LimitFSIZE=') and v!='--property=LimitFSIZE=infinity' for v in words))
        self.assertEqual(len([a for a in words if a.startswith('--property=ExecStopPost=')]),1)
        self.assertFalse(any(word in words for word in ('shutdown','reboot','poweroff','sh','bash')))

    def test_existing_original_container_never_reaches_role_based_cleanup(self):
        state=self.state();row=dict(Id=state['originals'][0].split()[0],Name='/old-db',Config={'Labels':{}})
        parts=dict(game=SimpleNamespace(owned=Mock()))
        with self.assertRaisesRegex(ValueError,'Original'):trial.owned_container(row,state,parts,{})
        parts['game'].owned.assert_not_called()

    def test_real_inventory_helper_output_round_trips_into_launcher_without_format_substitution(self):
        spec=importlib.util.spec_from_file_location('participant_real_game_inventory',INFRA/'pilot/native_game_stack.py')
        game=importlib.util.module_from_spec(spec);spec.loader.exec_module(game)
        output='\n'.join(reversed(self.state()['originals']))+'\n'
        with patch.object(game,'docker',return_value=SimpleNamespace(stdout=output)):
            rows=game.inventory()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'participant-012345abcdef';stage.mkdir()
            state=self.state();state['originals']=rows;(stage/'state.json').write_text(json.dumps(state))
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'), \
                    patch.object(trial.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
                trial.launch_service(stage)
            self.assertEqual(run.call_args.args[0][0],'/usr/bin/systemd-run')

    @unittest.skipUnless(hasattr(os,'O_NOFOLLOW'),'Linux no-follow report files')
    def test_bad_inventory_records_failure_before_worker_and_never_launches_service(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'participant-012345abcdef';stage.mkdir();state=self.state()
            state['originals']=[f'{n:064x} exited' for n in range(46)]
            (stage/'state.json').write_text(json.dumps(state))
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'),patch.object(trial.subprocess,'run') as run:
                with self.assertRaisesRegex(ValueError,'ID/name/stopped-state'):trial.launch_service(stage)
            run.assert_not_called();report=json.loads((stage/'report.json').read_text())
            self.assertEqual(report['status'],'failed-before-worker');self.assertFalse(report['worker_started'])
            self.assertFalse(report['service_launch_attempted'])

    def test_duplicate_ids_names_and_active_original_states_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'participant-012345abcdef';stage.mkdir()
            for row in (self.state()['originals'][1], '0'*64+' old-container-1 exited',
                        '0'*64+' old-container-0 running'):
                state=self.state();state['originals'][0]=row;(stage/'state.json').write_text(json.dumps(state))
                with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'):
                    with self.assertRaises(ValueError):trial.state_at(stage)

    def test_canonical_name_requires_exact_project_label_before_validation(self):
        state=self.state();row=dict(Id='f'*64,Name='/silverhill-team001-secretbin',Config={'Labels':{
            trial.LABEL:state['project'],'com.docker.compose.project':'foreign'}})
        base=SimpleNamespace(load=Mock())
        with self.assertRaisesRegex(ValueError,'fixture label'):trial.owned_container(row,state,dict(base=base),{})
        base.load.assert_not_called()

    @unittest.skipUnless(hasattr(os,'O_NOFOLLOW'),'Linux no-follow file operations')
    def test_access_journal_contains_hashes_not_code_or_private_key_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);path=stage/'reviewed.py'
            access=SimpleNamespace(owned={stage:123},owned_files={path:b'private code'},expected={},rpc_inodes={},
                ssh_files={},private_keys={},accounts={},group=None,keys_inode=None,policy=None,reset_image=None,code_installed=True)
            trial.save_access(stage,access);raw=(stage/'access-ownership.json').read_text()
            self.assertNotIn('private code',raw)
            self.assertEqual(json.loads(raw)['owned_files'][str(path)],trial.digest(b'private code'))

    def test_only_real_peer_namespace_is_used_for_ssh_and_sftp_with_strict_host_key(self):
        state=self.state()
        class Parent:
            def __init__(self):
                self.work=Path('/review/access')
            def host(self,words,**kw):return words,kw
        common=SimpleNamespace(USERS={1:('silverhill-team001',18001),2:('silverhill-team002',18002)})
        Access=trial.access_class(dict(Parent=Parent,common=common),Path('/review'),state);access=Access()
        for executable,port in (('/usr/bin/ssh','-p'),('/usr/bin/sftp','-P')):
            words,_=access.host([executable,port,'22222','-o','StrictHostKeyChecking=yes','-o',
                'UserKnownHostsFile='+str(access.work/'known_hosts'),'silverhill-team002@127.0.0.1'])
            self.assertEqual(words[:4],['/usr/sbin/ip','netns','exec',state['names']['c2']])
            self.assertIn('silverhill-team002@10.189.0.254',words);self.assertIn('2222',words)
            self.assertIn('StrictHostKeyChecking=yes',words)
            self.assertIn('UserKnownHostsFile='+str(access.work/'vpn_known_hosts'),words)

    def test_participant_http_and_submission_execute_in_exact_peer_not_container(self):
        with patch.object(trial,'call',return_value=SimpleNamespace(stdout='real result')) as call:
            self.assertEqual(trial.participant_request(self.state(),1,'print(1)','fixture'),'real result')
        words=call.call_args.args[0]
        self.assertEqual(words[:4],['/usr/sbin/ip','netns','exec',self.state()['names']['c1']])
        self.assertEqual(call.call_args.kwargs['input'],'fixture')

    def test_workspace_control_uses_installed_socket_client_and_respects_admission_delay(self):
        access=SimpleNamespace(ssh=Mock(return_value=SimpleNamespace(stdout='actual result')));last={1:10}
        with patch.object(trial.time,'monotonic',side_effect=[10.5,12]),patch.object(trial.time,'sleep') as sleep:
            self.assertEqual(trial.workspace_action(access,1,'start',last),'actual result')
        sleep.assert_called_once();self.assertAlmostEqual(sleep.call_args.args[0],.6)
        access.ssh.assert_called_once_with(1,body='set -e\nsilverhill start secretbin\nexit\n')
        self.assertEqual(last[1],12)
        access.ssh.reset_mock()
        with self.assertRaises(ValueError):trial.workspace_action(access,1,'arbitrary command',last)
        access.ssh.assert_not_called()

    def test_workspace_control_propagates_failure_without_success_substitution(self):
        access=SimpleNamespace(ssh=Mock(side_effect=RuntimeError('real control error')));last={}
        with patch.object(trial.time,'monotonic',return_value=20),self.assertRaisesRegex(RuntimeError,'real control error'):
            trial.workspace_action(access,2,'reset-source',last)
        self.assertEqual(last[2],20)

    @unittest.skipUnless(sys.platform=='linux','Linux resource limits')
    def test_host_admin_precheck_refuses_finite_soft_or_hard_file_limit(self):
        import resource
        for limits in ((2097152,2097152),(2097152,resource.RLIM_INFINITY)):
            with patch.object(resource,'getrlimit',return_value=limits):
                with self.assertRaisesRegex(ValueError,'account-management'):trial.host_admin_file_limit()
        with patch.object(resource,'getrlimit',return_value=(resource.RLIM_INFINITY,resource.RLIM_INFINITY)):
            self.assertEqual(trial.host_admin_file_limit(),'unlimited-for-trusted-host-administration')

    @unittest.skipUnless(sys.platform=='linux','Linux SIGXFSZ and sparse files')
    def test_uid_indexed_host_write_reproduces_sigxfsz_and_succeeds_without_shared_cap(self):
        # Use only disposable files, never the host passwd/shadow/login records.
        code=r'''import os,resource,signal,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGXFSZ,signal.SIG_DFL)
if sys.argv[2]=='capped':resource.setrlimit(resource.RLIMIT_FSIZE,(2097152,2097152))
else:
 assert resource.getrlimit(resource.RLIMIT_FSIZE)==(resource.RLIM_INFINITY,resource.RLIM_INFINITY)
with open(sys.argv[1],'wb',buffering=0) as out:
 out.seek(18001*292);out.write(bytes(292))
'''
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic-account-records'
            failed=subprocess.run([sys.executable,'-I','-B','-c',code,str(path),'capped'],capture_output=True,timeout=5)
            self.assertEqual(failed.returncode,-signal.SIGXFSZ)
            succeeded=subprocess.run([sys.executable,'-I','-B','-c',code,str(path),'normal'],capture_output=True,timeout=5)
            self.assertEqual(succeeded.returncode,0,succeeded.stderr.decode())
            self.assertEqual(path.stat().st_size,18002*292)
            self.assertLessEqual(path.stat().st_blocks*512,16384)

    def test_preflight_checks_all_loaded_platform_content_before_worker_mutations(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle=Path(directory);game=SimpleNamespace(IMAGES={'app':'sha256:loaded'})
            (bundle/'platform-images.json').write_text(json.dumps({'roles':{'app':{'rootfs_diff_ids':['frozen-layer']}}}))
            base=dict(Id='sha256:loaded',Architecture='arm64',Os='linux',RootFS={'Layers':['frozen-layer']})
            with patch.object(trial,'docker',return_value=SimpleNamespace(stdout=json.dumps([base]))):
                trial.verify_platform_images(game,bundle)
            for key,value in (('Id','different'),('Architecture','amd64'),('RootFS',{'Layers':['different-layer']})):
                bad=dict(base);bad[key]=value
                with patch.object(trial,'docker',return_value=SimpleNamespace(stdout=json.dumps([bad]))):
                    with self.assertRaisesRegex(ValueError,'content differs'):trial.verify_platform_images(game,bundle)

    def test_both_internal_bridges_are_created_before_guard_and_verified_empty(self):
        state=self.state();mapping=SimpleNamespace(BACKEND='10.190.0.0/24',GAME='10.189.0.0/16')
        calls=[]
        def docker(words,**kw):
            calls.append(words)
            if words[:2]==['network','inspect']:
                role=words[-1].removeprefix(state['project']+'_');backend=role=='backend'
                row=dict(Name=words[-1],Driver='bridge',Internal=True,EnableIPv6=False,Containers={},
                    IPAM={'Config':[dict(Subnet=mapping.BACKEND if backend else mapping.GAME,Gateway='10.190.0.1' if backend else '10.189.0.1')]},
                    Options={'com.docker.network.bridge.name':('sh-b' if backend else 'sh-p')+state['token'][:10]},
                    Labels={trial.LABEL:state['project']})
                return SimpleNamespace(stdout=json.dumps([row]))
            return SimpleNamespace(stdout='created')
        with patch.object(trial,'docker',side_effect=docker):
            result=trial.create_private_networks(dict(mapping=mapping),state)
        created=[w for w in calls if w[:2]==['network','create']]
        self.assertEqual([w[-1] for w in created],[state['project']+'_backend',state['project']+'_game'])
        self.assertTrue(all('--internal' in w for w in created));self.assertEqual(result['Name'],state['project']+'_game')

    def test_phase_guard_failure_is_logged_and_not_downgraded_or_repaired(self):
        guard=SimpleNamespace(verify=Mock(side_effect=ValueError('priority: ip6tables FORWARD')),
                              hook_diagnostics=Mock(return_value=[{'parent':'FORWARD'}]))
        report={}
        with tempfile.TemporaryDirectory() as directory,patch.object(trial,'write') as write:
            stage=Path(directory)
            with self.assertRaisesRegex(ValueError,'ip6tables FORWARD'):
                trial.guard_checkpoint(guard,{},stage,report,'after database startup')
        self.assertNotIn('network_guard_checkpoints',report)
        self.assertEqual(write.call_args.args[1]['checkpoint'],'after database startup')
        self.assertEqual(report['network_guard_diagnostic'],str(stage/'guard-hooks-before-cleanup.json'))

    def test_embedded_submission_program_parses_and_rejects_truncated_connection(self):
        tree=ast.parse((INFRA/'pilot/native_participant_stack.py').read_text())
        program=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='sender' for t in n.targets))
        ast.parse(program)
        self.assertIn("('10.189.0.10',6666)",program)
        self.assertIn("read(b'\\n\\n')",program)
        self.assertIn("raise EOFError('Submission closed')",program)
        self.assertIn('if len(out)>4096',program)

    def test_changed_owned_code_refuses_hydration_before_cleanup(self):
        class Parent:
            def __init__(self,*args):pass
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);root=stage/'trusted-code';root.mkdir();path=root/'core.py';path.write_bytes(b'changed')
            value=dict(owned={str(root):root.stat().st_ino},rpc_inodes={},ssh_files={},private_keys={},
                       owned_files={str(path):trial.digest(b'original')})
            (stage/'access-ownership.json').write_text(json.dumps(value))
            base=SimpleNamespace(ROOT=root,CLIENT=stage/'etc/client',RPC=stage/'rpc',LOCKS=stage/'locks')
            common=SimpleNamespace(KEYS=stage/'keys',SUDOERS=stage/'sudoers')
            parts=dict(Parent=Parent,common=common,base=base,raw={},store=object())
            with patch.object(trial,'trusted'):
                with self.assertRaisesRegex(ValueError,'changed; preserve'):trial.hydrate(stage,self.state(),parts)
            self.assertEqual(path.read_bytes(),b'changed')

    def test_unexpected_cleanup_directory_is_refused(self):
        class Parent:
            def __init__(self,*args):pass
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);foreign=stage.parent/'foreign-state'
            value=dict(owned={str(foreign):123},rpc_inodes={},ssh_files={},private_keys={},owned_files={})
            (stage/'access-ownership.json').write_text(json.dumps(value))
            base=SimpleNamespace(ROOT=stage/'code',CLIENT=stage/'etc/client',RPC=stage/'rpc',LOCKS=stage/'locks')
            common=SimpleNamespace(KEYS=stage/'keys',SUDOERS=stage/'sudoers')
            with patch.object(trial,'trusted'):
                with self.assertRaisesRegex(ValueError,'cleanup path'):
                    trial.hydrate(stage,self.state(),dict(Parent=Parent,common=common,base=base,raw={},store=object()))


if __name__=='__main__':unittest.main()
