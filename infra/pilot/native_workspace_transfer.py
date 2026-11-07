"""New source-transfer SSH entry acceptance; preserves old common-SSH/core bytes."""
import argparse
import contextlib
import hashlib
import io
import json
import os
import secrets
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

COMMON_SHA = '47e8ac4c1a7fc9d08c82f75833b786522d88ebdee8e0aef1d41b29dad2c95d35'
IMAGE = 'sha256:c5f12e3dd4a73e8954816518f6a5c8b780cc48701d6fe5ec36155a9aa864011d'
ARCHIVE = 'workspace-transfer-arm64-20261108-1.tar'
ARCHIVE_SHA = 'b50c4ef59a45d20efc565581c695342a629d79d3dc0493002626a5cffb911636'
EXTRA = {'team_transfer.py', 'transfer_gate.py'}
FORCE = '/opt/silverhill/transfer_gate.py'


def digest(raw): return hashlib.sha256(raw).hexdigest()


def load_common(directory):
    path = directory/'native_common_ssh.py'; raw = path.read_bytes()
    if digest(raw) != COMMON_SHA: raise ValueError('Accepted common SSH fixture changed')
    module = types.ModuleType('new_transfer_common'); module.__file__ = str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def verify_effective(text):
    values = dict(row.split(' ',1) for row in text.splitlines() if ' ' in row)
    expected = dict(port='22222',listenaddress='127.0.0.1:22222',forcecommand=FORCE,
        authenticationmethods='publickey',passwordauthentication='no',kbdinteractiveauthentication='no',
        permitrootlogin='no',permituserenvironment='no',permituserrc='no',permittty='yes',
        disableforwarding='yes',authorizedkeysfile='/etc/ssh/silverhill/%u',strictmodes='yes')
    if any(values.get(key)!=value for key,value in expected.items()):
        raise ValueError('Effective source-transfer SSH restrictions differ')


def helpers(directory):
    document = json.loads((directory/'transfer-manifest.json').read_text(encoding='utf-8'))
    if set(document) != {'schema','files'} or document['schema'] != 1 or set(document['files']) != EXTRA:
        raise ValueError('Unexpected transfer helper manifest')
    result = {}
    for name,checksum in document['files'].items():
        path=directory/name;info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>65536:
            raise ValueError('Untrusted transfer helper input')
        raw=path.read_bytes()
        if digest(raw)!=checksum:raise ValueError('Transfer helper differs: '+name)
        result[name]=raw
    return result


def verify_image(candidate, metadata):
    if metadata['config_id'] != IMAGE or metadata['archive_sha256'] != ARCHIVE_SHA \
            or candidate['Id'] != IMAGE or candidate['Architecture'] != 'arm64' or candidate['Os'] != 'linux' \
            or candidate['RootFS']['Layers'] != metadata['rootfs_layers'] \
            or candidate['Config'].get('User') != '1000:1000' or candidate['Config'].get('Volumes'):
        raise ValueError('Source-transfer workspace image differs')


