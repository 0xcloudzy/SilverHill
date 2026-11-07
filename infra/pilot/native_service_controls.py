"""Two-team native service-worker/reset pilot; no SSH, VPN, networking or game.

Uses existing pilot source/data storage. Installs temporary trusted code only at
fresh paths, runs the real control daemon/worker, then removes owned fixtures.
Retains reports, bounded storage and one config-only native reset-helper image.
"""
import argparse
import hashlib
import json
import os
import platform
import secrets
import signal
import socket
import stat
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

sys.dont_write_bytecode=True
DEPLOY=Path('/opt/silverhill-pilots/arm-workspace-20261107')
STATE=Path('/var/lib/silverhill-storage/azure-ws-pilot/state.json')
ROOT=Path('/opt/silverhill')
CLIENT=Path('/etc/silverhill/docker-client')
RPC=Path('/run/silverhill-control')
LOCKS=Path('/run/silverhill-access')
APP='sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57'
SHELL='sha256:f0a15faa275ad9aa4110fe89820f8f17abf8235b80042ee8cd97bc8504ac1953'
SOURCE_HASH='e5b8315b60fc235782748ba0e581a1c31ea2549dbb2b8425ec42b6696be0ba1a'
STORAGE_HASH='46f1edb4222664613fece2afbbb54ce74f5e87210dd1165d25466c8a68e0763c'
# Installed two-team pilot state retains its frozen helper; new bundles have one exact candidate pin.
PACKAGED_STORAGE_HASH='2ec6123956d4e639fd43373aadec6a745774ce1d86d76d8b55c84f4854ec7755'
FILES={'team_access.py','workspace_control.py','workspace_shell.py','workspace_runtime.py',
       'storage.py','reset_source.py','native_workspace_files.py'}
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','DOCKER_BUILDKIT':'0'}
LABEL='silverhill.native-service-controls'
# Python -c fixes argv[0] to "-c"; argv[1:] must start with the real command.
SUPERVISOR=['python','-I','-B','-c','import subprocess,sys; subprocess.run(sys.argv[1:],timeout=90,check=True)']


def digest(raw):return hashlib.sha256(raw).hexdigest()


def trusted(path):
    for item in (path,*path.parents):
        info=item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned non-writable pilot code/state')


def load(name,raw,path):
    module=types.ModuleType('silverhill_native_controls_'+name.removesuffix('.py'))
    module.__file__=str(path);exec(compile(raw,str(path),'exec'),module.__dict__);return module


def bundle(directory):
    document=json.loads((directory/'manifest.json').read_text())
    if not isinstance(document,dict) or set(document)!={'schema','files'} or type(document['schema']) is not int \
            or document['schema']!=1 or not isinstance(document['files'],dict) or set(document['files'])!=FILES:
        raise ValueError('Unexpected helper manifest')
    result={}
    for name in FILES:
        raw=(directory/name).read_bytes()
        if digest(raw)!=document['files'][name]:raise ValueError('Frozen helper changed: '+name)
        result[name]=raw
    if digest(result['storage.py'])!=PACKAGED_STORAGE_HASH:raise ValueError('Pilot storage helper differs')
    return result


def volume(team,role):
    if team not in (1,2) or role not in ('source','data'):raise ValueError('Unexpected pilot volume')
    return f'silverhill-team{team:03}-secretbin-{role}'


def reset_dockerfile(token):
    if len(token)!=16 or any(c not in '0123456789abcdef' for c in token):raise ValueError('Invalid pilot token')
    return ('FROM '+APP+'\nUSER 0:0\nLABEL '+LABEL+'='+token+'\nENTRYPOINT '+json.dumps(SUPERVISOR)+
            '\nCMD ["python","-I","-B","/reset_source.py"]\n').encode()


