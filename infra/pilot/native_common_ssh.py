"""Actual common-workspace SSH, loopback-only; no VPN/public access/game acceptance."""
import hashlib
import json
import os
import socket
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

HARNESS_HASH='163c139850cbc6ed33dbdaf3c0ed7932f25f09f8b6d363f3a9f34123d003ad3f'
GATE_HASH='b7c4cbde136579ee443cd10bb22bfd481144b9ecb91fa5897db263a34cfc1e2f'
KEYS=Path('/etc/ssh/silverhill')
SUDOERS=Path('/etc/sudoers.d/silverhill-common-ssh-pilot')
GROUP='silverhill-teams';GID=18000;PORT=22222
USERS={1:('silverhill-team001',18001),2:('silverhill-team002',18002)}
TOOLS=('/usr/sbin/sshd','/usr/bin/ssh','/usr/bin/ssh-keygen','/usr/bin/sudo',
       '/usr/sbin/visudo','/usr/sbin/groupadd','/usr/sbin/groupdel',
       '/usr/sbin/useradd','/usr/sbin/userdel','/usr/bin/timeout')


def digest(raw):return hashlib.sha256(raw).hexdigest()


def load_faults(directory):
    path=directory/'native_reset_faults.py';raw=path.read_bytes()
    if digest(raw)!=HARNESS_HASH:raise ValueError('Frozen native harness differs')
    module=types.ModuleType('native_common_ssh_harness');module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__);return module


def account_record(name):
    import pwd
    item=pwd.getpwnam(name)
    row=next(line for line in Path('/etc/shadow').read_text().splitlines() if line.split(':',1)[0]==name)
    return {'uid':item.pw_uid,'gid':item.pw_gid,'home':item.pw_dir,'shell':item.pw_shell,
        'shadow_sha256':digest(row.encode())}


def group_record():
    import grp
    group=grp.getgrnam(GROUP)
    return {'gid':group.gr_gid,'members':sorted(group.gr_mem)}


def preflight(base):
    import pwd,grp
    for path in TOOLS:
        resolved=Path(path).resolve(strict=True);base.trusted(resolved)
        if not os.access(resolved,os.X_OK):raise ValueError('Missing required executable: '+path)
    for directory in (KEYS.parent,SUDOERS.parent,Path('/run/sshd')):base.trusted(directory)
    for path in (KEYS,SUDOERS):
        if path.exists() or path.is_symlink():raise ValueError('Existing SSH access state; preserve: '+str(path))
    for name,uid in USERS.values():
        for lookup,key in ((pwd.getpwnam,name),(pwd.getpwuid,uid)):
            try:lookup(key)
            except KeyError:continue
            raise ValueError('Existing SSH pilot account/UID; preserve: '+str(key))
    for lookup,key in ((grp.getgrnam,GROUP),(grp.getgrgid,GID)):
        try:lookup(key)
        except KeyError:continue
        raise ValueError('Existing pilot group/GID; preserve')
    port_free()


def port_free():
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        probe.bind(('127.0.0.1',PORT))


def ssh_config(work):
    return (f'Port {PORT}\nListenAddress 127.0.0.1\nHostKey {work}/host_key\n'
        f'PidFile {work}/sshd.pid\nAuthorizedKeysFile {KEYS}/%u\n'
        'ForceCommand /opt/silverhill/ssh_gate.py\nUsePAM no\nPermitRootLogin no\n'
        'PubkeyAuthentication yes\nAuthenticationMethods publickey\nPasswordAuthentication no\n'
        'KbdInteractiveAuthentication no\nPermitEmptyPasswords no\nStrictModes yes\n'
        'PermitUserEnvironment no\nPermitUserRC no\nPermitTTY yes\nDisableForwarding yes\n'
        'AllowTcpForwarding no\nAllowStreamLocalForwarding no\nAllowAgentForwarding no\n'
        'X11Forwarding no\nPermitTunnel no\nLoginGraceTime 10\nMaxAuthTries 2\n'
        'MaxSessions 2\nMaxStartups 2:30:4\nLogLevel ERROR\nSubsystem sftp internal-sftp\n'
        'AllowUsers silverhill-team001 silverhill-team002\nAllowGroups '+GROUP+'\n')


def sudoers_text():
    return ('Defaults:%'+GROUP+' env_reset, !setenv\n%'+GROUP+
        ' ALL=(root) NOPASSWD: /opt/silverhill/team_access.py *\n')


def create_public_keys_directory(path):
    path.mkdir(mode=0o700)
    path.chmod(0o755)
    return path.lstat().st_ino