def make_pilot_class(base, faults, common, gate, extra):
    original_policy=base.make_policy
    def policy(reset,shell):
        result=original_policy(reset,shell); result['workspace_file_transfer_enabled']=True; return result
    base.make_policy=policy; base.SHELL=IMAGE
    config=common.ssh_config; sudo=common.sudoers_text
    common.ssh_config=lambda work:config(work).replace('/opt/silverhill/ssh_gate.py',FORCE).replace('LogLevel ERROR','LogLevel VERBOSE')
    common.sudoers_text=lambda:sudo()+'%'+common.GROUP+' ALL=(root) NOPASSWD: /opt/silverhill/team_transfer.py ""\n'
    common.verify_effective=verify_effective
    Parent=common.make_pilot_class(base,faults,gate)

    class TransferPilot(Parent):
        def __init__(self,*args):
            super().__init__(*args);self.transfer_clients=[]
            self.report.update(scope='native common SSH plus workspace SFTP/modern SCP; dedicated loopback only',
                native_source_transfer_tested=False,external_participant_device_tested=False,
                new_workspace_image=IMAGE,transfer_connection_seconds=300,transfer_slots_per_team=2)

        def install(self):
            super().install()
            (base.ROOT/'transfer_gate.py').chmod(0o755)
            (base.ROOT/'team_transfer.py').chmod(0o700)

        def file_options(self,team,key_team=None):
            return ['-F','/dev/null','-P',str(common.PORT),'-i',str(self.work/f'client{key_team or team}'),
                '-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes',
                '-o','UserKnownHostsFile='+str(self.work/'known_hosts'),'-o','ConnectTimeout=5']

        def sftp(self,team,lines,ok=True,key_team=None):
            batch=self.work/('sftp-'+secrets.token_hex(4));batch.write_text('\n'.join(lines)+'\n');batch.chmod(0o600)
            result=self.host(['/usr/bin/sftp',*self.file_options(team,key_team),'-b',str(batch),
                common.USERS[team][0]+'@127.0.0.1'],check=False,timeout=35)
            batch.with_suffix('.result.json').write_text(json.dumps(dict(
                returncode=result.returncode,stdout=result.stdout,stderr=result.stderr),indent=2)+'\n')
            if (result.returncode==0)!=ok:raise ValueError('Unexpected authenticated SFTP result: '+result.stderr[-1400:])
            return result

        def slots_locked(self):
            import fcntl
            busy=0
            for index in range(2):
                path=base.LOCKS/f'team001-transfer-{index}.lock'
                if not path.exists():continue
                descriptor=os.open(path,os.O_RDWR|os.O_NOFOLLOW)
                try:
                    try:fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:busy+=1
                finally:os.close(descriptor)
            return busy

        def admission_test(self):
            for _ in range(2):
                proc=subprocess.Popen(['/usr/bin/sftp',*self.file_options(1),'-b','-',
                    common.USERS[1][0]+'@127.0.0.1'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,start_new_session=True,env=base.ENV)
                self.transfer_clients.append(proc)
            end=time.monotonic()+10
            while self.slots_locked()!=2:
                if any(p.poll() is not None for p in self.transfer_clients) or time.monotonic()>end:
                    raise ValueError('Two actual SFTP sessions did not hold admission')
                time.sleep(.1)
            refused=self.sftp(1,['pwd'],ok=False)
            # OpenSSH discards subsystem stderr. An ordinary exec request to the
            # same exact gate preserves it and must hit the same admission guard.
            refused=self.ssh(1,'internal-sftp',allowed=False)
            if 'Two file transfers' not in refused.stderr:raise ValueError('Excess transfer was not explicitly refused')
            for proc in self.transfer_clients:
                _,error=proc.communicate(input=b'',timeout=10)
                if proc.returncode:raise ValueError('Idle SFTP close failed: '+error.decode(errors='replace')[-400:])
            if self.slots_locked():raise ValueError('Transfer slots remained held after disconnect')
            self.sftp(1,['pwd'])
            self.passed('two aggregate live SFTP slots refuse a third, then release and admit a new connection')

        def run(self):
            self.reset_image=faults.RESET_IMAGE
            self.report.update(reset_image=self.reset_image,image_builds=0,ssh_listener_seconds=300,
                fixture_lifetime_seconds=600,controller_hard_deadline_seconds=420)
            self.install();raw=None
            for team in (1,2):
                found=self.one_shot(self.create('seed',team),binary=True)
                if base.digest(found)!=base.SOURCE_HASH or raw is not None and raw!=found:raise ValueError('Frozen starter differs')
                raw=found
            self.put(base.ROOT/'releases/secretbin/server.py',raw);self.start_daemon()
            apps={team:self.create('app',team) for team in (1,2)}
            for team in (1,2):
                workspace=self.create('workspace',team);self.command(['start',workspace])
                self.command(['exec',workspace,'/usr/local/libexec/sftp-server','-Q','requests'])
                self.expected[self.broker.reset_helper_name(apps[team])]=(self.reset_image,True)
            self.install_ssh()
            for team in (1,2):
                output=self.ssh(team,body='id -u\npwd\ntest -f secretbin/server.py && echo COMMON_OK\nexit\n').stdout
                if not all(value in output for value in ('1000','/workspace/challenges','COMMON_OK')):
                    raise ValueError('Common shell regressed with transfer entry')
                # Exercise the same authenticated broker with EOF before the
                # subsystem exchange, so pre-protocol errors remain visible.
                for request in ('internal-sftp','internal-sftp '):self.ssh(team,request)
                download=self.work/f'download{team}.py'
                self.sftp(team,['pwd','ls','get secretbin/server.py '+str(download)])
                if download.read_bytes()!=raw:raise ValueError('SFTP starter download differs')
            self.passed('both key-authenticated common shells and SFTP reach only their own native source workspace')
            wrong=self.sftp(2,['pwd'],ok=False,key_team=1)
            if 'Permission denied' not in wrong.stderr:raise ValueError('Wrong-team SFTP key did not fail authentication')
            for value in ('sh -c id','shell secretbin;id','internal-sftp --team 2','scp -t secretbin'):
                result=self.ssh(1,value,allowed=False)
                if 'Use:' not in result.stderr:raise ValueError('Expected command restriction absent')
            if 'administratively prohibited' not in self.ssh(1,extra=('-W','127.0.0.1:22222'),allowed=False).stderr:
                raise ValueError('Forwarding rejection absent')
            self.passed('wrong-team SFTP keys, host/injected/legacy-SCP commands, subsystem arguments and forwarding are refused')
            payload=self.work/'binary.bin';payload.write_bytes(bytes(range(256))*4)
            target=self.work/'roundtrip.bin'
            self.sftp(1,['put '+str(payload)+' secretbin/probe.bin','rename secretbin/probe.bin secretbin/renamed.bin',
                'get secretbin/renamed.bin '+str(target)])
            if target.read_bytes()!=payload.read_bytes():raise ValueError('SFTP binary roundtrip differs')
            for path in ('/etc/passwd','/data/probe','/var/run/docker.sock','secretbin/../../../../etc/passwd',
                    '/workspace/challenges/team002/server.py'):
                self.sftp(1,['put '+str(payload)+' '+path],ok=False)
            for path in ('/data/probe','/var/run/docker.sock','/etc/shadow','/run/silverhill-control/control.sock',
                    '/workspace/challenges/team002/server.py'):
                self.sftp(1,['get '+path+' '+str(self.work/'denied')],ok=False)
            self.sftp(1,['ln -s secretbin/server.py secretbin/link'],ok=False)
            self.sftp(1,['ln secretbin/server.py secretbin/hardlink'],ok=False)
            self.passed('real SFTP binary upload/rename/download works; host/data/other-team paths and link requests are denied')
            scp=self.work/'scp-marker.txt';scp.write_bytes(b'modern-scp\n')
            self.host(['/usr/bin/scp',*self.file_options(1),str(scp),common.USERS[1][0]+'@127.0.0.1:secretbin/scp-marker.txt'])
            self.sftp(1,['get secretbin/scp-marker.txt '+str(self.work/'scp-copy.txt')])
            if (self.work/'scp-copy.txt').read_bytes()!=scp.read_bytes():raise ValueError('Modern SCP copy differs')
            self.passed('modern SCP uses the same authenticated workspace SFTP transport')
            self.admission_test()
            records={team:{'username':'sftp_'+self.token,'password':secrets.token_hex(16),'marker':f'sftp-data-{team}-'+self.token} for team in (1,2)}
            for team in (1,2):self.ssh(team,'start secretbin');self.api(apps[team],records[team],'seed')
            changed=raw+b'\n# source uploaded with SFTP\n'
            upload=self.work/'upload.py';upload.write_bytes(changed)
            self.sftp(1,['put '+str(upload)+' secretbin/server.py'])
            if self.source_hash(apps[1],'/workspace/server.py')!=base.digest(changed) or self.source_hash(apps[2],'/workspace/server.py')!=base.SOURCE_HASH:
                raise ValueError('Uploaded source did not remain team-scoped')
            self.wait_cooldown(1);self.ssh(1,'stop secretbin')
            self.sftp(1,['get secretbin/server.py '+str(self.work/'stopped.py')])
            if (self.work/'stopped.py').read_bytes()!=changed:raise ValueError('Stopped-app source transfer failed')
            self.wait_cooldown(1);self.ssh(1,'start secretbin');self.api(apps[1],records[1],'read')
            if self.source_hash(apps[1],'/workspace/server.py')!=base.digest(changed):raise ValueError('Uploaded source lost at restart')
            self.passed('SFTP edit reaches own app only, survives stop/start and remains accessible with app stopped')
            self.wait_cooldown(1);self.ssh(1,'reset-source secretbin')
            self.sftp(1,['get secretbin/server.py '+str(self.work/'reset.py')])
            if (self.work/'reset.py').read_bytes()!=raw:raise ValueError('Source reset did not restore downloadable starter')
            for team in (1,2):self.api(apps[team],records[team],'read')
            self.store.verify();self.report['native_source_transfer_tested']=True
            self.passed('brokered source reset restores downloadable starter and retains both teams application data')

        def cleanup(self,original):
            import fcntl
            try:
                control=base.load('workspace_control.py',self.raw['workspace_control.py'],base.ROOT/'workspace_control.py')
                for process in self.transfer_clients:
                    if process.poll() is None:control.finish_worker(process)
                if self.sshd is not None and self.sshd.poll() is None:control.finish_worker(self.sshd)
                if base.LOCKS in self.owned and base.LOCKS.exists():
                    if base.LOCKS.lstat().st_ino!=self.owned[base.LOCKS]:raise ValueError('Transfer lock directory changed')
                    for team in (1,2):
                        for slot in (0,1):
                            path=base.LOCKS/f'team{team:03}-transfer-{slot}.lock'
                            if not path.exists() and not path.is_symlink():continue
                            record=common.file_record(path)
                            if record['mode']&0o077 or path.lstat().st_nlink!=1 or path.read_bytes()!=b'':
                                raise ValueError('Transfer admission file changed; preserve')
                            descriptor=os.open(path,os.O_RDWR|os.O_NOFOLLOW)
                            try:fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB);path.unlink()
                            finally:os.close(descriptor)
            except Exception as error:self.report['cleanup_errors'].append('Transfer cleanup: '+str(error))
            super().cleanup(original)
    return TransferPilot


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-host',required=True)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--reuse-verified-image',action='store_true',
        help='Require the exact already imported candidate; no image load or fallback')
    args=parser.parse_args()
    directory=Path(__file__).resolve().parent;common=load_common(directory);faults=common.load_faults(directory)
    gate=(directory/'ssh_gate.py').read_bytes()
    if digest(gate)!=common.GATE_HASH:raise ValueError('Accepted shell gate differs')
    extra=helpers(directory);capture={}
    def factory(base):
        capture['base']=base
        Parent=common.make_pilot_class(base,faults,gate)
        class Probe(Parent):
            def __init__(self,*values):super().__init__(*values);capture['probe']=self
        return Probe
    original_argv=sys.argv[:]
    try:
        sys.argv=[sys.argv[0],'--expected-host',args.expected_host]
        with contextlib.redirect_stdout(io.StringIO()):
            faults.main(pilot_factory=factory,report_prefix='native-common-ssh',
                success_status='passed-native-common-ssh',entry_path=Path(__file__).resolve(),diagnostic_reset=False)
    finally:sys.argv=original_argv
    base=capture['base'];probe=capture['probe']
    for path in ('/usr/bin/sftp','/usr/bin/scp'):base.trusted(Path(path).resolve(strict=True))
    metadata=json.loads((directory/'workspace-transfer-arm64-20261108-1.json').read_text())
    if metadata['config_id']!=IMAGE or metadata['archive_sha256']!=ARCHIVE_SHA:raise ValueError('Workspace metadata differs')
    archive=directory/ARCHIVE
    if args.reuse_verified_image:
        verify_image(json.loads(probe.command(['image','inspect',metadata['tag']]).stdout)[0],metadata)
    else:
        info=archive.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size!=44307968:raise ValueError('Unexpected workspace archive')
        checksum=hashlib.sha256()
        with archive.open('rb') as source:
            while raw:=source.read(1024**2):checksum.update(raw)
        if checksum.hexdigest()!=ARCHIVE_SHA:raise ValueError('Workspace archive checksum differs')
        if probe.command(['image','inspect',metadata['tag']],check=False).returncode==0:
            raise ValueError('Candidate workspace tag already exists; preserve and review before retrying')
    docker_root=Path(probe.command(['info','--format','{{.DockerRootDir}}']).stdout.strip())
    import shutil
    usage=shutil.disk_usage(docker_root)
    if usage.free<max(2*1024**3,usage.total//10)+256*1024**2:raise ValueError('Insufficient Docker backing-disk reserve')
    print('Preflight passed: accepted SSH/core/storage, 46 stopped originals and verified transfer image input.',flush=True)
    if not args.apply:return 0
    token=secrets.token_hex(8);work=base.DEPLOY/'reports'/('native-workspace-sftp-'+token);work.mkdir(mode=0o700)
    print('Private report: '+str(work/'report.json'),flush=True)
    image_state=dict(status='existing-image-verification-started' if args.reuse_verified_image else 'image-import-started',
        game_fixtures_created=False,archive_sha256=ARCHIVE_SHA,image_import_requested=not args.reuse_verified_image)
    (work/'image-import.json').write_text(json.dumps(image_state,indent=2)+'\n')
    old_images=set(probe.command(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
    original=set(probe.command(['ps','-aq','--no-trunc']).stdout.split())
    try:
        if not args.reuse_verified_image:probe.command(['image','load','-i',str(archive)],timeout=120)
        candidate=json.loads(probe.command(['image','inspect',metadata['tag']]).stdout)[0]
        verify_image(candidate,metadata)
        image_state['status']='existing-workspace-verified-not-service-tested' if args.reuse_verified_image else 'workspace-imported-not-service-tested'
    except BaseException as error:
        image_state.update(status='failed-image-import',error=type(error).__name__+': '+str(error),partial_images_retained=True)
        raise
    finally:(work/'image-import.json').write_text(json.dumps(image_state,indent=2)+'\n')
    raw=dict(probe.raw,**extra)
    if len(original)!=46 or original!=set(probe.command(['ps','-aq','--no-trunc']).stdout.split()) \
            or probe.command(['ps','-q']).stdout.strip():raise ValueError('Workloads changed during image import; no fixture started')
    probe.store.verify();probe.store.no_containers()
    Pilot=make_pilot_class(base,faults,common,gate,extra);pilot=Pilot(token,work,raw,probe.store)
    pilot.report.update(image_imported=not args.reuse_verified_image,
        transfer_gate_sha256=digest(extra['transfer_gate.py']),
        openssh_single_trailing_space_supported=True)
    (work/'runner.py').write_bytes(Path(__file__).read_bytes())
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,base.interrupted)
    signal.alarm(480)
    try:pilot.run();pilot.report['status']='passed-native-workspace-sftp'
    except BaseException as error:
        pilot.report['status']='failed';pilot.report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):pilot.report['operation_stderr']=(error.stderr or '')[-2000:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        pilot.report['original_images_preserved']=old_images<=set(probe.command(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
        if not pilot.report['original_images_preserved']:pilot.report['cleanup_errors'].append('Original image/tag inventory differs')
        if pilot.report['cleanup_errors']:pilot.report['status']='failed-cleanup'
        (work/'report.json').write_text(json.dumps(pilot.report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(pilot.report,indent=2));print('Report: '+str(work/'report.json'))
    return 0 if pilot.report['status']=='passed-native-workspace-sftp' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
