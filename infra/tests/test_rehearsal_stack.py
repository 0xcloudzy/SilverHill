import copy
import hashlib
import json
import sys
import tempfile
import subprocess
import os
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import rehearsal_prepare
import rehearsal_stack
import native_multi_service
import test_rehearsal_prepare as previous


class Stack(unittest.TestCase):
    def test_smaller_fresh_data_profile_and_declared_ports_override_image_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root)
            out=root/'silverhill-rehearsal-multi-123456abcdef'
            result=rehearsal_stack.prepare(review,out,data_mib=64)
            self.assertEqual(result['new_storage_mib'],512)
            self.assertTrue(all(v['size_mib']==64 for v in json.loads((out/'storage-plan.json').read_text())['volumes']))
            cfg=json.loads((out/'compose.yaml').read_text())
            policy=json.loads((out/'access-policy.json').read_text())
            for services in policy['teams'].values():
                for row in services.values():
                    env=cfg['services'][row['container']]['environment']
                    self.assertEqual(env['PORT'],str(row['port']))
                    self.assertEqual(env['DATA_DIR'],'/data')
                    self.assertEqual(env['HOST'],'0.0.0.0')
    @unittest.skipIf(sys.platform=='win32','Requires real Linux executable permission semantics')
    def test_native_checker_permissions_reproduce_denial_then_allow_direct_execution(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d)/'installed';checker=stage/'config/challenges/alpha/checker.py'
            checker.parent.mkdir(parents=True)
            checker.write_text('#!/usr/bin/env python3\nprint("fixture-checker-started")\n')
            checker.chmod(0o644);(stage/'.env').write_text('fixture-only')
            other=stage/'config/other.py';other.write_text('pass\n')
            with self.assertRaises(PermissionError):subprocess.run([str(checker)],check=True,capture_output=True)
            native_multi_service.install_modes(stage,{'services':['alpha']})
            self.assertEqual(subprocess.check_output([str(checker)],text=True).strip(),'fixture-checker-started')
            self.assertEqual(other.stat().st_mode&0o777,0o644)
            self.assertEqual((stage/'.env').stat().st_mode&0o777,0o600)
            self.assertEqual(stage.stat().st_mode&0o777,0o700)

    def test_explicit_reuse_keeps_exact_old_disk_plan_and_refuses_changed_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);prior=root/'silverhill-rehearsal-multi-111111111111'
            rehearsal_stack.prepare(review,prior)
            out=root/'silverhill-rehearsal-multi-222222222222'
            plan=rehearsal_stack.prepare(review,out,reuse_from=prior)
            self.assertEqual(plan['new_storage_mib'],0)
            self.assertEqual(plan['storage_allocation_mib'],768)
            self.assertEqual((out/'storage-plan.json').read_bytes(),(prior/'storage-plan.json').read_bytes())
            policy=json.loads((out/'access-policy.json').read_text())
            self.assertEqual(policy['storage_state'],'/var/lib/silverhill-storage/multi-111111111111/state.json')
            native_multi_service.verify_bundle(out)
            p=prior/'runtime-plan.json';value=json.loads(p.read_text());value['input_sha256']={};p.write_text(json.dumps(value))
            lock=prior/'bundle-lock.json';value=json.loads(lock.read_text());value['runtime-plan.json']=hashlib.sha256(p.read_bytes()).hexdigest();lock.write_text(json.dumps(value))
            rejected=root/'silverhill-rehearsal-multi-333333333333'
            with self.assertRaisesRegex(ValueError,'Retained rehearsal'):rehearsal_stack.prepare(review,rejected,reuse_from=prior)
            self.assertFalse(rejected.exists())

    def test_retained_storage_requires_clean_report_exact_plan_and_never_provisions(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);prior=root/'silverhill-rehearsal-multi-111111111111'
            rehearsal_stack.prepare(review,prior);out=root/'silverhill-rehearsal-multi-222222222222'
            plan=rehearsal_stack.prepare(review,out,reuse_from=prior)
            disk=json.loads((out/'storage-plan.json').read_text());before=['fixture-inventory']
            old={'plan':json.loads((prior/'runtime-plan.json').read_text()),'originals':before,'images':['fixture-image']}
            report=dict(status='failed',cleanup_errors=[],original_inventory_preserved=True,
                        original_host_network_state_restored=True,private_keys_retired=True)
            (prior/'report.json').write_text(json.dumps(report))
            from unittest.mock import Mock
            store=Mock();store.plan=disk
            storage=Mock();storage.Store.load.return_value=store
            r=SimpleNamespace(stage=out,plan=plan,m={'storage':storage},state={'originals':before})
            with patch.multiple(native_multi_service,BASE=root,identity=lambda p:old,images=lambda:['fixture-image']):
                self.assertIs(native_multi_service.select_store(r),store)
                storage.provision.assert_not_called();store.no_containers.assert_called_once();store.verify.assert_called_once()
                report['cleanup_errors']=['fixture cleanup failure'];(prior/'report.json').write_text(json.dumps(report))
                with self.assertRaisesRegex(ValueError,'clean cleanup'):native_multi_service.select_store(r)
                report['cleanup_errors']=[];(prior/'report.json').write_text(json.dumps(report))
                store.plan={}
                with self.assertRaisesRegex(ValueError,'storage state differs'):native_multi_service.select_store(r)
            storage.provision.assert_not_called()

    @unittest.skipIf(sys.platform=='win32','Native source verification includes POSIX symlink handling')
    def test_retained_source_verification_refuses_edits_extra_directories_and_links(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'source';seed=root/'seed';source.mkdir();seed.mkdir()
            for folder in (source,seed):(folder/'server.py').write_text('frozen starter\n')
            code=native_multi_service.SOURCE_VERIFY.replace('assert os.getuid()==1000','assert True')
            code=code.replace("Path('/workspace')",f'Path({source.as_posix()!r})').replace("Path('/seed')",f'Path({seed.as_posix()!r})')
            exec(code,{})
            (source/'server.py').write_text('changed')
            with self.assertRaises(AssertionError):exec(code,{})
            (source/'server.py').write_text('frozen starter\n');(source/'extra').mkdir()
            with self.assertRaises(AssertionError):exec(code,{})
            (source/'extra').rmdir();(source/'link').symlink_to(seed/'server.py')
            with self.assertRaises(AssertionError):exec(code,{})

    @unittest.skipIf(sys.platform=='win32','Private diagnostic writes use POSIX no-follow files')
    def test_failure_diagnostics_survive_unavailable_containers_without_replacing_error(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d);checker=stage/'config/challenges/alpha/checker.py';checker.parent.mkdir(parents=True);checker.write_text('fixture')
            r=object.__new__(native_multi_service.Run);r.stage=stage;r.plan={'services':['alpha']};r.state={}
            r.report={'failure':'original checker failure','last_team_service_checks':[{'status':2}]}
            with patch.object(native_multi_service,'compose',side_effect=subprocess.TimeoutExpired('fixture',8)):
                r.diagnostics()
            result=json.loads((stage/'private-failure-diagnostics.json').read_text())
            self.assertEqual(result['state_error'],'TimeoutExpired');self.assertEqual(result['log_error'],'TimeoutExpired')
            self.assertEqual(result['last_team_service_checks'],[{'status':2}])
            self.assertEqual(r.report['failure'],'original checker failure')

    def test_docker_builtin_null_ipam_and_bridge_subnets_are_distinguished(self):
        networks=[{'Name':'host','Driver':'host','IPAM':{'Config':None}},
                  {'Name':'none','Driver':'null','IPAM':{'Config':None}},
                  {'Name':'game','Driver':'bridge','IPAM':{'Config':[{'Subnet':'10.78.0.0/16'},{'Subnet':'fd00::/64'}]}}]
        actual=native_multi_service.docker_subnets(networks)
        self.assertEqual([str(n) for n in actual],['10.78.0.0/16','fd00::/64'])
        import ipaddress
        self.assertTrue(actual[0].overlaps(ipaddress.ip_network('10.78.3.0/24')))
        for driver in ('bridge','overlay','macvlan','unknown'):
            for configs in (None,[],{},[{}],[{'Subnet':'not-a-subnet'}]):
                with self.subTest(driver=driver,configs=configs),self.assertRaises(ValueError):
                    native_multi_service.docker_subnets([{'Name':'ordinary-network','Driver':driver,'IPAM':{'Config':configs}}])
        with self.assertRaises(ValueError):native_multi_service.docker_subnets([{'Name':'host','Driver':'host','IPAM':None}])

    def review(self,root):
        inputs=previous.Preparation().inputs(root)
        services=json.loads(inputs[1].read_text())
        for row in services['services']:row['command'][-1]='/workspace/server.py'
        inputs[1].write_text(json.dumps(services))
        out=root/'review';rehearsal_prepare.prepare(*inputs,out)
        return out

    def test_all_team_service_pairs_have_separate_checkers_storage_and_stopped_apps(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);out=root/'silverhill-rehearsal-multi-abcdef012345'
            result=rehearsal_stack.prepare(review,out)
            config=json.loads((out/'compose.yaml').read_text());policy=json.loads((out/'access-policy.json').read_text())
            self.assertEqual(result['teams'],[3,4]);self.assertEqual(result['storage_allocation_mib'],768)
            self.assertFalse(policy['participant_access_enabled'])
            self.assertFalse(policy['workspace_access_enabled'])
            for team in (3,4):
                for slug in ('alpha','beta'):
                    name=f'silverhill-team{team:03}-{slug}'
                    self.assertIn(name,config['services'])
                    app=config['services'][name]
                    self.assertEqual(app['runtime'],'runsc');self.assertEqual(app['restart'],'no')
                    self.assertEqual(app['volumes'],[name+'-source:/workspace',name+'-data:/data'])
                    self.assertEqual(config['volumes'][name+'-data'],{'external':True,'name':name+'-data'})
                shell=config['services'][f'silverhill-team{team:03}-workspace']
                self.assertEqual(shell['network_mode'],'none')
                self.assertEqual({v['target'] for v in shell['volumes'] if v['type']=='volume'},
                                 {'/workspace/challenges/alpha','/workspace/challenges/beta'})
            for i,slug in enumerate(('alpha','beta')):
                checker=config['services']['checker-'+slug]
                command=checker['command'][-1]
                self.assertIn('--service '+slug,command)
                self.assertIn(f'10.78.%d.{i+2}',command)
                self.assertIn('/demo/challenges/'+slug+'/checker.py',command)
            self.assertNotIn('team1',config['services']);self.assertNotIn('team2',config['services'])
            self.assertTrue(all(not s.get('ports') for s in config['services'].values()))
            self.assertTrue(all(s.get('pull_policy')=='never' for s in config['services'].values()))
            self.assertNotIn('command',config['services']['db']) # postgres does not have Python
            self.assertEqual(config['services']['web']['command'][:4],['python','-I','-B','/demo/deadline.py'])
            self.assertIn('(3|4)',str(config['services']['submission']['command']))
            self.assertEqual(native_multi_service.verify_bundle(out)['participant_theme'],'terminal-silver-native-scoreboard')
            self.assertIn('sub_filter',(out/'config/participant-nginx.conf').read_text())
            self.assertFalse((out/'config/participant-ui/scoreboard.html').exists())
            self.assertTrue((out/'config/participant-ui/guide.html').is_file())

    def test_changed_checker_refuses_before_output_and_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);out=root/'silverhill-rehearsal-multi-abcdef012345'
            (review/'challenges/alpha/checker/checker.py').write_text('changed')
            with self.assertRaisesRegex(ValueError,'Frozen challenge input'):rehearsal_stack.prepare(review,out)
            self.assertFalse(out.exists())

    def test_bundle_detects_tamper_and_unlisted_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);out=root/'silverhill-rehearsal-multi-abcdef012345'
            rehearsal_stack.prepare(review,out);before=(out/'compose.yaml').read_bytes()
            with self.assertRaises(ValueError):rehearsal_stack.prepare(review,out)
            self.assertEqual(before,(out/'compose.yaml').read_bytes())
            p=out/'unexpected.txt';p.write_text('unexpected')
            with self.assertRaisesRegex(ValueError,'unlisted'):native_multi_service.verify_bundle(out)
            p.unlink();(out/'core/team_access.py').write_text('changed')
            with self.assertRaisesRegex(ValueError,'checksum'):native_multi_service.verify_bundle(out)

    def test_existing_team_range_and_changed_timing_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);p=review/'rehearsal-plan.json';original=json.loads(p.read_text())
            for mutation in (lambda x:x.update(teams=[1,2]),lambda x:x['timing'].update(fixture_hard_deadline_seconds=999999)):
                value=copy.deepcopy(original);mutation(value);p.write_text(json.dumps(value))
                with self.assertRaises(ValueError):rehearsal_stack.verify_inputs(review)

    def test_host_mount_in_review_is_refused_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);p=review/'compose.yaml';value=json.loads(p.read_text())
            next(iter(value['services'].values()))['volumes'].append('/var/run/docker.sock:/var/run/docker.sock')
            p.write_text(json.dumps(value));out=root/'silverhill-rehearsal-multi-abcdef012345'
            with self.assertRaises(ValueError):rehearsal_stack.prepare(review,out)
            self.assertFalse(out.exists())

    def test_cleanup_journal_refuses_unrelated_file_directory_network_and_account(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);stage=root/'silverhill-rehearsal-multi-abcdef012345'
            state=dict(originals=[f'{n:064x} old{n} exited' for n in range(46)],networks={},namespaces={},
                       plan={'teams':[3,4]},owned_files={},keys={},owned_dirs={},accounts=[])
            with patch.multiple(native_multi_service,CORE=root/'core',CLIENT=root/'etc/client',KEYS=root/'keys',SUDOERS=root/'sudoers'):
                native_multi_service.validate_state(stage,state)
                cases=[('owned_files',{str(root/'unrelated'): 'a'*64}),('owned_dirs',{str(root/'unrelated'):123}),
                       ('networks',{'unrelated-network':'a'*64}),('namespaces',{'unrelated-namespace':123}),
                       ('rpc_inodes',{str(root/'unrelated-socket'):123}),
                       ('accounts',[dict(name='old-admin',uid=1000,home='/home/admin')])]
                for field,value in cases:
                    bad=copy.deepcopy(state);bad[field]=value
                    with self.subTest(field=field),self.assertRaises(ValueError):native_multi_service.validate_state(stage,bad)

    def test_original_inventory_must_keep_exact_stopped_identities(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d)/'silverhill-rehearsal-multi-abcdef012345'
            state=dict(originals=['0'*64+' old exited']*46,networks={},namespaces={},plan={'teams':[3,4]},owned_files={},keys={},owned_dirs={},accounts=[])
            with self.assertRaisesRegex(ValueError,'inventory'):native_multi_service.validate_state(stage,state)

    def test_absolute_component_deadline_refuses_expired_clock_before_starting_child(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);script=root/'deadline.py';script.write_text(rehearsal_stack.DEADLINE)
            marker=root/'should-not-exist'
            env=dict(os.environ,SILVERHILL_EXPIRES_UNIX=str(time.time()-1))
            result=subprocess.run([sys.executable,str(script),sys.executable,'-c',f"from pathlib import Path;Path({str(marker)!r}).touch()"],capture_output=True,text=True,env=env,timeout=5)
            self.assertNotEqual(result.returncode,0);self.assertFalse(marker.exists())
            env['SILVERHILL_EXPIRES_UNIX']=str(time.time()+30)
            result=subprocess.run([sys.executable,str(script),sys.executable,'-c',"print('bounded-child-ok')"],capture_output=True,text=True,env=env,timeout=5)
            self.assertEqual(result.returncode,0,result.stderr);self.assertIn('bounded-child-ok',result.stdout)

    @unittest.skipIf(sys.platform=='win32','POSIX no-follow journal; exercised on Linux')
    def test_native_launch_arms_independent_stop_timer_before_scoped_worker(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=self.review(root);bundle=root/'source/silverhill-rehearsal-multi-abcdef012345'
            rehearsal_stack.prepare(review,bundle);plan=json.loads((bundle/'runtime-plan.json').read_text())
            host=SimpleNamespace(trusted=lambda p:None,snapshot=lambda:{'fixture':True},wireguard_plan=lambda:['wireguard'])
            calls=[]
            def call(words,**kw):calls.append(list(map(str,words)));return SimpleNamespace(stdout='',returncode=0)
            originals=[f'{n:064x} old{n} exited' for n in range(46)]
            with patch.multiple(native_multi_service,BASE=root/'installed',
                    preflight=lambda *a:(plan,originals),modules=lambda stage:{'rehearsal_host':host},
                    images=lambda:[],call=call):
                native_multi_service.launch(bundle,'test-host',root/'compose',900)
            self.assertEqual(len(calls),2)
            self.assertIn('--on-active=1080s',calls[0]);self.assertEqual(calls[0][-2:],['stop','sh-multi-abcdef012345'])
            self.assertIn('--property=RuntimeMaxSec=900',calls[1]);self.assertIn('--property=KillMode=control-group',calls[1])
            self.assertTrue(any(w.startswith('--property=ExecStopPost=') and ' cleanup --stage ' in w for w in calls[1]))
            self.assertFalse(any(w in ('shutdown','reboot','poweroff') for c in calls for w in c))

    @unittest.skipIf(sys.platform=='win32','POSIX no-follow file identity')
    def test_owned_file_write_records_inode_and_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=object.__new__(native_multi_service.Run)
            r.state={'owned_files':{},'keys':{}};r.save=lambda:None
            r.m={'rehearsal_host':SimpleNamespace(trusted=lambda p:self.assertEqual(p,root))}
            p=root/'owned';r.put(p,b'owned-content')
            self.assertEqual(r.state['file_inodes'][str(p)],p.stat().st_ino)
            before=copy.deepcopy(r.state)
            with self.assertRaises(ValueError):r.put(p,b'replacement')
            self.assertEqual(p.read_bytes(),b'owned-content');self.assertEqual(r.state,before)
            race=root/'raced'
            with patch.object(native_multi_service.os,'open',side_effect=FileExistsError('concurrent creation')):
                with self.assertRaises(FileExistsError):r.put(race,b'data')
            self.assertNotIn(str(race),r.state['owned_files'])
            self.assertNotIn(str(race),r.state['file_inodes'])


if __name__=='__main__':unittest.main()
