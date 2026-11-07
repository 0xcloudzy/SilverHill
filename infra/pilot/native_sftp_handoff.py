"""Short native SSH/SFTP handoff diagnosis using an already verified image."""
import argparse
import contextlib
import hashlib
import io
import json
import os
import secrets
import signal
import subprocess
import sys
import types
from pathlib import Path

TRANSFER_SHA = '4bea21e9c2ea566a16cf0446a476657961657b10450e274eee7ac8957b2dd953'


def instrument(raw, log):
    """Only diagnostic copies change: binary stdout and all access checks remain."""
    prefix = ("import os as _os,sys as _sys,stat as _stat\n"
        "if _os.geteuid()!=0: raise PermissionError('Root diagnostic entry only')\n"
        f"_fd=_os.open({str(log)!r},_os.O_WRONLY|_os.O_APPEND|_os.O_NOFOLLOW)\n"
        "_info=_os.fstat(_fd)\n"
        "if not _stat.S_ISREG(_info.st_mode) or _info.st_uid!=0 or _info.st_nlink!=1 "
        "or _stat.S_IMODE(_info.st_mode)!=0o600: raise PermissionError('Untrusted diagnostic log')\n"
        "_os.dup2(_fd,2);_os.close(_fd)\n"
        "print('transfer broker entered',file=_sys.stderr,flush=True)\n"
        "def _trace(frame,event,arg):\n"
        "    if frame.f_code.co_filename.startswith('/opt/silverhill/'):\n"
        "        if event=='call': print('CALL '+frame.f_code.co_name,file=_sys.stderr,flush=True)\n"
        "        elif event=='exception': print('EXCEPTION '+arg[0].__name__+': '+str(arg[1])[:1200],file=_sys.stderr,flush=True)\n"
        "    return _trace\n"
        "_sys.settrace(_trace)\n")
    # Preserve shebang and every original byte after it.
    first, rest = raw.split(b'\n', 1)
    return first + b'\n' + prefix.encode() + rest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    raw = (directory/'native_workspace_transfer.py').read_bytes()
    if hashlib.sha256(raw).hexdigest() != TRANSFER_SHA:
        raise ValueError('Frozen transfer pilot differs')
    native = types.ModuleType('handoff_transfer');native.__file__ = str(directory/'native_workspace_transfer.py')
    exec(compile(raw,native.__file__,'exec'),native.__dict__)
    common = native.load_common(directory);faults = common.load_faults(directory)
    gate = (directory/'ssh_gate.py').read_bytes()
    if native.digest(gate) != common.GATE_HASH: raise ValueError('Frozen shell gate differs')
    extra = native.helpers(directory);capture = {}
    def factory(base):
        capture['base'] = base
        Parent = common.make_pilot_class(base,faults,gate)
        class Probe(Parent):
            def __init__(self,*values):super().__init__(*values);capture['probe'] = self
        return Probe
    previous = sys.argv[:]
    try:
        sys.argv = [sys.argv[0],'--expected-host',args.expected_host]
        with contextlib.redirect_stdout(io.StringIO()):
            faults.main(pilot_factory=factory,report_prefix='native-common-ssh',
                success_status='passed-native-common-ssh',entry_path=Path(__file__).resolve(),diagnostic_reset=False)
    finally:sys.argv = previous
    base = capture['base'];probe = capture['probe']
    for path in ('/usr/bin/sftp','/usr/bin/scp'):base.trusted(Path(path).resolve(strict=True))
    metadata = json.loads((directory/'workspace-transfer-arm64-20261108-1.json').read_text())
    image = json.loads(probe.command(['image','inspect',native.IMAGE]).stdout)[0]
    if metadata['config_id'] != native.IMAGE or metadata['archive_sha256'] != native.ARCHIVE_SHA \
            or image['Id'] != native.IMAGE or image['Os'] != 'linux' or image['Architecture'] != 'arm64' \
            or image['RootFS']['Layers'] != metadata['rootfs_layers'] \
            or image['Config'].get('User') != '1000:1000' or image['Config'].get('Volumes'):
        raise ValueError('Existing source-transfer workspace differs; no import fallback')
    print('Preflight passed: accepted core/storage, exact existing transfer image and 46 stopped originals.',flush=True)
    if not args.apply:return 0
    token = secrets.token_hex(8);work = base.DEPLOY/'reports'/('native-sftp-handoff-'+token);work.mkdir(mode=0o700)
    log = work/'transfer-broker.log';log.write_bytes(b'');log.chmod(0o600)
    original = set(probe.command(['ps','-aq','--no-trunc']).stdout.split())
    original_images = set(probe.command(['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
    prepared = dict(probe.raw,**extra)
    prepared['team_transfer.py'] = instrument(extra['team_transfer.py'],log)
    prepared['transfer_gate.py'] = extra['transfer_gate.py'].replace(
        b'    os.execv(executable, words)',
        b"    print('transfer dispatch: '+repr(os.environ.get('SSH_ORIGINAL_COMMAND','')[:160]),file=sys.stderr,flush=True)\n    os.execv(executable, words)")
    Parent = native.make_pilot_class(base,faults,common,gate,extra)
    config = common.ssh_config
    common.ssh_config = lambda value:config(value).replace('LogLevel ERROR','LogLevel VERBOSE')
    class Handoff(Parent):
        def run(self):
            self.reset_image = faults.RESET_IMAGE
            self.report.update(scope='diagnostic native authenticated shell/SFTP download only; existing image',
                source_transfer_acceptance=False,service_actions_tested=False,source_data_written=False)
            self.install();self.start_daemon()
            for team in (1,2):self.command(['start',self.create('workspace',team)])
            self.install_ssh()
            for team in (1,2):
                result = self.ssh(team,body='id -u\npwd\nexit\n')
                if '1000' not in result.stdout or '/workspace/challenges' not in result.stdout:
                    raise ValueError('Common shell handoff differs')
                before = self.source_hash(f'silverhill-team{team:03}-workspace','/workspace/challenges/secretbin/server.py')
                batch = work/f'download-team{team}.batch';target = work/f'download-team{team}.py'
                batch.write_text('pwd\nls\nget secretbin/server.py '+str(target)+'\n')
                result = self.host(['/usr/bin/sftp','-vvv',*self.file_options(team),'-b',str(batch),
                    common.USERS[team][0]+'@127.0.0.1'],check=False,timeout=35)
                (work/f'sftp-team{team}.stdout').write_text(result.stdout)
                (work/f'sftp-team{team}.stderr').write_text(result.stderr)
                self.report['last_sftp_returncode'] = result.returncode
                if result.returncode:raise ValueError('Authenticated SFTP failed; full client/listener/broker logs retained')
                if native.digest(target.read_bytes()) != before:
                    raise ValueError('Downloaded source differs')
                self.passed(f'team {team} shell and actual SFTP download use assigned native source workspace')
    pilot = Handoff(token,work,prepared,probe.store)
    print('Private report: '+str(work/'report.json'),flush=True)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,base.interrupted)
    signal.alarm(120)
    try:pilot.run();pilot.report['status'] = 'passed-native-sftp-handoff-only'
    except BaseException as error:
        pilot.report['status'] = 'failed';pilot.report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):pilot.report['operation_stderr'] = (error.stderr or '')[-2500:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        pilot.report['broker_diagnostic_tail'] = log.read_text(errors='replace')[-6500:]
        ssh_log = work/'sshd.log'
        if ssh_log.exists():pilot.report['ssh_diagnostic_tail'] = ssh_log.read_text(errors='replace')[-3500:]
        pilot.report['original_images_preserved'] = original_images == set(probe.command(
            ['image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}']).stdout.splitlines())
        if not pilot.report['original_images_preserved']:pilot.report['cleanup_errors'].append('Image inventory differs')
        if pilot.report['cleanup_errors']:pilot.report['status'] = 'failed-cleanup'
        (work/'report.json').write_text(json.dumps(pilot.report,indent=2)+'\n')
    print(json.dumps(pilot.report,indent=2));print('Report: '+str(work/'report.json'))
    return 0 if pilot.report['status'] == 'passed-native-sftp-handoff-only' else 1


if __name__ == '__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