def verify_reset(image,base,token):
    if image.get('Architecture')!='arm64' or image.get('Os')!='linux' or image['Config'].get('User')!='0:0' \
            or image['Config'].get('Volumes') or image['RootFS']['Layers']!=base['RootFS']['Layers'] \
            or image['Config'].get('Entrypoint')!=SUPERVISOR \
            or image['Config'].get('Cmd')!=['python','-I','-B','/reset_source.py'] \
            or (image['Config'].get('Labels') or {}).get(LABEL)!=token:
        raise ValueError('Reset helper native identity/default user/supervisor/layers differ')


def make_policy(reset_image,shell):
    policy={'participant_access_enabled':True,'service_control_enabled':True,'network':'none',
        'network_guard_required':False,'storage_required':True,'storage_state':str(STATE),
        'architecture':'arm64','reset_image':reset_image,'teams':{}}
    for team in (1,2):
        name=f'silverhill-team{team:03}-secretbin'
        policy['teams'][str(team)]={'secretbin':{'container':name,'image':APP,
            'source_volume':volume(team,'source'),'data_volume':volume(team,'data'),
            'release':str(ROOT/'releases/secretbin')}}
    policy,_=shell.prepare(policy,SHELL);policy['workspace_access_enabled']=True
    return policy


def ownership(info,name,image,token,reset=False):
    labels=info['Config'].get('Labels') or {}
    if info['Name']!='/'+name or info['Image']!=image:raise ValueError('Fixture name/image changed')
    if reset:
        if labels.get('silverhill.kind')!='reset-helper' or labels.get('silverhill.target')!=name.removesuffix('-reset-helper'):
            raise ValueError('Reset helper ownership changed')
    elif labels.get(LABEL)!=token:raise ValueError('Fixture ownership token changed')


