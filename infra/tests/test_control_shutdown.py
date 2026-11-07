"""Real process/signal shutdown regressions; no Docker, cloud or system paths."""
import importlib.util
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('control_shutdown_tests',INFRA/'workspace_control.py')
control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)

CHILD=r'''
import importlib.util,os,sys,time
from pathlib import Path
from types import SimpleNamespace
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
directory=Path(sys.argv[1]);root=Path(sys.argv[2]);active=Path(sys.argv[3]);mode=sys.argv[4]
controller=load('shutdown_controller',directory/'workspace_control.py')
broker=load('shutdown_broker',directory/'team_access.py')
controller.ROOT=root
controller.os.geteuid=lambda:0
policy={'workspaces':{'1':{}},'teams':{'1':{'secretbin':{}}},
        'participant_access_enabled':False,'workspace_access_enabled':False}
stub=SimpleNamespace(interrupted=broker.interrupted,trusted=lambda *a,**kw:None,
    load_workspace_module=lambda:SimpleNamespace(selection=lambda *a:None))
controller.load_broker=lambda:(stub,policy)
if mode=='active':
    def bounded_test_request(connection,team,policy):
        try:
            connection.recv(1);active.write_text('active');time.sleep(.4)
            connection.sendall(b'drained')
        finally:connection.close()
    controller.handle=bounded_test_request
sys.argv=['workspace_control.py']
os.umask(0o077)
controller.main()
'''


class ControlShutdown(unittest.TestCase):
    def worker_result(self,code,raw):
        process=Mock(returncode=code);process.poll.return_value=code
        selector=Mock();selector.get_map.side_effect=[True,False]
        selector.select.side_effect=[[(SimpleNamespace(fileobj=process.stdout),1)],[]]
        with patch.object(control.subprocess,'Popen',return_value=process), \
                patch.object(control.selectors,'DefaultSelector') as create, \
                patch.object(control.os,'read',return_value=raw),patch.object(control,'require_worker_wait'), \
                patch.object(control,'peek_worker_exit',return_value=code),patch.object(control,'finish_worker'):
            create.return_value.__enter__.return_value=selector
            return control.bounded_worker('1',['status','secretbin'])

    def test_empty_failed_worker_output_is_explicit_and_success_stays_empty(self):
        for code in (7,-9):
            self.assertEqual(self.worker_result(code,b' \n'),
                (False,f'Service worker exited with status {code}; organizer review required'))
        self.assertEqual(self.worker_result(0,b''),(True,''))

    def test_existing_worker_error_context_is_preserved(self):
        self.assertEqual(self.worker_result(1,b'reset failed with context\n'),
            (False,'reset failed with context\n'))
        self.assertEqual(self.worker_result(-9,b'reset started\n'),
            (False,'Service worker exited with status -9; organizer review required\nreset started\n'))

    @unittest.skipUnless(sys.platform=='linux','Real killed-worker pipe behavior requires Linux')
    def test_real_sigkill_worker_with_no_output_gets_explicit_error(self):
        original=subprocess.Popen
        for prefix,detail in [('', ''),('print("reset started",flush=True);','\nreset started\n')]:
            def child(args,**kwargs):
                return original([sys.executable,'-I','-B','-c',
                    'import os,signal;'+prefix+'os.kill(os.getpid(),signal.SIGKILL)'],**kwargs)
            with patch.object(control.subprocess,'Popen',side_effect=child):
                result=control.bounded_worker('1',['status','secretbin'])
            self.assertEqual(result,(False,'Service worker exited with status -9; organizer review required'+detail))

    def test_worker_retains_broker_interrupt_handler(self):
        policy={'workspaces':{'1':{}},'teams':{'1':{'secretbin':{}}},
            'participant_access_enabled':True,'workspace_access_enabled':True}
        broker=Mock();broker.target.return_value='selected'
        with patch.object(sys,'argv',['control','--worker','1','status','secretbin']), \
                patch.object(control.sys,'platform','linux'),patch.object(control.os,'geteuid',return_value=0,create=True), \
                patch.object(control,'load_broker',return_value=(broker,policy)),patch.object(control.signal,'signal') as handler:
            control.main()
        handler.assert_any_call(signal.SIGTERM,broker.interrupted)
        handler.assert_any_call(signal.SIGINT,broker.interrupted)
        broker.execute.assert_called_once_with(policy,'selected','1','secretbin','status')

    def run_shutdown(self,mode):
        with tempfile.TemporaryDirectory(prefix='silverhill-stop-') as tmp:
            root=Path(tmp)/'control';active=Path(tmp)/'active'
            child=subprocess.Popen([sys.executable,'-I','-B','-c',CHILD,str(INFRA),str(root),str(active),mode],
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            client=None
            try:
                deadline=time.monotonic()+4
                while not (root/'team001/control.sock').exists():
                    if child.poll() is not None or time.monotonic()>deadline:self.fail('Test listener failed to start')
                    time.sleep(.01)
                if mode=='active':
                    client=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);client.settimeout(3)
                    client.connect(str(root/'team001/control.sock'));client.sendall(b'x')
                    while not active.exists():
                        if time.monotonic()>deadline:self.fail('Test request failed to dispatch')
                        time.sleep(.01)
                else:time.sleep(.1)
                child.send_signal(signal.SIGTERM)
                if mode=='active':
                    time.sleep(.05);child.send_signal(signal.SIGTERM)
                    self.assertEqual(client.recv(100),b'drained')
                stdout,stderr=child.communicate(timeout=3)
                self.assertEqual(child.returncode,0,(stdout,stderr))
                self.assertFalse(root.exists(),'Socket directories were not cleaned')
            finally:
                if client:client.close()
                if child.poll() is None:child.kill()
                child.communicate(timeout=3)

    @unittest.skipUnless(sys.platform=='linux','Real SIGTERM/Unix socket behavior requires Linux')
    def test_idle_controller_sigterm_exits_and_cleans_sockets(self):self.run_shutdown('idle')

    @unittest.skipUnless(sys.platform=='linux','Real SIGTERM/Unix socket behavior requires Linux')
    def test_repeated_sigterm_drains_inflight_request_and_cleans_sockets(self):self.run_shutdown('active')


if __name__=='__main__':unittest.main()