def verify_effective(text):
    values=dict(row.split(' ',1) for row in text.splitlines() if ' ' in row)
    required={'port':str(PORT),'listenaddress':f'127.0.0.1:{PORT}',
        'forcecommand':'/opt/silverhill/ssh_gate.py','authenticationmethods':'publickey',
        'passwordauthentication':'no','kbdinteractiveauthentication':'no','permitrootlogin':'no',
        'permituserenvironment':'no','permituserrc':'no','permittty':'yes',
        'disableforwarding':'yes','authorizedkeysfile':str(KEYS)+'/%u','strictmodes':'yes'}
    if any(values.get(name)!=expected for name,expected in required.items()):
        raise ValueError('Effective dedicated SSH restrictions differ; do not start listener')


def listener_args(config):
    return ['/usr/bin/timeout','--signal=TERM','--kill-after=3s','300s',
        '/usr/sbin/sshd','-D','-e','-f',str(config)]


def file_record(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
        raise ValueError('Unexpected SSH file ownership/type/mode')
    return {'inode':info.st_ino,'device':info.st_dev,'mode':info.st_mode,
        'uid':info.st_uid,'gid':info.st_gid,'sha256':digest(path.read_bytes())}


def remove_files(records):
    for path,record in records.items():
        if file_record(path)!=record:raise ValueError('SSH file changed; preserve: '+str(path))
    for path,record in records.items():
        if file_record(path)!=record:raise ValueError('SSH file replaced; preserve: '+str(path))
        path.unlink()


def make_pilot_class(base,faults,gate):
    Parent=faults.make_pilot_class(base)
    class SshPilot(Parent):
        def __init__(self,token,work,raw,store):
            super().__init__(token,work,raw,store)
            self.sshd=None;self.ssh_log=None;self.ssh_files={};self.private_keys={}
            self.accounts={};self.group=None;self.keys_inode=None
            self.report.update(scope='native common-workspace SSH over dedicated loopback listener',
                diagnostic_reset_prefix=False,external_participant_device_tested=False,
                public_ssh_rule_changed=False,normal_ssh_service_changed=False,
                native_common_ssh_tested=False)
            if token=='preflight':preflight(base)

        def host(self,args,**kwargs):
            return subprocess.run(list(map(str,args)),capture_output=True,text=True,
                timeout=kwargs.pop('timeout',35),check=kwargs.pop('check',True),env=base.ENV,**kwargs)

        def ssh(self,team,request=None,body='',tty=False,key_team=None,extra=(),allowed=True):
            if team not in USERS or key_team is not None and key_team not in USERS:raise ValueError('Unexpected SSH identity')
            options=['/usr/bin/ssh','-F','/dev/null','-tt' if tty else '-T','-p',str(PORT),
                '-i',str(self.work/f'client{key_team or team}'),'-o','BatchMode=yes','-o','IdentitiesOnly=yes',
                '-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(self.work/'known_hosts'),
                '-o','ConnectTimeout=5','-o','ServerAliveInterval=2','-o','ServerAliveCountMax=2']
            result=self.host([*options,*extra,USERS[team][0]+'@127.0.0.1',*([request] if request is not None else [])],
                input=body,check=False,timeout=110 if request=='reset-source secretbin' else 40)
            if (result.returncode==0)!=allowed:
                raise ValueError('Unexpected SSH result: '+(result.stdout+result.stderr)[-1200:])
            return result

        def put_ssh(self,path,raw,mode,private=False):
            with path.open('xb') as output:output.write(raw)
            path.chmod(mode)
            (self.private_keys if private else self.ssh_files)[path]=file_record(path)

        def generate_key(self,path):
            paths=(path,path.with_name(path.name+'.pub'))
            if any(item.exists() or item.is_symlink() for item in paths):raise ValueError('Existing credential path; preserve')
            try:self.host(['/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',path])
            finally:
                for item in paths:
                    if item.exists() or item.is_symlink():self.private_keys[item]=file_record(item)

        def install_ssh(self):
            preflight(base)
            base.ROOT.chmod(0o711)
            self.put(base.ROOT/'ssh_gate.py',gate);(base.ROOT/'ssh_gate.py').chmod(0o755)
            (base.ROOT/'team_access.py').chmod(0o700)
            homes=base.ROOT/'ssh-homes';self.own_dir(homes);homes.chmod(0o711)
            try:self.host(['/usr/sbin/groupadd','--gid',str(GID),GROUP])
            finally:
                try:
                    found=group_record()
                    if found!={'gid':GID,'members':[]}:raise ValueError('New pilot group identity differs')
                    self.group=found
                except KeyError:pass
            for team,(name,uid) in USERS.items():
                home=homes/name;self.own_dir(home);home.chmod(0o555)
                try:self.host(['/usr/sbin/useradd','--uid',str(uid),'--gid',str(GID),'--no-create-home',
                    '--home-dir',home,'--shell','/bin/sh','--password','*',name])
                finally:
                    try:
                        found=account_record(name)
                        if any(found[key]!=value for key,value in {'uid':uid,'gid':GID,'home':str(home),'shell':'/bin/sh'}.items()):
                            raise ValueError('Pilot account identity differs; preserve')
                        self.accounts[name]=found
                    except KeyError:pass
            self.keys_inode=create_public_keys_directory(KEYS)
            for team,(name,uid) in USERS.items():
                path=self.work/f'client{team}'
                self.generate_key(path)
                self.put_ssh(KEYS/name,path.with_name(path.name+'.pub').read_bytes(),0o644)
            candidate=self.work/'sudoers.preview';candidate.write_text(sudoers_text());candidate.chmod(0o440)
            self.host(['/usr/sbin/visudo','-cf',candidate])
            self.put_ssh(SUDOERS,sudoers_text().encode(),0o440)
            self.host(['/usr/sbin/visudo','-c'])
            host_key=self.work/'host_key'
            self.generate_key(host_key)
            public=(self.work/'host_key.pub').read_text().split()
            self.put_ssh(self.work/'known_hosts',f'[127.0.0.1]:{PORT} {public[0]} {public[1]}\n'.encode(),0o600,True)
            config=self.work/'sshd.conf';config.write_text(ssh_config(self.work));config.chmod(0o600)
            self.host(['/usr/sbin/sshd','-t','-f',config])
            for name,uid in USERS.values():
                verify_effective(self.host(['/usr/sbin/sshd','-T','-f',config,'-C',
                    f'user={name},host=localhost,addr=127.0.0.1']).stdout)
            (self.work/'ssh-ownership.json').write_text(json.dumps({'group':self.group,'accounts':self.accounts,
                'keys_inode':self.keys_inode,'ssh_files':{str(p):v for p,v in self.ssh_files.items()},
                'private_keys':{str(p):v for p,v in self.private_keys.items()}},indent=2)+'\n')
            self.ssh_log=(self.work/'sshd.log').open('wb')
            self.sshd=subprocess.Popen(listener_args(config),stdin=subprocess.DEVNULL,
                stdout=self.ssh_log,stderr=subprocess.STDOUT,start_new_session=True,env=base.ENV)
            deadline=time.monotonic()+5
            while True:
                if self.sshd.poll() is not None:raise ValueError('Dedicated SSH listener exited; retain sshd.log')
                try:
                    with socket.create_connection(('127.0.0.1',PORT),timeout=.2):break
                except OSError:
                    if time.monotonic()>deadline:raise ValueError('Loopback SSH listener did not become ready')
                    time.sleep(.1)

        def run(self):
            self.reset_image=faults.RESET_IMAGE
            self.report.update(reset_image=self.reset_image,image_builds=0,ssh_listener_seconds=300,
                fixture_lifetime_seconds=600,controller_hard_deadline_seconds=420)
            self.install();raw=None
            for team in (1,2):
                found=self.one_shot(self.create('seed',team),binary=True)
                if base.digest(found)!=base.SOURCE_HASH or raw is not None and raw!=found:raise ValueError('Frozen source differs')
                raw=found
            self.put(base.ROOT/'releases/secretbin/server.py',raw);self.start_daemon()
            apps={team:self.create('app',team) for team in (1,2)}
            for team in (1,2):
                self.command(['start',self.create('workspace',team)])
                self.expected[self.broker.reset_helper_name(apps[team])]=(self.reset_image,True)
            self.install_ssh()
            for team in (1,2):
                output=self.ssh(team,body='printf "COMMON_UID="; id -u\nprintf "COMMON_DIR="; pwd\ntest -f secretbin/server.py && echo COMMON_FILE_OK\ntest ! -e /var/run/docker.sock && test ! -e /data && test ! -w /etc && echo COMMON_RESTRICTED\nexit\n',tty=True).stdout
                if not all(word in output for word in ('COMMON_UID=1000','COMMON_DIR=/workspace/challenges','COMMON_FILE_OK','COMMON_RESTRICTED')):
                    raise ValueError('Authenticated default SSH did not reach restricted common workspace')
                if json.loads(self.ssh(team,'status secretbin').stdout)!={'service':'secretbin','running':False}:
                    raise ValueError('Initial stopped service state differs')
            self.passed('both authenticated default SSH terminals enter their own common workspace as UID1000 with challenge folder and no host/data/socket access')
            denied=self.ssh(2,key_team=1,allowed=False)
            if 'Permission denied' not in denied.stderr:raise ValueError('Wrong-team key refusal was not authentication failure')
            for request,reason in [('sh -c id','Use:'),('shell secretbin;id','Use:'),
                    ('shell secretbin --team 2','Use:'),('shell silverhill-team002-secretbin','not assigned'),
                    ('internal-sftp','Use:')]:
                denied=self.ssh(1,request,allowed=False)
                if reason not in denied.stderr:raise ValueError('Expected forced-command refusal absent')
            denied=self.ssh(1,extra=('-W',f'127.0.0.1:{PORT}'),allowed=False)
            if 'administratively prohibited' not in denied.stderr:raise ValueError('SSH forwarding was not explicitly refused')
            self.passed('wrong-team keys, host shell/injection/team override/SFTP commands and direct TCP forwarding are rejected')
            records={team:{'username':'ssh_'+self.token,'password':os.urandom(16).hex(),
                'marker':f'ssh-team{team}-'+self.token} for team in (1,2)}
            for team in (1,2):self.ssh(team,'start secretbin');self.api(apps[team],records[team],'seed')
            edit='\n# common-ssh-'+self.token+'\n'
            self.ssh(1,body="cd secretbin\nprintf '\\n# common-ssh-"+self.token+"\\n' >> server.py\nexit\n")
            changed=base.digest(raw+edit.encode())
            if self.source_hash(apps[1],'/workspace/server.py')!=changed or self.source_hash(apps[2],'/workspace/server.py')!=base.SOURCE_HASH:
                raise ValueError('Common SSH edit did not remain team-scoped')
            self.wait_cooldown(1);self.ssh(1,'stop secretbin')
            if json.loads(self.ssh(1,'status secretbin').stdout)['running']:raise ValueError('SSH stop did not stop app')
            if 'COMMON_STILL_AVAILABLE' not in self.ssh(1,body='test -f secretbin/server.py && echo COMMON_STILL_AVAILABLE\nexit\n').stdout:
                raise ValueError('Common SSH unavailable with stopped app')
            self.wait_cooldown(1);self.ssh(1,'start secretbin');self.api(apps[1],records[1],'read')
            if self.source_hash(apps[1],'/workspace/server.py')!=changed:raise ValueError('Edit lost after SSH stop/start')
            self.passed('SSH source edit reaches only own app, common shell survives app stop and explicit start retains source/data')
            self.wait_cooldown(1);self.ssh(1,'reset-source secretbin')
            for team in (1,2):
                if self.source_hash(apps[team],'/workspace/server.py')!=base.SOURCE_HASH:raise ValueError('SSH reset/neighbor source differs')
                self.api(apps[team],records[team],'read')
            self.store.verify();self.report['native_common_ssh_tested']=True
            self.passed('actual SSH source reset restores starter and retains both teams data with native storage/runtime guards')

        def cleanup(self,original):
            try:
                if self.sshd is not None and self.sshd.poll() is None:
                    control=base.load('workspace_control.py',self.raw['workspace_control.py'],base.ROOT/'workspace_control.py')
                    control.finish_worker(self.sshd)
                if self.ssh_log is not None:self.ssh_log.close()
                port_free()
            except Exception as error:self.report['cleanup_errors'].append('SSH listener: '+str(error))
            try:
                sudo={path:record for path,record in self.ssh_files.items() if path==SUDOERS}
                remove_files(sudo)
                for path in sudo:del self.ssh_files[path]
                for name,expected in self.accounts.items():
                    if account_record(name)!=expected:raise ValueError('Account changed; preserve: '+name)
                    self.host(['/usr/sbin/userdel',name])
                    try:account_record(name)
                    except KeyError:pass
                    else:raise ValueError('Pilot SSH account remains after removal')
                if self.group is not None:
                    import pwd
                    if group_record()!=self.group or any(item.pw_gid==GID for item in pwd.getpwall()):
                        raise ValueError('Pilot group changed/in use; preserve')
                    self.host(['/usr/sbin/groupdel',GROUP])
                    try:group_record()
                    except KeyError:pass
                    else:raise ValueError('Pilot SSH group remains after removal')
                if self.keys_inode is not None:
                    if KEYS.is_symlink() or KEYS.lstat().st_ino!=self.keys_inode or set(KEYS.iterdir())!=set(self.ssh_files):
                        raise ValueError('SSH key directory changed; preserve')
                    remove_files(self.ssh_files);KEYS.rmdir()
                remove_files(self.private_keys)
                self.report['temporary_ssh_accounts_keys_and_rule_removed']=True
            except Exception as error:self.report['cleanup_errors'].append('SSH access state: '+str(error))
            super().cleanup(original)
    return SshPilot


def main():
    faults=load_faults(Path(__file__).resolve().parent)
    gate=Path(__file__).with_name('ssh_gate.py').read_bytes()
    if digest(gate)!=GATE_HASH:raise ValueError('Frozen forced-command gate differs')
    return faults.main(pilot_factory=lambda base:make_pilot_class(base,faults,gate),
        report_prefix='native-common-ssh',success_status='passed-native-common-ssh',
        entry_path=Path(__file__).resolve(),diagnostic_reset=False)


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