class Pilot:
    def __init__(self,token,work,raw,store):
        self.token,self.work,self.raw,self.store=token,work,raw,store
        self.expected={};self.daemon=None;self.daemon_log=None;self.rpc_inodes={};self.owned={};self.owned_files={}
        self.reset_image=None;self.policy=None;self.last_request={};self.code_installed=False
        self.report={'status':'running','checks':[],'failures':[],'cleanup_errors':[],
            'scope':'real native daemon/worker service actions and clean live source reset; private network-none fixture',
            'ssh_vpn_game_tested':False,'interrupted_reset_recovery_tested':False,
            'production_network_guard_tested':False,'storage_retained':True}

    def command(self,words,timeout=30,input=None,check=True,binary=False):
        return subprocess.run(DOCKER+list(map(str,words)),capture_output=True,text=not binary,input=input,
            timeout=timeout,check=check,env=ENV)

    def info(self,name):return json.loads(self.command(['inspect',name]).stdout)[0]

    def passed(self,message):self.report['checks'].append(message);print('PASS: '+message,flush=True)

    def own_dir(self,path):
        path.mkdir(mode=0o700);self.owned[path]=path.lstat().st_ino

    def put(self,path,raw):
        with path.open('xb') as output:output.write(raw)
        self.owned_files[path]=raw

    def build_reset(self):
        tag='silverhill-reset:arm64-control-'+self.token
        if self.command(['image','inspect',tag],check=False).returncode==0:raise ValueError('Preserve existing helper tag')
        context=self.work/'reset-image';context.mkdir(mode=0o700)
        (context/'Dockerfile').write_bytes(reset_dockerfile(self.token))
        output=self.command(['build','--pull=false','--force-rm','--network','none','--platform','linux/arm64',
            '--tag',tag,str(context)],timeout=90,check=False)
        (self.work/'reset-build.log').write_text(output.stdout+output.stderr)
        if output.returncode:raise ValueError('Config-only reset image build failed: '+(output.stderr+output.stdout)[-900:])
        image=json.loads(self.command(['image','inspect',tag]).stdout)[0]
        base=json.loads(self.command(['image','inspect',APP]).stdout)[0];verify_reset(image,base,self.token)
        self.reset_image=image['Id'];self.report.update(reset_image=self.reset_image,reset_image_tag=tag,
            reset_image_retained=True,reset_image_new_filesystem_layers=0)

    def install(self):
        # Fresh paths only. Never replace an existing deployment or client config.
        for path in (ROOT,CLIENT,RPC,LOCKS):
            if path.exists() or path.is_symlink():raise ValueError('Existing deployment/control state: '+str(path))
        self.own_dir(ROOT);self.code_installed=True
        self.put(ROOT/'pilot-owner.json',json.dumps({'token':self.token}).encode())
        for name,raw in self.raw.items():self.put(ROOT/name,raw)
        self.own_dir(ROOT/'releases');self.own_dir(ROOT/'releases/secretbin')
        if not CLIENT.parent.exists():self.own_dir(CLIENT.parent)
        trusted(CLIENT.parent);self.own_dir(CLIENT);self.put(CLIENT/'config.json',b'{}\n')
        self.own_dir(LOCKS);(LOCKS/'pilot-owner.json').write_text(json.dumps({'token':self.token}))
        self.broker=load('team_access.py',self.raw['team_access.py'],ROOT/'team_access.py')
        self.shell=load('workspace_shell.py',self.raw['workspace_shell.py'],ROOT/'workspace_shell.py')
        self.fixture=load('native_workspace_files.py',self.raw['native_workspace_files.py'],ROOT/'native_workspace_files.py')
        self.policy=make_policy(self.reset_image,self.shell)
        self.policy_bytes=(json.dumps(self.policy,indent=2)+'\n').encode()
        self.put(ROOT/'access-policy.json',self.policy_bytes)

    def create(self,role,team=1):
        if role not in ('seed','app','workspace','root-probe') or team not in (1,2):raise ValueError('Unexpected fixture role')
        name=(f'silverhill-team{team:03}-secretbin' if role=='app' else
              f'silverhill-team{team:03}-workspace' if role=='workspace' else
              f'silverhill-native-controls-{self.token}-{team}-{role}')
        image=SHELL if role=='workspace' else self.reset_image if role=='root-probe' else APP
        if name in self.expected:raise ValueError('Fixture name already registered')
        self.expected[name]=(image,False)
        args=['create','--name',name,'--label',LABEL+'='+self.token,'--pull','never',
            '--platform','linux/arm64','--runtime','runsc-workspace' if role=='workspace' else 'runsc',
            '--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true',
            '--memory','128m','--cpus','.25','--pids-limit','64','--restart','no','--init',
            '--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700',
            '--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1']
        if role!='root-probe':args+=['--user','1000:1000']
        if role=='seed':
            args+=['--mount',f'type=volume,src={volume(team,"source")},dst=/target']
            command=['python','-I','-B','-c',self.fixture.SEED,SOURCE_HASH]
        elif role=='root-probe':command=['python','-I','-B','-c','import os;assert os.getuid()==0;print("root-helper-ok")']
        elif role=='app':
            args+=['--label','silverhill.kind=team-service','--label','silverhill.team='+str(team),
                '--label','silverhill.service=secretbin','--mount',f'type=volume,src={volume(team,"source")},dst=/workspace',
                '--mount',f'type=volume,src={volume(team,"data")},dst=/data']
            command=['python','-I','-B','-c','import subprocess;subprocess.run(["python","-I","-B","/workspace/server.py"],timeout=600,check=True)']
        else:
            args+=['--label','silverhill.kind=team-workspace','--label','silverhill.team='+str(team),
                '--mount',f'type=volume,src={volume(team,"source")},dst=/workspace/challenges/secretbin',
                '--mount',f'type=bind,src={RPC}/team{team:03},dst=/run/silverhill-control,readonly']
            command=['python','-I','-B','-c','import time;time.sleep(600)']
        self.command([*args,image,*command],timeout=40)
        info=self.info(name);ownership(info,name,image,self.token)
        if role=='app':self.broker.validate_container(info,self.policy['teams'][str(team)]['secretbin'],self.policy,str(team),'secretbin')
        elif role=='workspace':self.shell.validate(info,self.policy,str(team))
        else:
            host=info['HostConfig']
            if host.get('Runtime')!='runsc' or host.get('NetworkMode')!='none' or not host.get('ReadonlyRootfs') \
                    or host.get('Privileged') or host.get('CapAdd') or info['Config'].get('User')!=('0:0' if role=='root-probe' else '1000:1000'):
                raise ValueError('Helper fixture isolation differs')
        return name

    def remove(self,name):
        image,reset=self.expected[name];info=self.info(name);ownership(info,name,image,self.token,reset)
        if info['State'].get('Paused'):self.command(['unpause',info['Id']])
        self.command(['rm','-f',info['Id']]);del self.expected[name]

    def one_shot(self,name,binary=False):
        output=self.command(['start','--attach',name],timeout=50,binary=binary).stdout
        state=self.info(name)['State']
        if state['Running'] or state['ExitCode']!=0:raise ValueError('Fixture helper failed')
        self.remove(name);return output

    def py(self,name,program,payload=None):
        return self.command(['exec','-i','--user','1000:1000',name,'python','-I','-B','-c',program],
            timeout=45,input=json.dumps(payload) if payload is not None else '').stdout

    def api(self,name,record,action):
        result=json.loads(self.py(name,self.fixture.API,dict(record,action=action)));record['paste_id']=result['paste_id']

    def rpc(self,team,action,ok=True):
        delay=self.last_request.get(team,0)+1.1-time.monotonic()
        if delay>0:time.sleep(delay)
        try:result=self.command(['exec',f'silverhill-team{team:03}-workspace','silverhill',action,'secretbin'],timeout=130,check=False)
        finally:self.last_request[team]=time.monotonic()
        if (result.returncode==0)!=ok:raise ValueError('Control '+action+' unexpected result: '+(result.stderr+result.stdout)[-900:])
        return result.stdout

    def wait_cooldown(self,team):
        # Wait against the real broker timestamp; never edit its rate-limit state.
        path=LOCKS/f'{team}-secretbin.lock'
        if path.exists():
            until=float(path.read_text())+15.3
            if time.time()<until:print('Waiting for the real service-control cooldown.',flush=True)
            while time.time()<until:time.sleep(max(0,min(.5,until-time.time())))

    def start_daemon(self):
        self.daemon_log=(self.work/'daemon.log').open('wb')
        self.daemon=subprocess.Popen(['/usr/bin/python3','-I','-B',str(ROOT/'workspace_control.py')],
            stdin=subprocess.DEVNULL,stdout=self.daemon_log,stderr=subprocess.STDOUT,start_new_session=True,env=ENV)
        deadline=time.monotonic()+15
        while True:
            if RPC.exists() and RPC not in self.owned:self.owned[RPC]=RPC.lstat().st_ino
            if all((RPC/f'team{team:03}/control.sock').is_socket() for team in (1,2)):
                for team in (1,2):
                    directory=RPC/f'team{team:03}';self.rpc_inodes[directory]=directory.lstat().st_ino
                    self.rpc_inodes[directory/'control.sock']=(directory/'control.sock').lstat().st_ino
                break
            if self.daemon.poll() is not None or time.monotonic()>deadline:raise ValueError('Real control daemon did not become ready; retain daemon.log')
            time.sleep(.1)

    def source_hash(self,name,path):
        return self.py(name,'import hashlib;from pathlib import Path;print(hashlib.sha256(Path('+repr(path)+').read_bytes()).hexdigest())').strip()

    def run(self):
        self.build_reset();self.install()
        if self.one_shot(self.create('root-probe')).strip()!='root-helper-ok':raise ValueError('Native root-default helper failed')
        self.passed('config-only native reset image has unchanged filesystem layers, root default and bounded supervisor; UID0 execution verified')
        raw=None
        for team in (1,2):
            found=self.one_shot(self.create('seed',team),binary=True)
            if digest(found)!=SOURCE_HASH or raw is not None and found!=raw:raise ValueError('Frozen source differs')
            raw=found
        self.put(ROOT/'releases/secretbin/server.py',raw)
        self.start_daemon()
        apps={team:self.create('app',team) for team in (1,2)}
        for team in (1,2):
            self.command(['start',self.create('workspace',team)])
            if json.loads(self.rpc(team,'status'))!={'service':'secretbin','running':False}:raise ValueError('Initial app state differs')
        for name in apps.values():self.expected[self.broker.reset_helper_name(name)]=(self.reset_image,True)
        self.passed('real daemon and subprocess workers identify both stopped applications from their assigned source-only workspaces')
        records={team:{'username':'controls_'+self.token,'password':secrets.token_hex(16),
                      'marker':f'native-controls-team{team}-'+self.token} for team in (1,2)}
        for team in (1,2):
            self.rpc(team,'start');self.api(apps[team],records[team],'seed')
        self.passed('actual workspace start controls bring up both native services; separate account/paste writes succeed')
        marker='\n# native-control-'+self.token+'\n';workspace='silverhill-team001-workspace'
        self.py(workspace,'from pathlib import Path;p=Path("/workspace/challenges/secretbin/server.py");p.write_bytes(p.read_bytes()+'+repr(marker.encode())+')')
        changed=digest(raw+marker.encode())
        if self.source_hash(apps[1],'/workspace/server.py')!=changed or self.source_hash(apps[2],'/workspace/server.py')!=SOURCE_HASH:
            raise ValueError('Team source isolation differs')
        self.wait_cooldown(1);self.rpc(1,'restart');self.api(apps[1],records[1],'read')
        if self.source_hash(workspace,'/workspace/challenges/secretbin/server.py')!=changed:raise ValueError('Edit lost after restart')
        self.rpc(1,'logs')
        self.passed('real restart/logs controls work; edited source, login and own paste survive while the neighboring source stays frozen')
        self.wait_cooldown(1);self.rpc(1,'stop')
        if json.loads(self.rpc(1,'status'))['running']:raise ValueError('Actual stop failed')
        if self.source_hash(workspace,'/workspace/challenges/secretbin/server.py')!=changed:raise ValueError('Workspace unavailable with app stopped')
        self.wait_cooldown(1);self.rpc(1,'start');self.api(apps[1],records[1],'read')
        self.passed('real stop leaves the workspace usable; later start retains edited source and application data')
        self.wait_cooldown(1)
        outcome={}
        def reset():
            try:outcome['output']=self.rpc(1,'reset-source')
            except BaseException as error:outcome['error']=error
        thread=threading.Thread(target=reset,daemon=True);thread.start();observed=False
        while thread.is_alive():
            observed=observed or self.info(workspace)['State'].get('Paused',False)
            thread.join(.2)
        if 'error' in outcome:raise outcome['error']
        if not observed:raise ValueError('Live workspace pause was not observed; do not claim pause acceptance')
        if self.info(workspace)['State'].get('Paused') or (LOCKS/'team001-workspace-pause.json').exists():
            raise ValueError('Workspace reset pause was not recovered')
        if self.source_hash(workspace,'/workspace/challenges/secretbin/server.py')!=SOURCE_HASH:raise ValueError('Reset did not restore frozen source')
        for team in (1,2):self.api(apps[team],records[team],'read')
        if self.source_hash(apps[2],'/workspace/server.py')!=SOURCE_HASH:raise ValueError('Neighbor changed during reset')
        self.passed('actual brokered reset visibly pauses and resumes the live workspace, restores source and preserves both teams account/paste data')
        self.store.verify()
        for name,(image,reset) in self.expected.items():
            if reset:continue
            info=self.info(name)
            if info['State']['OOMKilled'] or info['RestartCount']:raise ValueError('Unexpected OOM/automatic restart')
        self.report['live_clean_reset_pause_tested']=True

    def stop_daemon(self):
        if self.daemon and self.daemon.poll() is None:
            self.daemon.terminate()
            try:self.daemon.wait(timeout=125)
            except subprocess.TimeoutExpired:
                self.daemon.kill();self.daemon.wait(timeout=5)
                raise ValueError('Daemon drain timed out; preserve code/state for worker review')
        if self.daemon_log:self.daemon_log.close()

    def remove_owned_tree(self,path):
        if path not in self.owned or path.is_symlink() or path.lstat().st_ino!=self.owned[path]:
            raise ValueError('Temporary directory ownership changed: '+str(path))
        trusted(path)
        if path==ROOT:
            files={p:raw for p,raw in self.owned_files.items() if p.is_relative_to(ROOT)}
            directories={p:inode for p,inode in self.owned.items() if p!=ROOT and p.is_relative_to(ROOT)}
            if set(path.rglob('*'))!=set(files)|set(directories):raise ValueError('Unexpected temporary code tree; preserve')
            for item,raw in files.items():
                if item.is_symlink() or not item.is_file() or item.read_bytes()!=raw:raise ValueError('Temporary code/state modified; preserve')
            for item,inode in directories.items():
                if item.is_symlink() or not item.is_dir() or item.lstat().st_ino!=inode:raise ValueError('Temporary directory replaced; preserve')
            for item in files:item.unlink()
            for item in sorted(directories,key=lambda p:len(p.parts),reverse=True):item.rmdir()
        elif path==LOCKS:
            allowed={'pilot-owner.json','operations.lock','1-secretbin.lock','2-secretbin.lock',
                     'team001-workspace-pause.json','team002-workspace-pause.json'}
            if {p.name for p in path.iterdir()}-allowed or json.loads((path/'pilot-owner.json').read_text())!={'token':self.token}:
                raise ValueError('Unrecognized temporary lock state; preserve')
        elif path==CLIENT:
            if {p.name for p in path.iterdir()}!={'config.json'} or (path/'config.json').read_text()!='{}\n':raise ValueError('Client config changed; preserve')
        elif path==CLIENT.parent:
            if any(path.iterdir()):raise ValueError('New client parent contains unexpected state; preserve')
        elif path==RPC:
            for item,inode in self.rpc_inodes.items():
                if not item.exists() or item.is_symlink() or item.lstat().st_ino!=inode:raise ValueError('RPC identity changed; preserve')
            if {p.name for p in path.iterdir()}!={'team001','team002'}:raise ValueError('RPC directory changed; preserve')
            for team in (1,2):
                directory=path/f'team{team:03}'
                if {p.name for p in directory.iterdir()}!={'control.sock'}:raise ValueError('RPC contents changed; preserve')
                (directory/'control.sock').unlink();directory.rmdir()
        for item in path.iterdir():
            if item.is_symlink() or not item.is_file():raise ValueError('Unexpected temporary state; preserve')
            item.unlink()
        path.rmdir()

    def cleanup(self,original):
        try:self.stop_daemon()
        except Exception as error:self.report['cleanup_errors'].append(str(error))
        items=sorted(self.expected.items(),key=lambda row:0 if row[1][1] else 2 if row[0].endswith('-workspace') else 1)
        for name,(image,reset) in items:
            try:
                result=self.command(['inspect',name],check=False)
                if result.returncode:
                    self.command(['info','--format','{{.ServerVersion}}']);continue
                self.remove(name)
            except Exception as error:self.report['cleanup_errors'].append(str(error))
        try:
            after=set(self.command(['ps','-aq','--no-trunc']).stdout.split())
            self.report['original_inventory_preserved']=after==original
            self.report['zero_running_containers']=not self.command(['ps','-q']).stdout.strip()
            if after!=original or not self.report['zero_running_containers']:raise ValueError('Original stopped inventory not restored')
            self.store.verify()
        except Exception as error:self.report['cleanup_errors'].append(str(error))
        if not self.report['cleanup_errors']:
            for path in (RPC,LOCKS,ROOT,CLIENT,CLIENT.parent):
                if path not in self.owned or not path.exists():continue
                try:self.remove_owned_tree(path)
                except Exception as error:self.report['cleanup_errors'].append(str(error))
        self.report['temporary_configuration_removed']=all(not p.exists() for p in (ROOT,CLIENT,RPC,LOCKS))


