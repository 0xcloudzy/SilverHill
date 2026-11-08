"""Replay the real native rule listing; exercise refusal before recovery mutation."""
import copy
import importlib.util
import json
import shlex
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1];sys.path.insert(0,str(INFRA))
import network_guard as guard


def load(name):
    spec=importlib.util.spec_from_file_location(name,INFRA/'pilot'/f'{name}.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


trial=load('native_network_trial');recovery=load('recover_native_network')
FIXTURES=Path(__file__).with_name('fixtures')


class NetworkRecovery(unittest.TestCase):
    def setUp(self):
        p=trial.plan(recovery.TOKEN);self.p=p;self.policy=trial.policy_for(p)
        self.network=dict(Id='a'*64,Name=p['name'],Driver='bridge',Internal=True,EnableIPv6=False,
            Options={'com.docker.network.bridge.name':p['bridge']},
            Labels={trial.LABEL:p['token'],'silverhill.kind':'guarded-game'},
            IPAM=dict(Config=[dict(Subnet=p['subnet'],Gateway='10.189.0.1')]),Containers={})
        self.guard=guard.configuration(self.policy,self.network,[])
        self.guard['prefix']='SHB8F6E5EB25'
        self.listings={tool:(FIXTURES/f'native-network-20261108-1-{tool}.txt').read_text()
                       for tool in ('iptables','ip6tables')}

    def output(self,tool,*args):
        chain=args[-1]
        rows=[shlex.split(row) for row in self.listings[tool].splitlines()]
        selected=[r for r in rows if len(r)>1 and r[1]==chain and r[0] in ('-A','-N')]
        return SimpleNamespace(stdout='\n'.join(' '.join(r) for r in selected),returncode=0)

    def test_original_rule_order_rejects_the_native_listing_fixed_order_accepts(self):
        expected=guard.rules(self.guard)
        old=copy.deepcopy(expected);chain=('iptables',self.guard['prefix']+'F')
        for index in (1,2):
            r=old[chain][index];old[chain][index]=[r[2],r[3],r[0],r[1],*r[4:]]
        installed=guard.Guard(self.guard)
        with patch.object(installed,'topology'),patch.object(guard,'firewall',side_effect=self.output):
            with patch.object(guard,'rules',return_value=old):
                with self.assertRaisesRegex(ValueError,'rules changed'):installed.verify(self.policy)
            self.assertEqual(installed.verify(self.policy)['status'],'verified')

    def test_actual_native_listing_cleanup_removes_exact_hooks_and_all_five_chains(self):
        def output(args,**kw):
            if '-C' in args:return SimpleNamespace(returncode=0)
            return self.output(Path(args[0]).name,*args[1:])
        with patch.object(trial,'call',side_effect=output),patch.object(guard,'firewall') as fw:
            trial.remove_rules(guard,self.guard)
        actions=[c.args[1] for c in fw.call_args_list]
        self.assertEqual(actions,['-D']*6+['-F']*5+['-X']*5)

    def test_missing_or_weakened_native_rule_still_refuses_strict_verification(self):
        installed=guard.Guard(self.guard)
        for replacement in ('','-A SHB8F6E5EB25F -j ACCEPT'):
            with self.subTest(replacement=replacement):
                before=self.listings['iptables']
                self.listings['iptables']=before.replace('-A SHB8F6E5EB25F -j DROP',replacement)
                with patch.object(installed,'topology'),patch.object(guard,'firewall',side_effect=self.output):
                    with self.assertRaises(ValueError):installed.verify(self.policy)
                self.listings['iptables']=before

    def test_weakened_rule_refuses_all_cleanup_edits(self):
        self.listings['iptables']=self.listings['iptables'].replace(
            '-A SHB8F6E5EB25F -j DROP','-A SHB8F6E5EB25F -j ACCEPT')
        with patch.object(trial,'call',side_effect=lambda words,**kw:self.output(Path(words[0]).name,*words[1:])), \
             patch.object(guard,'firewall') as mutate:
            with self.assertRaises(ValueError):trial.remove_rules(guard,self.guard)
            mutate.assert_not_called()

    def test_checker_source_renders_in_kernel_order_too(self):
        state=guard.configuration(self.policy,self.network,['10.190.0.10'])
        self.assertIn(['-s','10.190.0.10/32','-o',self.p['bridge'],'-j',state['prefix']+'G'],
                      guard.rules(state)['iptables',state['prefix']+'F'])

    def test_own_retained_bridge_is_excluded_but_any_original_flag_change_refuses(self):
        baseline=dict(loaded=False,settings={},bridge_settings={'docker0/bridge/nf_call_iptables':'0'})
        current=dict(loaded=True,settings={f'bridge-nf-call-{key}':'0' for key in ('iptables','ip6tables','arptables')},
                     bridge_settings=dict(baseline['bridge_settings']))
        for key,value in [('iptables','1'),('ip6tables','1'),('arptables','0')]:
            current['bridge_settings'][self.p['bridge']+'/bridge/nf_call_'+key]=value
        recovery.old_bridges_unchanged(current,baseline,self.p['bridge'])
        for bad in ('1','missing'):
            value=copy.deepcopy(current)
            if bad=='missing':value['bridge_settings'].pop('docker0/bridge/nf_call_iptables')
            else:value['bridge_settings']['docker0/bridge/nf_call_iptables']=bad
            with self.assertRaisesRegex(ValueError,'Original bridge'):recovery.old_bridges_unchanged(value,baseline,self.p['bridge'])
        current['settings']['bridge-nf-call-iptables']='1'
        with self.assertRaisesRegex(ValueError,'global'):recovery.old_bridges_unchanged(current,baseline,self.p['bridge'])

    def test_present_original_trial_process_refuses_without_signalling(self):
        fake=SimpleNamespace(process_start=Mock(return_value='old'))
        with self.assertRaisesRegex(ValueError,'still present'):recovery.inactive(fake,dict(pid=1234,start_ticks='old'))
        fake.process_start.return_value='new';recovery.inactive(fake,dict(pid=1234,start_ticks='old'))

    def test_recovery_precondition_failure_causes_no_mutations(self):
        fake=SimpleNamespace(call=Mock(),docker=Mock(),remove_rules=Mock())
        with patch.object(recovery,'verify_empty',side_effect=ValueError('foreign bridge')):
            with self.assertRaisesRegex(ValueError,'foreign bridge'):recovery.restore(fake,guard,None,{},None,{})
        fake.call.assert_not_called();fake.docker.assert_not_called();fake.remove_rules.assert_not_called()

    def test_empty_bridge_preflight_requires_recorded_inventory_and_exact_guard(self):
        expected=guard.configuration(self.policy,self.network,[])
        state=dict(plan=self.p,guard=expected,guard_owned=True,module_requested=True,
            originals=['original exited'],images=['image'],before_module=dict(loaded=False),
            owner=dict(pid=1234,start_ticks='old'))
        fake=SimpleNamespace(plan=trial.plan,policy_for=trial.policy_for,
            inventory=Mock(return_value=state['originals']),
            docker=Mock(side_effect=lambda words,**kw:SimpleNamespace(stdout='image\n' if words[:2]==['image','ls'] else '')),
            process_start=Mock(return_value='new'),call=Mock(return_value=SimpleNamespace(returncode=1)),
            network_record=Mock(return_value=self.network))
        net=SimpleNamespace(configuration=guard.configuration,Guard=Mock())
        old=SimpleNamespace(module_state=Mock(return_value={}))
        with patch.object(recovery,'old_bridges_unchanged'),patch.object(Path,'exists',return_value=False):
            self.assertEqual(recovery.verify_empty(fake,net,old,state),self.network)
            net.Guard.return_value.verify.assert_called_once_with(self.policy)
            bad=copy.deepcopy(state);bad['guard']['network_id']='b'*64
            with self.assertRaisesRegex(ValueError,'mapping differs'):recovery.verify_empty(fake,net,old,bad)
            fake.inventory.return_value=['unexpected running']
            with self.assertRaisesRegex(ValueError,'46 originals'):recovery.verify_empty(fake,net,old,state)

    def test_restore_removes_only_reviewed_rules_bridge_and_previously_absent_module(self):
        baseline=dict(loaded=False,settings={},bridge_settings={'docker0/bridge/nf_call_iptables':'0'})
        state=dict(plan=self.p,guard=self.guard,originals=['original exited'],images=['image'],before_module=baseline,before_firewall={'hash':'old'})
        def call(words,**kw):return SimpleNamespace(stdout='loaded\n',returncode=0)
        def docker(words,**kw):
            return SimpleNamespace(stdout='image\n' if words[:2]==['image','ls'] else '',returncode=0)
        fake=SimpleNamespace(call=Mock(side_effect=call),docker=Mock(side_effect=docker),
            remove_rules=Mock(),network_record=Mock(return_value=self.network),inventory=Mock(return_value=state['originals']))
        old=SimpleNamespace(module_state=Mock(side_effect=[dict(baseline,loaded=True),baseline]),
                            firewall_snapshot=Mock(return_value=state['before_firewall']))
        result={}
        with patch.object(recovery,'verify_empty'):recovery.restore(fake,guard,old,state,self.network,result)
        self.assertEqual(result['status'],'recovered-owned-network-only')
        self.assertEqual(fake.docker.call_args_list[0].args[0],['network','rm',self.network['Id']])
        self.assertEqual([x.args[0] for x in fake.call.call_args_list],
            [['/usr/bin/systemctl','show','silverhill-network-trial-'+recovery.TOKEN+'.timer','--property=LoadState','--value'],
             ['/usr/bin/systemctl','stop','silverhill-network-trial-'+recovery.TOKEN+'.timer'],
             ['/usr/sbin/rmmod','br_netfilter']])


if __name__=='__main__':unittest.main()
