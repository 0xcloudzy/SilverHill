"""Common-shell ownership, source-only mounts and bounded control protocol tests."""
import copy
import json
import socket
import sys
import threading
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ssh_gate
import team_access
import workspace_boot
import workspace_client
import workspace_control
import workspace_shell as shell


class CommonWorkspace(unittest.TestCase):
    def fixture(self):
        policy=dict(architecture='amd64',participant_access_enabled=True,service_control_enabled=True,
                    storage_required=True,storage_state='/reviewed/state.json',teams={})
        for team in ('1','2'):
            policy['teams'][team]={slug:dict(source_volume=f'silverhill-team{int(team):03}-{slug}-source')
                                   for slug in ('alpha','beta')}
        policy,compose=shell.prepare(policy,'sha256:'+'a'*64)
        compose['name']='silverhill-shells-test'
        return policy,compose

    def info(self, policy):
        item=shell.selection(policy,'1')
        return dict(Name='/'+item['container'],Image=item['image'],Id='f'*64,State={'Running':True},
            Config={'User':'1000:1000','Labels':{'silverhill.kind':'team-workspace','silverhill.team':'1'}},
            HostConfig=dict(Runtime=shell.RUNTIME,ReadonlyRootfs=True,CapDrop=['ALL'],SecurityOpt=['no-new-privileges:true'],
                            NetworkMode='none',Memory=128*1024**2,NanoCpus=250000000,PidsLimit=64,RestartPolicy={'Name':'no'}),
            NetworkSettings={'Networks':{'none':{}}},Mounts=[dict(Type='volume',Destination=dest,Name=name,RW=True)
                for dest,name in shell.mounts(policy,'1').items()]+[dict(Type='bind',Destination=shell.CONTROL_ROOT,
                    Source=item['control_directory'],RW=False)])

    def test_plan_contains_only_own_sources_and_no_data_or_network(self):
        policy,compose=self.fixture()
        self.assertFalse(policy['workspace_access_enabled'])
        self.assertEqual(len(compose['services']),2)
        self.assertEqual(len(compose['volumes']),4)
        for team,item in policy['workspaces'].items():
            spec=compose['services'][item['container']]
            self.assertEqual(spec['network_mode'],'none')
            self.assertEqual(spec['runtime'],'runsc-workspace')
            self.assertNotIn('ports',spec)
            self.assertNotIn('-data',json.dumps(spec))
            self.assertEqual(set(shell.mounts(policy,team).values()),
                             {f'silverhill-team{int(team):03}-{slug}-source' for slug in ('alpha','beta')})
        with self.assertRaises(ValueError): shell.selection(policy,'3')

    def test_unsafe_runtime_host_access_other_team_and_mounts_are_rejected(self):
        policy,_=self.fixture(); original=self.info(policy); shell.validate(original,policy,'1')
        mutations=[]
        for key,value in [('Runtime','runc'),('Runtime','runsc'),('Privileged',True),('ReadonlyRootfs',False),('NetworkMode','host'),
                          ('Memory',0),('PidsLimit',-1),('PortBindings',{'22/tcp':[]})]:
            bad=copy.deepcopy(original); bad['HostConfig'][key]=value; mutations.append(bad)
        for field,value in [('Name','/silverhill-team002-workspace'),('Image','sha256:'+'b'*64)]:
            bad=copy.deepcopy(original);bad[field]=value;mutations.append(bad)
        bad=copy.deepcopy(original);bad['Mounts'][0]['Name']='silverhill-team002-alpha-source';mutations.append(bad)
        bad=copy.deepcopy(original);bad['Mounts'][-1]['RW']=True;mutations.append(bad)
        bad=copy.deepcopy(original);bad['Mounts'].append({'Type':'bind','Source':'/var/run/docker.sock','Destination':'/docker','RW':False});mutations.append(bad)
        bad=copy.deepcopy(original);bad['Mounts'].append(copy.deepcopy(bad['Mounts'][0]));mutations.append(bad)
        for bad in mutations:
            with self.assertRaises(ValueError): shell.validate(bad,policy,'1')

    def test_default_ssh_enters_only_workspace_and_host_commands_remain_rejected(self):
        self.assertEqual(ssh_gate.request(''),['workspace'])
        self.assertEqual(ssh_gate.request('workspace'),['workspace'])
        self.assertEqual(ssh_gate.request('shell alpha'),['shell','alpha'])
        for text in ('workspace;id','workspace --team 2','workspace /bin/bash','workspace\nstart alpha'):
            with self.assertRaises(ValueError): ssh_gate.request(text)

    def test_disabled_workspace_and_missing_storage_fail_before_docker(self):
        policy,_=self.fixture(); broker=Mock(DOCKER=['docker'])
        with patch.object(shell.subprocess,'check_output') as inspect:
            with self.assertRaisesRegex(ValueError,'disabled'): shell.execute(policy,'1',broker)
            policy['workspace_access_enabled']=True; policy['storage_required']=False
            with self.assertRaisesRegex(ValueError,'storage'): shell.execute(policy,'1',broker)
        inspect.assert_not_called()

    def test_workspace_shell_uses_uid1000_and_matching_source_mounts(self):
        policy,_=self.fixture();policy['workspace_access_enabled']=True;broker=Mock(DOCKER=['docker'])
        with patch.object(shell,'verify_runtime'),patch.object(shell,'verify_socket'),patch.object(shell.subprocess,'check_output',return_value=json.dumps([self.info(policy)]).encode()), \
             patch.object(shell.subprocess,'run') as run,patch.object(shell.sys.stdin,'isatty',return_value=False), \
             patch.object(shell,'shell_slot') as slot:
            shell.execute(policy,'1',broker)
        self.assertEqual(run.call_args.args[0],['docker','exec','-i','--user','1000:1000','--workdir',
            '/workspace/challenges','silverhill-team001-workspace','/bin/sh'])
        broker.load_storage.return_value.verify.assert_called_once_with(set(shell.mounts(policy,'1').values()))
        slot.assert_called_once_with('1',broker.trusted)

    def test_bad_runtime_registration_refuses_workspace_before_container_access(self):
        policy,_=self.fixture();policy['workspace_access_enabled']=True
        with patch.object(shell,'verify_runtime',side_effect=ValueError('runtime drift')), \
             patch.object(shell.subprocess,'check_output') as inspect:
            with self.assertRaisesRegex(ValueError,'runtime drift'):shell.execute(policy,'1',Mock())
            inspect.assert_not_called()

    def test_boot_rejects_any_extra_compose_fields_or_control_mount_change(self):
        policy,compose=self.fixture();workspace_boot.validate_project(policy,compose,shell)
        for field,value in [('privileged',True),('network_mode','host'),('ports',['8080:8080']),('restart','always')]:
            bad=copy.deepcopy(compose);next(iter(bad['services'].values()))[field]=value
            with self.assertRaises(ValueError): workspace_boot.validate_project(policy,bad,shell)
        bad=copy.deepcopy(compose);next(iter(bad['services'].values()))['volumes'][-1]['read_only']=False
        with self.assertRaises(ValueError): workspace_boot.validate_project(policy,bad,shell)

    def test_control_identity_comes_from_listener_never_payload(self):
        policy,_=self.fixture();policy['workspace_access_enabled']=True
        self.assertEqual(workspace_control.parse(b'status alpha\n',policy,'1'),['status','alpha'])
        for request in (b'shell alpha\n',b'start alpha --team 2\n',b'status alpha\nstop beta\n',
                        b'logs ../../host\n',b'status missing\n',b'x'*129,b'status alpha\x00\n'):
            with self.assertRaises(ValueError): workspace_control.parse(request,policy,'1')
        with self.assertRaises(ValueError): workspace_control.parse(b'status alpha\n',policy,'3')

    def test_control_feature_flags_and_reply_size_are_bounded(self):
        policy,_=self.fixture()
        with self.assertRaisesRegex(ValueError,'disabled'): workspace_control.parse(b'status alpha\n',policy,'1')
        policy['workspace_access_enabled']=True;policy['service_control_enabled']=False
        with self.assertRaisesRegex(ValueError,'disabled'): workspace_control.parse(b'start alpha\n',policy,'1')
        self.assertLessEqual(len(workspace_control.response(True,'\uffff'*100000)),workspace_client.LIMIT)

    def test_real_connection_dispatch_passes_only_bound_team_and_exact_words(self):
        policy,_=self.fixture();policy['workspace_access_enabled']=True;worker=Mock(return_value=(True,'fixture output'))
        left,right=socket.socketpair()
        thread=threading.Thread(target=workspace_control.handle,args=(right,'2',policy,worker));thread.start()
        with left:
            left.settimeout(3);left.sendall(b'status beta\n');left.shutdown(socket.SHUT_WR)
            payload=b''
            while True:
                chunk=left.recv(8192)
                if not chunk:break
                payload+=chunk
        thread.join(3);self.assertFalse(thread.is_alive())
        worker.assert_called_once_with('2',['status','beta'])
        self.assertEqual(json.loads(payload),{'ok':True,'output':'fixture output'})

    def test_oversized_connection_never_reaches_worker(self):
        policy,_=self.fixture();policy['workspace_access_enabled']=True;worker=Mock()
        left,right=socket.socketpair();thread=threading.Thread(target=workspace_control.handle,args=(right,'1',policy,worker));thread.start()
        data=None
        with left:
            left.settimeout(3);left.sendall(b'x'*130);left.shutdown(socket.SHUT_WR)
            try:data=left.recv(65536)
            except ConnectionResetError:
                # Windows may reset on close with the excess byte unread. Both
                # outcomes reject the request; the worker must never be called.
                if sys.platform!='win32':raise
            finally:thread.join(3)
        worker.assert_not_called();self.assertFalse(thread.is_alive())
        if data is not None:self.assertFalse(json.loads(data)['ok'])

    def test_reset_freezes_workspace_writers_and_unfreezes_after_failure(self):
        policy,_=self.fixture(); info=self.info(policy);info['State']['Paused']=False;events=[]
        broker=Mock(DOCKER=['docker'])
        def run(args,**kw):
            if 'inspect' in args:return Mock(returncode=0,stdout=json.dumps([info]))
            if 'pause' in args:info['State']['Paused']=True;events.append('pause')
            if 'unpause' in args:info['State']['Paused']=False;events.append('unpause')
        with tempfile.TemporaryDirectory() as temp,patch.object(shell,'PAUSE_ROOT',Path(temp)), \
             patch.object(shell.os,'O_NOFOLLOW',getattr(shell.os,'O_NOFOLLOW',0),create=True), \
             patch.object(shell.subprocess,'run',side_effect=run), \
             patch.object(shell.subprocess,'check_output',side_effect=lambda *a,**k:json.dumps([info]).encode()):
            with self.assertRaisesRegex(ValueError,'reset fixture failure'):
                with shell.quiesce(policy,'1',broker):
                    self.assertTrue(info['State']['Paused']);events.append('reset');raise ValueError('reset fixture failure')
            self.assertFalse(shell.pause_journal('1').exists())
        self.assertEqual(events,['pause','reset','unpause'])

    def test_pause_recovery_never_unpauses_changed_or_unowned_container(self):
        policy,_=self.fixture();info=self.info(policy);info['State']['Paused']=True;broker=Mock(DOCKER=['docker'])
        with tempfile.TemporaryDirectory() as temp,patch.object(shell,'PAUSE_ROOT',Path(temp)), \
             patch.object(shell.subprocess,'run') as run, \
             patch.object(shell.subprocess,'check_output',return_value=json.dumps([info]).encode()):
            journal=shell.pause_journal('1');journal.write_text(json.dumps(dict(container=policy['workspaces']['1']['container'],id='changed',purpose='source-reset',phase='paused')))
            with self.assertRaisesRegex(ValueError,'identity changed'):shell.recover_pause(policy,'1',broker)
            self.assertTrue(journal.exists());run.assert_not_called()

    def test_uncertain_pause_preserves_journal_and_refuses_reset(self):
        policy,_=self.fixture();info=self.info(policy);info['State']['Paused']=False;broker=Mock(DOCKER=['docker'])
        with tempfile.TemporaryDirectory() as temp,patch.object(shell,'PAUSE_ROOT',Path(temp)), \
             patch.object(shell.subprocess,'check_output',return_value=json.dumps([info]).encode()), \
             patch.object(shell.subprocess,'run') as run:
            journal=shell.pause_journal('1');journal.write_text(json.dumps(dict(container=policy['workspaces']['1']['container'],id=info['Id'],purpose='source-reset',phase='pause-requested')))
            with self.assertRaisesRegex(ValueError,'uncertain'):shell.recover_pause(policy,'1',broker)
            self.assertTrue(journal.exists());run.assert_not_called()


if __name__=='__main__':unittest.main()