def interrupted(signum,frame):raise InterruptedError('Native service-control deadline or session interruption')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64') \
            or socket.gethostname()!=args.expected_host:raise ValueError('Reviewed ARM64 Linux sudo host required')
    raw=bundle(Path(__file__).resolve().parent)
    runtime=load('workspace_runtime.py',raw['workspace_runtime.py'],Path(__file__).resolve().with_name('workspace_runtime.py'));runtime.verify()
    trusted(DEPLOY);trusted(DEPLOY/'reports');trusted(DEPLOY/'storage.py')
    storage_raw=(DEPLOY/'storage.py').read_bytes()
    if digest(storage_raw)!=STORAGE_HASH:raise ValueError('Installed storage helper differs')
    storage=load('storage.py',storage_raw,DEPLOY/'storage.py');store=storage.Store.load(STATE)
    if store.plan['host']!='azure-ws-pilot' or {row['name'] for row in store.plan['volumes']}!={volume(t,r) for t in (1,2) for r in ('source','data')} \
            or any(row['size_mib']!=64 for row in store.plan['volumes']):raise ValueError('Bounded fixture storage differs')
    store.verify();store.no_containers()
    probe=Pilot('preflight',DEPLOY,raw,store)
    original=set(probe.command(['ps','-aq','--no-trunc']).stdout.split())
    if probe.command(['ps','-q']).stdout.strip():raise ValueError('Running containers found; nothing changed')
    for path in (ROOT,CLIENT,RPC,LOCKS):
        if path.exists() or path.is_symlink():raise ValueError('Existing deployment/control path; preserve: '+str(path))
    for path in (ROOT.parent,CLIENT.parent if CLIENT.parent.exists() else CLIENT.parent.parent,RPC.parent):trusted(path)
    for image in (APP,SHELL):
        info=json.loads(probe.command(['image','inspect',image]).stdout)[0]
        if info.get('Id')!=image or info.get('Os')!='linux' or info.get('Architecture')!='arm64' \
                or info['Config'].get('User')!='1000:1000' or info['Config'].get('Volumes'):raise ValueError('Frozen native image differs')
    for team in (1,2):
        for suffix in ('secretbin','workspace','secretbin-reset-helper'):
            name=f'silverhill-team{team:03}-{suffix}'
            if probe.command(['inspect',name],check=False).returncode==0:raise ValueError('Existing canonical fixture container: '+name)
    print('Preflight passed: native runtime/images, four bounded filesystems, fresh control paths and no running containers.',flush=True)
    if not args.apply:print('Read-only check. --apply builds one config-only helper image and runs temporary real controls.');return 0
    token=secrets.token_hex(8);work=DEPLOY/'reports'/('native-service-controls-'+token);work.mkdir(mode=0o700)
    (work/'runner.py').write_bytes(Path(__file__).resolve().read_bytes())
    (work/'manifest.json').write_text(json.dumps({name:digest(value) for name,value in raw.items()},indent=2)+'\n')
    pilot=Pilot(token,work,raw,store);print('Private report: '+str(work/'report.json'),flush=True)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,interrupted)
    signal.alarm(480)
    try:pilot.run();pilot.report['status']='passed-service-controls-and-clean-reset'
    except BaseException as error:
        pilot.report['status']='failed';pilot.report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):pilot.report['operation_stderr']=(error.stderr or '')[-2000:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        if pilot.report['cleanup_errors']:pilot.report['status']='failed-cleanup'
        (work/'report.json').write_text(json.dumps(pilot.report,indent=2)+'\n')
    print(json.dumps(pilot.report,indent=2),flush=True);print('Report: '+str(work/'report.json'))
    return 0 if pilot.report['status']=='passed-service-controls-and-clean-reset' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
