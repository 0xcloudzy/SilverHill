"""Common SSH preparation guards; no system account or real listener installation."""
import importlib.util
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_common_ssh_tests',INFRA/'pilot/native_common_ssh.py')
ssh=importlib.util.module_from_spec(spec);spec.loader.exec_module(ssh)
ROOT_LINUX=sys.platform=='linux' and os.geteuid()==0


class NativeCommonSsh(unittest.TestCase):
    def pilot(self,work=Path('/review')):
        faults=ssh.load_faults(INFRA/'pilot');base=faults.load_base(INFRA/'pilot')
        return ssh.make_pilot_class(base,faults,(INFRA/'ssh_gate.py').read_bytes())('token',work,{},Mock()),base

    def test_frozen_sources_and_gate_match(self):
        ssh.load_faults(INFRA/'pilot')
        self.assertEqual(ssh.digest((INFRA/'ssh_gate.py').read_bytes()),ssh.GATE_HASH)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'native_reset_faults.py').write_bytes(b'changed')
            with self.assertRaises(ValueError):ssh.load_faults(root)

    def effective(self):
        return {'port':str(ssh.PORT),'listenaddress':f'127.0.0.1:{ssh.PORT}',
            'forcecommand':'/opt/silverhill/ssh_gate.py','authenticationmethods':'publickey',
            'passwordauthentication':'no','kbdinteractiveauthentication':'no','permitrootlogin':'no',
            'permituserenvironment':'no','permituserrc':'no','permittty':'yes','disableforwarding':'yes',
            'authorizedkeysfile':str(ssh.KEYS)+'/%u','strictmodes':'yes'}

    def test_effective_configuration_refuses_weakened_controls(self):
        values=self.effective();render=lambda v:'\n'.join(key+' '+value for key,value in v.items())
        ssh.verify_effective(render(values))
        for key,value in [('listenaddress','0.0.0.0:22222'),('forcecommand','/bin/sh'),
                ('authenticationmethods','password'),('disableforwarding','no'),('permitrootlogin','yes')]:
            bad=dict(values);bad[key]=value
            with self.assertRaisesRegex(ValueError,'restrictions differ'):ssh.verify_effective(render(bad))

    def test_listener_is_loopback_only_separate_and_bounded(self):
        config=ssh.ssh_config(Path('/private/report'))
        self.assertIn('ListenAddress 127.0.0.1\n',config);self.assertNotIn('0.0.0.0',config)
        self.assertIn('ForceCommand /opt/silverhill/ssh_gate.py',config)
        self.assertIn('DisableForwarding yes',config)
        self.assertEqual(ssh.listener_args('/private/config')[:4],
            ['/usr/bin/timeout','--signal=TERM','--kill-after=3s','300s'])
        self.assertNotIn('/etc/ssh/sshd_config',ssh.listener_args('/private/config'))

    def test_sudoers_grants_only_broker_to_fresh_group(self):
        text=ssh.sudoers_text()
        self.assertIn('%silverhill-teams ALL=(root) NOPASSWD: /opt/silverhill/team_access.py *',text)
        self.assertNotIn('NOPASSWD: ALL',text);self.assertNotIn('/bin/sh',text)

    @unittest.skipUnless(sys.platform=='linux','Unix permission/search behavior requires Linux')
    def test_public_key_directory_is_searchable_despite_private_umask(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'keys';previous=os.umask(0o077)
            try:inode=ssh.create_public_keys_directory(path)
            finally:os.umask(previous)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o755)
            self.assertEqual(path.stat().st_ino,inode)

    def test_client_authentication_is_pinned_and_commands_have_no_local_shell(self):
        instance,base=self.pilot();instance.host=Mock(return_value=subprocess.CompletedProcess([],0,'ok',''))
        instance.ssh(2,'status secretbin',key_team=1)
        words=instance.host.call_args.args[0]
        self.assertIn('StrictHostKeyChecking=yes',words);self.assertIn('IdentitiesOnly=yes',words)
        self.assertEqual(words[words.index('-i')+1],str(instance.work/'client1'))
        self.assertEqual(words[-2:],['silverhill-team002@127.0.0.1','status secretbin'])
        self.assertNotIn('shell',instance.host.call_args.kwargs)

    def test_nonzero_client_cannot_be_claimed_as_success(self):
        instance,base=self.pilot();instance.host=Mock(return_value=subprocess.CompletedProcess([],1,'','refused'))
        with self.assertRaisesRegex(ValueError,'Unexpected SSH result'):instance.ssh(1)
        instance.ssh(1,allowed=False)

    def test_changed_account_is_never_deleted(self):
        instance,base=self.pilot();instance.accounts={'silverhill-team001':{'uid':18001}}
        instance.host=Mock()
        with patch.object(ssh,'port_free'),patch.object(ssh,'account_record',return_value={'uid':999}), \
                patch.object(base.Pilot,'cleanup'):
            instance.cleanup(set())
        instance.host.assert_not_called()
        self.assertTrue(any('Account changed' in error for error in instance.report['cleanup_errors']))

    @unittest.skipUnless(ROOT_LINUX,'Root-owned file metadata requires local Linux root')
    def test_changed_credential_preserves_all_files_before_removal(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);a=root/'a';b=root/'b';a.write_bytes(b'first');b.write_bytes(b'second')
            a.chmod(0o600);b.chmod(0o600)
            records={p:ssh.file_record(p) for p in (a,b)};b.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):ssh.remove_files(records)
            self.assertEqual(a.read_bytes(),b'first');self.assertEqual(b.read_bytes(),b'changed')

    @unittest.skipUnless(sys.platform=='linux','Loopback bind behavior is tested on target OS family')
    def test_existing_listener_cannot_be_treated_as_free(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            listener.bind(('127.0.0.1',0));listener.listen(1)
            with patch.object(ssh,'PORT',listener.getsockname()[1]):
                with self.assertRaises(OSError):ssh.port_free()

    @unittest.skipUnless(ROOT_LINUX,'Native key generation/ownership requires Linux root')
    def test_generated_credentials_are_tracked_and_removed_without_globs(self):
        with tempfile.TemporaryDirectory(dir='/root',prefix='ssh-keys-') as temp:
            instance,base=self.pilot(Path(temp));path=Path(temp)/'client1'
            instance.generate_key(path)
            self.assertEqual(set(instance.private_keys),{path,path.with_name('client1.pub')})
            self.assertTrue(path.with_name('client1.pub').read_text().startswith('ssh-ed25519 '))
            ssh.remove_files(instance.private_keys)
            self.assertFalse(path.exists());self.assertFalse(path.with_name('client1.pub').exists())

    @unittest.skipUnless(sys.platform=='linux','GNU timeout process behavior requires Linux')
    def test_timeout_guard_stops_its_term_resistant_child(self):
        with tempfile.TemporaryDirectory() as temp:
            marker=Path(temp)/'pid'
            program='import os,signal,time;from pathlib import Path;signal.alarm(3);signal.signal(signal.SIGTERM,signal.SIG_IGN);Path('+repr(str(marker))+').write_text(str(os.getpid()));time.sleep(5)'
            words=ssh.listener_args('/not-used')[:4]
            words[2]='--kill-after=0.3s';words[3]='0.4s'
            process=subprocess.Popen([*words,sys.executable,'-I','-B','-c',program],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
            try:
                self.assertNotEqual(process.wait(timeout=3),0)
                self.assertTrue(marker.exists())
                status=Path('/proc',marker.read_text(),'stat')
                deadline=time.monotonic()+1
                while status.exists() and status.read_text().rsplit(')',1)[1].split()[0] not in ('Z','X') and time.monotonic()<deadline:
                    time.sleep(.02)
                self.assertTrue(not status.exists() or status.read_text().rsplit(')',1)[1].split()[0] in ('Z','X'))
            finally:
                if process.poll() is None:process.kill()
                process.wait(timeout=2)

    def test_broker_entry_disables_helper_bytecode_without_python_B(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helper=root/'helper.py';helper.write_text('value=1\n')
            code='import importlib.util,runpy,sys;assert not sys.dont_write_bytecode;runpy.run_path(sys.argv[1],run_name="broker_probe");assert sys.dont_write_bytecode;spec=importlib.util.spec_from_file_location("probe_helper",sys.argv[2]);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)'
            subprocess.run([sys.executable,'-I','-c',code,str(INFRA/'team_access.py'),str(helper)],
                check=True,capture_output=True,text=True,timeout=5)
            self.assertFalse((root/'__pycache__').exists())


if __name__=='__main__':unittest.main()
