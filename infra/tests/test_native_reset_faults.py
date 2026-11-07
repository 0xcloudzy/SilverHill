"""Private fault-fixture preparation boundaries; no cloud or Docker workloads."""
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_reset_fault_tests',INFRA/'pilot/native_reset_faults.py')
faults=importlib.util.module_from_spec(spec);spec.loader.exec_module(faults)


class NativeResetFaults(unittest.TestCase):
    def test_frozen_harness_and_production_core_match(self):
        base=faults.load_base(INFRA/'pilot')
        self.assertTrue(hasattr(base.Pilot,'cleanup'))
        for name,expected in faults.CORE_HASHES.items():
            self.assertEqual(faults.digest((INFRA/name).read_bytes()),expected)
        raw=(INFRA/'reset_source.py').read_bytes()
        diagnostic=faults.diagnostic_source(raw)
        self.assertTrue(diagnostic.endswith(raw))
        compile(diagnostic,'<declared-fault-helper>','exec')
        with self.assertRaises(ValueError):faults.diagnostic_source(b'changed helper')

    def test_changed_harness_refused_before_loading(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'native_service_controls.py').write_bytes(b'raise RuntimeError("not loaded")')
            with self.assertRaisesRegex(ValueError,'harness differs'):faults.load_base(root)

    def prefix(self,root,raw):
        return faults.FAULT_PREFIX.replace("'/seed/.silverhill-fault-mode'",repr((root/'mode').as_posix())) \
            .replace("'/workspace/server.py'",repr((root/'server.py').as_posix())) \
            .replace('e5b8315b60fc235782748ba0e581a1c31ea2549dbb2b8425ec42b6696be0ba1a',hashlib.sha256(raw).hexdigest())

    def test_error_and_wait_inject_only_bounded_partial_source(self):
        raw=b'print("synthetic fixture")\n'
        for mode in ('error','timeout','term','kill'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as temp:
                root=Path(temp);(root/'mode').write_text(mode);(root/'server.py').write_bytes(raw)
                (root/'unrelated-data').write_bytes(b'keep')
                with patch.object(os,'getuid',return_value=0,create=True), \
                        patch.object(faults.time,'sleep',side_effect=InterruptedError('test wait interruption')) as sleep:
                    with self.assertRaises(RuntimeError if mode=='error' else InterruptedError):
                        exec(compile(self.prefix(root,raw),'<fixture>','exec'),{})
                self.assertEqual(faults.digest((root/'server.py').read_bytes()),faults.partial_hash(raw,mode))
                self.assertEqual((root/'unrelated-data').read_bytes(),b'keep')
                if mode=='error':sleep.assert_not_called()
                else:sleep.assert_called_once_with(75)

    def test_unknown_fault_or_changed_source_never_writes(self):
        raw=b'original\n'
        for mode,source in [('foreign',raw),('error',b'participant edit')]:
            with tempfile.TemporaryDirectory() as temp:
                root=Path(temp);(root/'mode').write_text(mode);(root/'server.py').write_bytes(source)
                with patch.object(os,'getuid',return_value=0,create=True):
                    with self.assertRaises(ValueError):exec(self.prefix(root,raw),{})
                self.assertEqual((root/'server.py').read_bytes(),source)

    def test_absent_mode_performs_no_injection(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(os,'getuid',return_value=0,create=True):
            root=Path(temp);raw=b'original\n';(root/'server.py').write_bytes(raw)
            exec(self.prefix(root,raw),{})
            self.assertEqual((root/'server.py').read_bytes(),raw)

    def proc_row(self,root,pid,parent,command,start='1234'):
        path=root/str(pid);path.mkdir()
        (path/'cmdline').write_bytes(b'\0'.join(command)+b'\0')
        (path/'status').write_text('Name:\tpython\nPPid:\t'+str(parent)+'\n')
        fields=['S']+['0']*19;fields[19]=start
        (path/'stat').write_text(str(pid)+' (worker (diagnostic)) '+' '.join(fields))

    def command(self):
        return [b'/usr/bin/python3',b'-I',b'-B',b'/opt/silverhill/workspace_control.py',
            b'--worker',b'1',b'reset-source',b'secretbin']

    def test_worker_selection_requires_exact_command_direct_parent_and_uniqueness(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.proc_row(root,101,99,self.command())
            self.proc_row(root,102,98,self.command())
            self.proc_row(root,103,99,self.command()+[b'unexpected'])
            record=faults.reset_worker(99,Path('/opt/silverhill/workspace_control.py'),root)
            self.assertEqual((record['pid'],record['start']),(101,'1234'))
            self.proc_row(root,104,99,self.command())
            with self.assertRaisesRegex(ValueError,'exactly one'):
                faults.reset_worker(99,Path('/opt/silverhill/workspace_control.py'),root)

    @unittest.skipUnless(sys.platform=='linux','pidfd signal contract is Linux-specific')
    def test_pidfd_signal_rechecks_identity_and_closes_descriptor_on_refusal(self):
        record={'pid':123,'parent':99,'start':'1','command':b'known'}
        controller=Path('/opt/silverhill/workspace_control.py')
        for changed in (False,True):
            with patch.object(faults,'reset_worker',return_value=record), \
                    patch.object(faults,'process_record',return_value=record if not changed else dict(record,start='2')), \
                    patch.object(faults.os,'pidfd_open',return_value=55) as opened, \
                    patch.object(faults.signal,'pidfd_send_signal') as send,patch.object(faults.os,'close') as close:
                if changed:
                    with self.assertRaisesRegex(ValueError,'changed after'):
                        faults.interrupt_worker(record,99,controller,signal.SIGTERM)
                    send.assert_not_called()
                else:
                    faults.interrupt_worker(record,99,controller,signal.SIGTERM)
                    send.assert_called_once_with(55,signal.SIGTERM)
                opened.assert_called_once_with(123);close.assert_called_once_with(55)

    def test_changed_diagnostic_mode_is_preserved(self):
        base=faults.load_base(INFRA/'pilot');Pilot=faults.make_pilot_class(base)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);mode=root/'mode';mode.write_bytes(b'changed')
            instance=Pilot('token',root,{},Mock());instance.owned_files[mode]=b'error\n'
            with self.assertRaisesRegex(ValueError,'mode changed'):instance.clear_mode(mode)
            self.assertEqual(mode.read_bytes(),b'changed')

    def test_attach_exit_check_does_not_signal_and_rejects_a_live_leftover(self):
        row={'pid':123,'start':'1','command':b'attach'}
        with patch.object(faults,'process_record',return_value=row), \
                patch.object(faults.time,'monotonic',side_effect=[0,6]), \
                patch.object(faults.signal,'pidfd_send_signal',create=True) as send:
            with self.assertRaisesRegex(ValueError,'attach client remains'):
                faults.wait_process_exit(row)
            send.assert_not_called()
        for current in (dict(row,start='2'),dict(row,command=b'')):
            with patch.object(faults,'process_record',return_value=current):faults.wait_process_exit(row)

    def test_fixture_cleanup_stops_owned_external_worker_before_container_cleanup(self):
        base=faults.load_base(INFRA/'pilot');Pilot=faults.make_pilot_class(base)
        instance=Pilot('token',Path('/private'),{},Mock())
        order=[];instance.stop_external_worker=Mock(side_effect=lambda:order.append('external'))
        with patch.object(base.Pilot,'cleanup',side_effect=lambda *a:order.append('containers')):
            instance.cleanup(set())
        self.assertEqual(order,['external','containers'])

    @unittest.skipUnless(sys.platform=='linux','Real pidfd signalling requires Linux')
    def test_real_pidfd_interrupts_only_the_matching_owned_child(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'controller.py';path.write_text('import time;time.sleep(30)\n')
            child=subprocess.Popen(['/usr/bin/python3','-I','-B',str(path),'--worker','1','reset-source','secretbin'],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                record=faults.reset_worker(os.getpid(),path)
                self.assertEqual(record['pid'],child.pid)
                faults.interrupt_worker(record,os.getpid(),path,signal.SIGTERM)
                self.assertEqual(child.wait(timeout=3),-signal.SIGTERM)
            finally:
                if child.poll() is None:child.kill()
                child.wait(timeout=3)

    def test_failed_reset_that_restarts_app_is_rejected_before_recovery(self):
        base=faults.load_base(INFRA/'pilot');Pilot=faults.make_pilot_class(base)
        instance=Pilot('token',Path('/private'),{},Mock())
        instance.wait_cooldown=Mock();instance.mode_file=Mock(return_value=Path('/private/mode'))
        instance.host_rpc=Mock(return_value='Expected diagnostic reset failure')
        instance.info=Mock(return_value={'State':{'Running':True}});instance.clear_mode=Mock()
        with self.assertRaisesRegex(ValueError,'automatically restarted'):
            instance.check_fault('error',b'fixture',{1:'app1',2:'app2'}, {})
        instance.clear_mode.assert_not_called()
        instance.host_rpc.assert_called_once_with('reset-source',ok=False)

    @unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0,'Real listener ownership requires Linux root')
    def test_excess_request_probe_exercises_real_production_listener(self):
        base=faults.load_base(INFRA/'pilot');Pilot=faults.make_pilot_class(base)
        controller_spec=importlib.util.spec_from_file_location('fault_limit_controller',INFRA/'workspace_control.py')
        control=importlib.util.module_from_spec(controller_spec);controller_spec.loader.exec_module(control)
        policy={'participant_access_enabled':True,'workspace_access_enabled':True,
            'workspaces':{'1':{}},'teams':{'1':{'secretbin':{}}}}
        broker=SimpleNamespace(trusted=lambda *a,**kw:None,
            load_workspace_module=lambda:SimpleNamespace(selection=lambda *a:None))
        errors=[];stop=threading.Event();original_handle=control.handle
        def handle(connection,team,policy):
            original_handle(connection,team,policy,
                worker=lambda *a:(True,json.dumps({'service':'secretbin','running':True})))
        with tempfile.TemporaryDirectory(prefix='fault-limit-',dir='/root') as temp:
            root=Path(temp)/'rpc';instance=Pilot('token',Path(temp),{},Mock())
            def serve():
                try:control.serve(policy,broker,stop.is_set)
                except BaseException as error:errors.append(error)
            with patch.object(base,'RPC',root),patch.object(control,'ROOT',root),patch.object(control,'handle',side_effect=handle):
                thread=threading.Thread(target=serve,daemon=True);thread.start()
                try:
                    deadline=time.monotonic()+3
                    while not (root/'team001/control.sock').exists():
                        if errors or time.monotonic()>deadline:self.fail('Diagnostic listener startup failed')
                        time.sleep(.01)
                    instance.check_listener_limit()
                    self.assertTrue(instance.report['listener_excess_request_rejection_tested'])
                finally:
                    stop.set();thread.join(4)
                    self.assertFalse(thread.is_alive())
                self.assertEqual(errors,[]);self.assertFalse(root.exists())

    def test_wrong_host_stops_before_package_or_provider_use(self):
        with patch.object(sys,'argv',['faults','--expected-host','other','--apply']), \
                patch.object(faults.sys,'platform','linux'),patch.object(faults.os,'geteuid',return_value=0,create=True), \
                patch.object(faults.platform,'machine',return_value='aarch64'), \
                patch.object(faults,'load_base') as load:
            with self.assertRaisesRegex(ValueError,'Reviewed root ARM64'):faults.main()
            load.assert_not_called()


if __name__=='__main__':unittest.main()
