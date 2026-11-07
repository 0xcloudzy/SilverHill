"""B27 only: real RPC-worker SIGKILL, inherited attach-pipe exit and recovery.

Reuses verified two-team setup/cleanup, with one declared source fault. Does not
repeat the four prior reset faults, cooldown/excess-request or shutdown pilots.
"""
import hashlib
import os
import signal
import sys
import threading
import time
import types
from pathlib import Path

FAULT_HARNESS_HASH = '0edb79151ab58f5a48dc5ab09d0bc40e4bcc64ddb765ffc9ddb49ec3b39d02ac'


def load_faults(directory):
    path=directory/'native_reset_faults.py';raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FAULT_HARNESS_HASH:
        raise ValueError('Frozen reset-fault harness differs')
    module=types.ModuleType('native_rpc_fault_harness');module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def validate_pipe_result(output, elapsed):
    if elapsed>5 or 'status -9' not in output or 'descendant held response pipe' not in output:
        raise ValueError('RPC did not promptly report the signal exit/inherited-pipe failure')


def make_pilot_class(base, faults):
    Parent=faults.make_pilot_class(base)
    class RpcPipePilot(Parent):
        def __init__(self,*args):
            super().__init__(*args)
            self.report.update(scope='native RPC-parent worker KILL/attach-pipe and explicit reset recovery',
                native_rpc_pipe_recovery_tested=False, prior_fault_suite_repeated=False)

        def run(self):
            self.reset_image=faults.RESET_IMAGE
            self.report.update(reset_image=self.reset_image,reset_image_retained=True,image_builds=0,
                controller_hard_deadline_seconds=420,fixture_lifetime_seconds=600)
            disk=os.statvfs('/')
            self.report['host_resources']={'logical_cpus':os.cpu_count(),
                'memory_mib':os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')//1024**2,
                'root_available_bytes':disk.f_bavail*disk.f_frsize}
            self.install()
            raw=None
            for team in (1,2):
                found=self.one_shot(self.create('seed',team),binary=True)
                if base.digest(found)!=base.SOURCE_HASH or raw is not None and found!=raw:
                    raise ValueError('Frozen pilot source differs')
                raw=found
            self.put(base.ROOT/'releases/secretbin/server.py',raw)
            self.start_daemon()
            apps={team:self.create('app',team) for team in (1,2)}
            records={team:{'username':'rpcpipe_'+self.token,'password':os.urandom(16).hex(),
                'marker':f'rpc-pipe-team{team}-'+self.token} for team in (1,2)}
            for team in (1,2):
                self.command(['start',self.create('workspace',team)])
                self.expected[self.broker.reset_helper_name(apps[team])]=(self.reset_image,True)
                self.rpc(team,'start');self.api(apps[team],records[team],'seed')
            self.wait_cooldown(1)
            mode_path=self.mode_file('kill');result={}
            def request():
                try:result['output']=self.host_rpc('reset-source',ok=False)
                except BaseException as error:result['error']=error
            thread=threading.Thread(target=request,daemon=True);thread.start()
            self.wait_for_fault('kill',thread)
            record=faults.reset_worker(self.daemon.pid,base.ROOT/'workspace_control.py')
            self.attach_client=faults.matching_child(record['pid'],
                [word.encode() for word in self.broker.DOCKER+['start','--attach',
                    self.broker.reset_helper_name(apps[1])]])
            started=time.monotonic()
            faults.interrupt_worker(record,self.daemon.pid,base.ROOT/'workspace_control.py',signal.SIGKILL)
            thread.join(5)
            if thread.is_alive():raise ValueError('RPC still waits for inherited attach pipe after worker exit')
            if 'error' in result:raise result['error']
            elapsed=time.monotonic()-started
            validate_pipe_result(result['output'],elapsed)
            faults.wait_process_exit(self.attach_client,seconds=3)
            helper=self.helper_info();journal=base.LOCKS/'team001-workspace-pause.json'
            if self.info(apps[1])['State']['Running'] or helper is None or not helper['State']['Running'] \
                    or not self.info('silverhill-team001-workspace')['State']['Paused'] or not journal.exists():
                raise ValueError('Expected stopped app/live helper/pause was not retained after RPC worker death')
            self.report['rpc_pipe_result']={'worker_exit_status':-9,'response_seconds_after_signal':round(elapsed,3),
                'explicit_pipe_error':True,'owned_attach_exited':True,'app_stayed_stopped':True,
                'live_helper_and_workspace_pause_observed':True,'recovery_complete':False}
            self.passed('real RPC worker KILL promptly reports failure, stops its attach descendant and preserves stopped app/live helper/pause')
            self.api(apps[2],records[2],'read')
            if self.source_hash(apps[2],'/workspace/server.py')!=base.SOURCE_HASH:
                raise ValueError('Neighbor source changed during RPC fault')
            self.clear_mode(mode_path);self.wait_cooldown(1)
            self.host_rpc('reset-source')
            if self.info(apps[1])['State']['Running'] or self.helper_info() is not None or journal.exists() \
                    or self.info('silverhill-team001-workspace')['State']['Paused']:
                raise ValueError('Explicit RPC recovery did not preserve stopped state or remove helper/pause')
            if self.source_hash('silverhill-team001-workspace','/workspace/challenges/secretbin/server.py')!=base.SOURCE_HASH:
                raise ValueError('RPC recovery did not restore frozen source')
            self.wait_cooldown(1);self.host_rpc('start')
            for team in (1,2):
                self.api(apps[team],records[team],'read')
                if self.source_hash(apps[team],'/workspace/server.py')!=base.SOURCE_HASH:
                    raise ValueError('Source differs after explicit RPC recovery')
            self.store.verify()
            self.report['rpc_pipe_result']['recovery_complete']=True
            self.report['native_rpc_pipe_recovery_tested']=True
            self.report['interrupted_reset_recovery_tested']=True
            self.passed('next explicit reset/start recovers the live helper/pause, restores source and retains both teams data')
    return RpcPipePilot


def main():
    faults=load_faults(Path(__file__).resolve().parent)
    return faults.main(pilot_factory=lambda base:make_pilot_class(base,faults),
        report_prefix='native-rpc-pipe',success_status='passed-native-rpc-pipe-recovery',
        entry_path=Path(__file__).resolve())


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
