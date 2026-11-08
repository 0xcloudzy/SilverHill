"""Shared-host trial ownership, partial-rule removal and bounded-plan checks."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1];sys.path.insert(0,str(INFRA))
import network_guard as net
spec=importlib.util.spec_from_file_location('native_network_trial_test',INFRA/'pilot/native_network_trial.py')
trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)


class NativeNetworkTrial(unittest.TestCase):
    def setUp(self):self.plan=trial.plan('012345abcdef')

    def network(self):
        p=self.plan
        return dict(Id='a'*64,Name=p['name'],Driver='bridge',Internal=True,EnableIPv6=False,
            Options={'com.docker.network.bridge.name':p['bridge']},
            Labels={trial.LABEL:p['token'],'silverhill.kind':'guarded-game'},
            IPAM=dict(Config=[dict(Subnet=p['subnet'],Gateway='10.189.0.1')]),Containers={})

    def container(self):
        p=self.plan
        return dict(Id='b'*64,Name='/'+p['name']+'-team1',Image=trial.IMAGE,Mounts=[],
            Config=dict(User='1000:1000',Labels={trial.LABEL:p['token'],'silverhill.network-role':'team1'}),
            HostConfig=dict(Runtime='runsc',ReadonlyRootfs=True,Privileged=False,CapAdd=[],CapDrop=['ALL'],
                SecurityOpt=['no-new-privileges:true'],Memory=128*1024**2,NanoCpus=250000000,
                PidsLimit=64,RestartPolicy=dict(Name='no'),Dns=['127.0.0.1']),
            NetworkSettings=dict(Networks={p['name']:dict(IPAddress='10.189.1.2')}))

    def test_plan_has_short_unique_interfaces_and_only_declared_fixture_roles(self):
        for token in ('','../bad','a'*11,'a'*13,'g'*12):
            with self.assertRaises(ValueError):trial.plan(token)
        p=self.plan
        for ns in p['namespaces']:
            self.assertLessEqual(len(ns['host_link']),15);self.assertLessEqual(len(ns['peer_link']),15)
        state=net.configuration(trial.policy_for(p),self.network(),[])
        self.assertEqual(state['participant_endpoints'],[['10.189.0.10',6666],['10.189.0.11',8080]])
        self.assertEqual(len(trial.ROLES)*128,640)

    def test_foreign_or_weakened_container_never_qualifies_for_cleanup(self):
        item=self.container();trial.owns_container(item,self.plan,'team1')
        for field,value in [('Runtime','runc'),('Privileged',True),('CapAdd',['SYS_ADMIN']),
                ('Memory',0),('PortBindings',{'22/tcp':[]})]:
            bad=copy.deepcopy(item);bad['HostConfig'][field]=value
            with self.assertRaises(ValueError):trial.owns_container(bad,self.plan,'team1')
        for key,value in [('Image','sha256:'+'0'*64),('Name','/original'),('Mounts',[dict(Destination='/data')])]:
            bad=copy.deepcopy(item);bad[key]=value
            with self.assertRaises(ValueError):trial.owns_container(bad,self.plan,'team1')

    def test_network_removal_refuses_foreign_label_or_subnet(self):
        row=self.network()
        with patch.object(trial,'docker',return_value=SimpleNamespace(returncode=0,stdout=json.dumps([row]))):
            self.assertEqual(trial.network_record(self.plan)['Id'],row['Id'])
        row['Labels'][trial.LABEL]='foreign'
        with patch.object(trial,'docker',return_value=SimpleNamespace(returncode=0,stdout=json.dumps([row]))):
            with self.assertRaises(ValueError):trial.network_record(self.plan)

    def test_owned_container_id_must_not_belong_to_original_inventory(self):
        item=self.container()
        with patch.object(trial,'docker',return_value=SimpleNamespace(returncode=0,stdout=json.dumps([item]))) as docker:
            with self.assertRaisesRegex(ValueError,'original'):trial.remove_containers(self.plan,[item['Id']+' exited'])
        self.assertTrue(all(c.args[0][0]!='rm' for c in docker.call_args_list))

    def test_partial_owned_rule_prefix_is_removed_without_replacing_global_policy(self):
        state=net.configuration(trial.policy_for(self.plan),self.network(),[])
        expected=net.rules(state)
        def inspect(args,**kwargs):
            if '-C' in args:return SimpleNamespace(returncode=1,stdout='')
            chain=args[-1];tool=Path(args[0]).name;entries=expected[tool,chain][:1]
            return SimpleNamespace(returncode=0,stdout='\n'.join(['-N '+chain]+[' '.join(['-A',chain,*r]) for r in entries]))
        with patch.object(trial,'call',side_effect=inspect),patch.object(net,'firewall') as firewall:
            trial.remove_rules(net,state)
        actions=[c.args[1] for c in firewall.call_args_list]
        self.assertEqual(actions,['-F']*len(expected)+['-X']*len(expected))
        self.assertTrue(all(c.args[2].startswith(state['prefix']) for c in firewall.call_args_list))

    def test_foreign_rule_in_owned_chain_refuses_all_removal(self):
        state=net.configuration(trial.policy_for(self.plan),self.network(),[])
        response=SimpleNamespace(returncode=0,stdout='-N '+state['prefix']+'G\n-A '+state['prefix']+'G -j ACCEPT')
        with patch.object(trial,'call',return_value=response),patch.object(net,'firewall') as firewall:
            with self.assertRaisesRegex(ValueError,'unexpected'):trial.remove_rules(net,state)
        firewall.assert_not_called()

    def test_cleanup_stage_checks_original_ownership_before_any_process_signal(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/('trial-'+self.plan['token']);stage.mkdir()
            state=dict(plan=self.plan,originals=[f'{n:064x} exited' for n in range(46)],
                owner=dict(pid=12345,start_ticks='456'))
            path=stage/'state.json';path.write_text(json.dumps(state))
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'):
                self.assertEqual(trial.read_state(stage)['owner']['pid'],12345)
                for field,value in [('pid',1),('start_ticks','not-a-clock')]:
                    bad=copy.deepcopy(state);bad['owner'][field]=value;path.write_text(json.dumps(bad))
                    with self.assertRaises(ValueError):trial.read_state(stage)
                bad=copy.deepcopy(state);bad['plan']['name']='foreign';path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):trial.read_state(stage)

    def test_reused_pid_is_not_signalled_and_kernel_descriptor_is_closed(self):
        with patch.object(trial.os,'pidfd_open',return_value=777,create=True), \
                patch.object(trial,'process_start',return_value='new-start'), \
                patch.object(trial.signal,'pidfd_send_signal',create=True) as send, \
                patch.object(trial.os,'close') as close:
            trial.stop_process(dict(pid=12345,start_ticks='old-start'))
        send.assert_not_called();close.assert_called_once_with(777)


if __name__=='__main__':unittest.main()
