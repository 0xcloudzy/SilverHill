"""Private native VPN preparation, exact rule reuse, cleanup and local socket checks."""
import copy
import importlib.util
import json
import os
import select
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1];sys.path.insert(0,str(INFRA))
import participant_gateway as gateway
spec=importlib.util.spec_from_file_location('native_wg_test',INFRA/'pilot/native_wireguard_trial.py')
trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)


class NativeWireGuard(unittest.TestCase):
    def test_plan_uses_four_private_namespaces_and_production_endpoint_roles(self):
        names=trial.plan('012345abcdef')
        self.assertEqual(set(names),{'gw','c1','c2','svc'});self.assertEqual(len(set(names.values())),4)
        config=gateway.layout(trial.policy(),'10.189.0.0/16',names['gw'])
        self.assertEqual(config['team_sources'],{'1':'10.189.1.254','2':'10.189.2.254'})
        self.assertEqual(config['participant_endpoints'],[['10.189.0.10',6666],['10.189.0.11',8080]])
        for token in ('../bad','a'*11,'g'*12):
            with self.assertRaises(ValueError):trial.plan(token)

    def test_only_one_private_underlay_exception_is_added_to_actual_renderer(self):
        config=gateway.layout(trial.policy(),'10.189.0.0/16')
        production=gateway.filter_text(config);lab=trial.filter_for_lab(gateway,config)
        extra='-A INPUT -i underbr -s 192.0.2.0/24 -d 192.0.2.1/32 -p udp --dport 51820 -j ACCEPT\n'
        self.assertEqual(lab.count(extra),1);self.assertEqual(lab.replace(extra,''),production)
        self.assertIn(':FORWARD DROP',lab);self.assertIn(':INPUT DROP',lab)
        self.assertNotIn('-A FORWARD -i wg0 -o wg0',lab)

    def test_changed_renderer_refuses_instead_of_installing_an_inexact_lab_filter(self):
        for text in ('*filter\nCOMMIT\n','-A INPUT -i lo -j ACCEPT\n'*2):
            with self.assertRaisesRegex(ValueError,'layout changed'):
                trial.filter_for_lab(SimpleNamespace(filter_text=lambda _:text),{})

    @unittest.skipUnless(sys.platform=='linux','Linux installed module paths')
    def test_installed_dependency_plan_follows_running_kernel_and_resolves_usrmerge(self):
        directory='/lib/modules/test-kernel/kernel/'
        def call(words,**kw):
            if '--show-depends' in words:return SimpleNamespace(stdout='insmod '+directory+'udp_tunnel.ko.zst\ninsmod '+directory+'wireguard.ko.zst\n')
            return SimpleNamespace(stdout=Path(words[-1]).name.split('.')[0]+'\n')
        def resolved(path,strict=False):return Path(str(path).replace('/lib/','/usr/lib/',1))
        with patch.object(trial.platform,'release',return_value='test-kernel'),patch.object(trial,'call',side_effect=call), \
             patch.object(Path,'resolve',resolved),patch.object(trial,'trusted') as trust:
            self.assertEqual(trial.module_plan(),['udp_tunnel','wireguard'])
        self.assertTrue(all(str(c.args[0]).startswith('/usr/lib/modules/test-kernel/') for c in trust.call_args_list))

    def test_unexpected_external_module_path_options_or_names_are_refused(self):
        for text in ('insmod /tmp/unreviewed.ko\n','insmod /lib/modules/fake/wireguard.ko unsafe=1\n','exec /tmp/tool\n'):
            with patch.object(trial,'call',return_value=SimpleNamespace(stdout=text)):
                with self.assertRaises((ValueError,OSError)):trial.module_plan()

    def test_cleanup_state_refuses_foreign_namespace_key_path_or_module_command(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'crypto-012345abcdef';stage.mkdir()
            state=dict(names=trial.plan('012345abcdef'),owner=dict(pid=1234,start_ticks='42'),
                originals=[f'{n:064x} exited' for n in range(46)],module_plan=['wireguard'],namespaces=[],processes=[],keyfiles=[])
            path=stage/'state.json'
            with patch.object(trial,'ROOT',root),patch.object(trial,'trusted'):
                path.write_text(json.dumps(state));self.assertEqual(trial.read_state(stage)['names'],state['names'])
                for field,value in [('namespaces',[dict(name='foreign',inode=1)]),
                        ('keyfiles',[dict(file='../server.key',sha256='0'*64)]),('module_plan',['wireguard;bad']),
                        ('processes',[dict(pid=1,start_ticks='42')])]:
                    bad=copy.deepcopy(state);bad[field]=value;path.write_text(json.dumps(bad))
                    with self.subTest(field=field),self.assertRaises(ValueError):trial.read_state(stage)

    def test_pid_reuse_never_signals_a_different_process(self):
        with patch.object(trial.os,'pidfd_open',return_value=777,create=True), \
             patch.object(trial,'start_ticks',return_value='new'), \
             patch.object(trial.signal,'pidfd_send_signal',create=True) as send,patch.object(trial.os,'close') as close:
            trial.stop_owned(dict(pid=1234,start_ticks='old'))
        send.assert_not_called();close.assert_called_once_with(777)

    @unittest.skipUnless(hasattr(os,'O_NOFOLLOW'),'Linux private file flags')
    def test_keyfile_is_recorded_before_creation_without_private_key_in_state(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);state=dict(keyfiles=[])
            path=trial.private_config(stage,state,'gw','PrivateKey = local-test-only\n')
            self.assertIn('local-test-only',path.read_text())
            self.assertNotIn('local-test-only',(stage/'state.json').read_text())
            self.assertEqual(state['keyfiles'][0]['sha256'],trial.digest(path.read_bytes()))
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            with self.assertRaises(ValueError):trial.private_config(stage,state,'../foreign','key')

    @unittest.skipUnless(sys.platform=='linux','Linux cleanup lock')
    def test_cleanup_never_unloads_a_preexisting_dependency_or_acts_on_docker(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory);baseline=dict(loaded=False,settings={},bridge_settings={})
            state=dict(processes=[],namespaces=[],module_requested=True,module_plan=['udp_tunnel','wireguard'],
                before_modules=['udp_tunnel'],keyfiles=[],originals=['recorded exited'],images=['image'],
                before_bridge_module=baseline,before_firewall={'hash':'original'})
            old=SimpleNamespace(module_state=Mock(return_value=baseline),firewall_snapshot=Mock(return_value=state['before_firewall']))
            with patch.object(trial,'read_state',return_value=state),patch.object(trial,'helpers',return_value=(None,old)), \
                 patch.object(Path,'exists',return_value=True),patch.object(trial,'inventory',return_value=state['originals']), \
                 patch.object(trial,'images',return_value=state['images']),patch.object(trial,'kernel_modules',return_value={'udp_tunnel'}), \
                 patch.object(trial,'call',return_value=SimpleNamespace(stdout='',returncode=0)) as calls:
                self.assertEqual(trial.cleanup(stage),[])
            self.assertEqual([c.args[0] for c in calls.call_args_list],
                [['/usr/sbin/rmmod','wireguard'],trial.DOCKER+['ps','-q']])

    def test_inventory_drift_refuses_before_module_loading_or_namespace_creation(self):
        state=dict(names=trial.plan('012345abcdef'),originals=['old exited'])
        with patch.object(trial,'inventory',return_value=['foreign running']),patch.object(trial,'call') as calls:
            with self.assertRaisesRegex(ValueError,'changed before setup'):trial.run_trial(None,state,None,dict(checks=[]))
        calls.assert_not_called()

    def test_busy_new_module_is_retained_without_forced_or_repeated_removal(self):
        state=dict(module_plan=['wireguard'],before_modules=[])
        with patch.object(Path,'exists',return_value=True),patch.object(Path,'is_file',return_value=True), \
             patch.object(Path,'read_text',return_value='1'),patch.object(trial.time,'monotonic',side_effect=[0,3]), \
             patch.object(trial,'call') as mutate:
            with self.assertRaisesRegex(ValueError,'still in use'):trial.retire_modules(state)
        mutate.assert_not_called()

    def test_new_module_dependency_unload_order_is_reverse_and_skips_originals(self):
        state=dict(module_plan=['udp_tunnel','libcurve25519_generic','wireguard'],before_modules=['udp_tunnel'])
        with patch.object(Path,'exists',return_value=True),patch.object(Path,'is_file',return_value=False), \
             patch.object(trial,'call') as mutate:
            trial.retire_modules(state)
        self.assertEqual([c.args[0] for c in mutate.call_args_list],
            [['/usr/sbin/rmmod','wireguard'],['/usr/sbin/rmmod','libcurve25519_generic']])

    @unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0,'local Linux/root fixed listener')
    def test_actual_fixed_listener_probe_framing_and_owned_process_retirement(self):
        with socket.socket() as choose:choose.bind(('127.0.0.1',0));port=choose.getsockname()[1]
        child=subprocess.Popen([sys.executable,'-I','-B','-c',trial.SERVER,json.dumps([['127.0.0.1',port]])],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        record=dict(pid=child.pid,start_ticks=trial.start_ticks(child.pid))
        try:
            self.assertTrue(select.select([child.stdout],[],[],4)[0]);self.assertEqual(child.stdout.readline(),'ready\n')
            result=subprocess.run([sys.executable,'-I','-B','-c',trial.PROBE,'127.0.0.1',str(port),''],
                check=True,capture_output=True,text=True,timeout=4)
            self.assertEqual(json.loads(result.stdout),{'reachable':True,'source':'127.0.0.1'})
        finally:trial.stop_owned(record);child.wait(timeout=4);child.stdout.close();child.stderr.close()


if __name__=='__main__':unittest.main()
