"""Offline guard configuration/ordering boundaries; firewall and Docker are mocked."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import network_guard as net
import team_access


class NetworkGuard(unittest.TestCase):
    def setUp(self):
        self.policy={'network':'silverhill-test-game','teams':{'1':{'a':{'game_address':'10.182.1.2','port':8080}},
            '2':{'b':{'game_address':'10.182.2.3','port':9090}}}}
        self.network={'Id':'a'*64,'Name':self.policy['network'],'Options':{},'Driver':'bridge','Internal':True,
            'EnableIPv6':False,'IPAM':{'Config':[{'Subnet':'10.182.0.0/16','Gateway':'10.182.0.1'}]},
            'Labels':{'silverhill.kind':'guarded-game'},'Containers':{}}
        self.state=net.configuration(self.policy,self.network,['10.183.0.10'])
        self.guard=net.Guard(self.state)

    def test_reject_changed_network_and_unbounded_checker_access(self):
        for key,value in [('Driver','host'),('Internal',False),('EnableIPv6',True),('Name','other'),('Labels',{})]:
            bad=copy.deepcopy(self.network);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):net.configuration(self.policy,bad,[])
        for checkers in [['0.0.0.0/0'],['8.8.8.8'],['169.254.169.254'],['10.182.0.10']]:
            with self.subTest(checkers=checkers),self.assertRaises(ValueError):net.configuration(self.policy,self.network,checkers)
        bad=copy.deepcopy(self.policy);bad['teams']['2']['b']['game_address']='10.183.2.2'
        with self.assertRaisesRegex(ValueError,'outside'):net.configuration(bad,self.network,[])

    def test_only_declared_tcp_destinations_allowed_ipv6_and_host_new_connections_drop(self):
        rules=net.rules(self.state);prefix=self.state['prefix']
        self.assertEqual(rules['iptables',prefix+'G'][-1],['-j','DROP'])
        self.assertEqual(len(rules['iptables',prefix+'G']),3)
        self.assertIn(['-d','10.182.2.3/32','-p','tcp','-m','tcp','--dport','9090','-j','ACCEPT'],rules['iptables',prefix+'G'])
        self.assertEqual(rules['ip6tables',prefix+'6'],[['-j','DROP']])
        self.assertEqual(rules['iptables',prefix+'H'][-1],['-j','DROP'])
        self.assertEqual(len(net.hooks(self.state)),6)
        self.assertTrue(all(self.state['bridge'] in rule for tool,parent,rule in net.hooks(self.state)))

    def test_eighty_teams_two_services_does_not_expand_to_cartesian_rules(self):
        policy={'network':self.policy['network'],'teams':{str(t):{str(s):{
            'game_address':f'10.182.{t}.{s+2}','port':8080+s} for s in range(2)} for t in range(1,81)}}
        state=net.configuration(policy,self.network,[f'10.183.0.{i}' for i in range(1,17)])
        self.assertLess(sum(map(len,net.rules(state).values())),190)

    def test_verify_requires_exact_rules_and_first_hook_priority(self):
        def output(tool,*args):
            chain=args[-1]
            expected=net.rules(self.state).get((tool,chain))
            lines=([['-N',chain]]+[['-A',chain,*r] for r in expected]) if expected is not None else \
                [['-A',parent,*r] for candidate,parent,r in net.hooks(self.state) if (candidate,parent)==(tool,chain)]
            return SimpleNamespace(stdout='\n'.join(' '.join(row) for row in lines))
        with patch.object(self.guard,'topology'),patch.object(net,'firewall',side_effect=output):
            self.assertEqual(self.guard.verify(self.policy)['status'],'verified')
        def bypass(tool,*args):
            result=output(tool,*args)
            if args[-1]=='DOCKER-USER':result.stdout='-A DOCKER-USER -j ACCEPT\n'+result.stdout
            return result
        with patch.object(self.guard,'topology'),patch.object(net,'firewall',side_effect=bypass):
            with self.assertRaisesRegex(ValueError,'priority'):self.guard.verify(self.policy)

    def test_install_checks_empty_network_and_existing_chains_before_mutations(self):
        with patch.object(self.guard,'topology',side_effect=ValueError('attached')),patch.object(net,'firewall') as fw:
            with self.assertRaises(ValueError):self.guard.install(self.policy)
            fw.assert_not_called()

    def test_per_bridge_filter_flag_can_enable_without_global_changes(self):
        def value(path,*a,**kw):return '1' if '/sys/class/net/' in path.as_posix() else '0'
        with patch.object(Path,'is_file',return_value=True),patch.object(Path,'read_text',value):
            net.bridge_filtering('owned-bridge')
        with patch.object(Path,'is_file',return_value=False):
            with self.assertRaisesRegex(ValueError,'support/flags'):net.bridge_filtering('owned-bridge')
        with patch.object(self.guard,'topology'),patch.object(net.subprocess,'run',return_value=Mock(returncode=0)), \
             patch.object(net,'firewall') as fw:
            with self.assertRaisesRegex(ValueError,'exists'):self.guard.install(self.policy)
            fw.assert_not_called()

    def test_cleanup_removes_hooks_and_flushes_all_owned_chains_before_deletion(self):
        with patch.object(self.guard,'topology'),patch.object(self.guard,'verify'),patch.object(net,'firewall') as fw:
            self.guard.remove(self.policy)
        actions=[call.args[1] for call in fw.call_args_list]
        self.assertEqual(actions,['-D']*6+['-F']*4+['-X']*4)

    def test_broker_refuses_missing_guard_before_docker_access(self):
        policy={'participant_access_enabled':True,'network_guard_required':True,'network_state':'/trusted/state.json'}
        with patch.object(team_access,'load_network_guard',side_effect=ValueError('guard missing')), \
             patch.object(team_access.subprocess,'check_output') as docker:
            with self.assertRaisesRegex(ValueError,'guard missing'):team_access.execute(policy,{},'1','a','shell')
            docker.assert_not_called()


if __name__=='__main__':unittest.main()
