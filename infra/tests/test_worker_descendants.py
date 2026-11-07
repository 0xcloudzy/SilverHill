"""Real local worker/descendant pipe regressions; no Docker or cloud."""
import importlib.util
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('descendant_control_tests',INFRA/'workspace_control.py')
control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)

WORKER=r'''
import os,signal,subprocess,sys,time
from pathlib import Path
signal.alarm(8)
marker=Path(sys.argv[1]);mode=sys.argv[2]
program='import os,signal,time;from pathlib import Path;signal.alarm(6);signal.signal(signal.SIGTERM,signal.SIG_IGN);Path('+repr(str(marker))+').write_text(str(os.getpid()));time.sleep(4)'
subprocess.Popen([sys.executable,'-I','-B','-c',program])
deadline=time.monotonic()+2
while not marker.exists():
    if time.monotonic()>deadline:raise RuntimeError('Descendant did not become ready')
    time.sleep(.01)
print('worker-ready',flush=True)
if mode=='kill':os.kill(os.getpid(),signal.SIGKILL)
elif mode=='success':sys.exit(0)
elif mode=='live':time.sleep(4)
else:raise ValueError('Unexpected fixture mode')
'''


@unittest.skipUnless(sys.platform=='linux','Process-group and wait ownership behavior requires Linux')
class WorkerDescendants(unittest.TestCase):
    def live(self,pid):
        try:
            text=Path('/proc',str(pid),'stat').read_text()
            return text.rsplit(')',1)[1].split()[0] not in ('Z','X')
        except FileNotFoundError:return False

    def run_case(self,mode):
        with tempfile.TemporaryDirectory(prefix='worker-pipe-') as temp:
            marker=Path(temp)/'descendant-pid'
            original=subprocess.Popen
            children=[]
            def launch(args,**kwargs):
                process=original([sys.executable,'-I','-B','-c',WORKER,str(marker),mode],**kwargs)
                children.append(process);return process
            sentinel=original([sys.executable,'-I','-B','-c','import signal,time;signal.alarm(8);time.sleep(6)'],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
            try:
                started=time.monotonic()
                with patch.object(control.subprocess,'Popen',side_effect=launch), \
                        patch.object(control,'WORKER_TIMEOUT',.3 if mode=='live' else 95), \
                        patch.object(control,'WORKER_TERM_GRACE',.3):
                    result=control.bounded_worker('1',['status','secretbin'])
                elapsed=time.monotonic()-started
                self.assertLess(elapsed,2.5,'Inherited pipe delayed detection of exited worker')
                self.assertFalse(result[0],result)
                self.assertIn('deadline' if mode=='live' else 'response pipe',result[1])
                self.assertIn('worker-ready',result[1])
                if mode=='kill':self.assertIn('status -9',result[1])
                self.assertIsNone(sentinel.poll(),'Unrelated process was signalled')
                pid=int(marker.read_text())
                deadline=time.monotonic()+1
                while self.live(pid) and time.monotonic()<deadline:time.sleep(.02)
                self.assertFalse(self.live(pid),'Owned descendant remains active')
                self.assertIsNotNone(children[0].returncode)
            finally:
                if sentinel.poll() is None:sentinel.terminate()
                sentinel.wait(timeout=2)
                for child in children:
                    if child.poll() is None:child.kill()
                    child.wait(timeout=2)
                # The synthetic descendant has its own short alarm even if the
                # old implementation fails this regression before group cleanup.

    def test_killed_worker_descendant_pipe_fails_promptly_and_stops_owned_group(self):self.run_case('kill')

    def test_zero_exit_with_inherited_pipe_is_not_reported_as_success(self):self.run_case('success')

    def test_timeout_stops_live_worker_and_term_resistant_descendant(self):self.run_case('live')

    def test_buffered_normal_output_is_not_lost_or_misclassified(self):
        original=subprocess.Popen
        def launch(args,**kwargs):
            return original([sys.executable,'-I','-B','-c','import sys;sys.stdout.write("a"*7000)'],**kwargs)
        with patch.object(control.subprocess,'Popen',side_effect=launch):
            self.assertEqual(control.bounded_worker('1',['status','secretbin']),(True,'a'*7000))

    def test_output_limit_stops_worker_and_preserves_failure_reason(self):
        original=subprocess.Popen
        def launch(args,**kwargs):
            return original([sys.executable,'-I','-B','-c',
                'import signal,time;signal.alarm(5);print("a"*10000,flush=True);time.sleep(4)'],**kwargs)
        with patch.object(control.subprocess,'Popen',side_effect=launch):
            result=control.bounded_worker('1',['status','secretbin'])
        self.assertFalse(result[0]);self.assertTrue(result[1].startswith('Output limit reached'))


class WorkerWaitGuards(unittest.TestCase):
    def test_missing_wait_support_refuses_before_start(self):
        with patch.object(control.os,'waitid',None,create=True),patch.object(control.subprocess,'Popen') as launch:
            with self.assertRaisesRegex(ValueError,'waitid/WNOWAIT'):control.bounded_worker('1',['status','secretbin'])
            launch.assert_not_called()

    def test_lost_wait_ownership_never_signals_process_group(self):
        with patch.object(control,'peek_worker_exit',side_effect=ValueError('Worker wait ownership lost')), \
                patch.object(control.os,'killpg',create=True) as send:
            with self.assertRaisesRegex(ValueError,'ownership lost'):
                control.signal_worker_group(type('OwnedProcess',(),{'pid':123})(),signal.SIGTERM)
            send.assert_not_called()

    def test_group_stop_happens_before_reap(self):
        events=[]
        process=type('OwnedProcess',(),{'pid':123,'wait':lambda self,**kw:events.append('reap')})()
        with patch.object(control,'peek_worker_exit',return_value=-9), \
                patch.object(control,'signal_worker_group',side_effect=lambda *a:events.append('group-stop')), \
                patch.object(control.signal,'SIGKILL',9,create=True):
            control.finish_worker(process)
        self.assertEqual(events,['group-stop','reap'])


if __name__=='__main__':unittest.main()
