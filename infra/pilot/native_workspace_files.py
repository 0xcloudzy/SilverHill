"""Two-team native files/persistence pilot; organizer-operated, no SSH/RPC/network.

Uses the already-provisioned 256-MiB pilot store. Only uniquely labelled test
containers are removed; source/data files and storage remain for later review.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import secrets
import signal
import socket
import stat
import subprocess
import sys
from pathlib import Path

DEPLOY=Path('/opt/silverhill-pilots/arm-workspace-20261107')
STATE=Path('/var/lib/silverhill-storage/azure-ws-pilot/state.json')
APP='sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57'
SHELL='sha256:f0a15faa275ad9aa4110fe89820f8f17abf8235b80042ee8cd97bc8504ac1953'
STORAGE_HASH='46f1edb4222664613fece2afbbb54ce74f5e87210dd1165d25466c8a68e0763c'
RESET_HASH='fc3ea24b28befa5e6a41fddcd5a5319f5354d29db6aa6e9d0f5fd45f6a04012c'
SOURCE_HASH='e5b8315b60fc235782748ba0e581a1c31ea2549dbb2b8425ec42b6696be0ba1a'
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
LIFETIME=420

SEED=r'''
import hashlib,os,sys
from pathlib import Path
if os.getuid()!=1000:raise RuntimeError('Seed user differs')
raw=Path('/workspace/server.py').read_bytes()
if hashlib.sha256(raw).hexdigest()!=sys.argv[1]:raise RuntimeError('Frozen source differs')
target=Path('/target/server.py')
if set(p.name for p in target.parent.iterdir())-{'lost+found','server.py'}:
    raise RuntimeError('Unexpected existing source files; preserve for review')
if target.is_symlink():raise RuntimeError('Symlinked source refused')
if target.exists():
    if target.read_bytes()!=raw:raise RuntimeError('Existing source edits preserved; review before retry')
else:
    with target.open('xb') as output:output.write(raw)
sys.stdout.buffer.write(raw)
'''

API=r'''
import json,sys,time,urllib.error,urllib.request
payload=json.load(sys.stdin)
client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(method,path,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request('http://127.0.0.1:8080'+path,
        data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
    with client.open(req,timeout=8) as response:
        raw=response.read(4097)
        if len(raw)>4096:raise RuntimeError('Response limit')
        return response.status,json.loads(raw)
deadline=time.monotonic()+30
while True:
    try:
        if request('GET','/health')!=(200,{'status':'ok'}):raise RuntimeError('Health mismatch')
        break
    except urllib.error.URLError:
        if time.monotonic()>=deadline:raise RuntimeError('Health deadline')
        time.sleep(.2)
credentials={key:payload[key] for key in ('username','password')}
if payload['action']=='seed':
    if request('POST','/api/register',credentials)[0]!=201:raise RuntimeError('Register failed')
status,data=request('POST','/api/login',credentials)
if status!=200:raise RuntimeError('Persisted login failed')
token=data['token']
if payload['action']=='seed':
    status,data=request('POST','/api/paste',{'content':payload['marker']},token)
    if status!=201:raise RuntimeError('Create failed')
    paste_id=data['id']
else:paste_id=payload['paste_id']
status,data=request('GET','/api/paste/'+str(paste_id),token=token)
if status!=200 or data.get('content')!=payload['marker']:raise RuntimeError('Own-data read failed')
print(json.dumps({'paste_id':paste_id,'own_data_verified':True}))
'''


def trusted(path):
    for part in (path,*path.parents):
        info=part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Expected root-owned, non-writable pilot code/state')


def load_storage():
    helper=DEPLOY/'storage.py';trusted(helper)
    if hashlib.sha256(helper.read_bytes()).hexdigest()!=STORAGE_HASH:raise ValueError('Storage helper changed')
    spec=importlib.util.spec_from_file_location('silverhill_native_files_storage',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def volume(team,role):
    if team not in (1,2) or role not in ('source','data'):raise ValueError('Invalid fixture volume')
    return f'silverhill-team{team:03}-secretbin-{role}'


def ownership(info,name,token,image):
    if info['Name']!='/'+name or (info['Config'].get('Labels') or {}).get('silverhill.native-files')!=token \
            or info['Image']!=image:raise ValueError('Fixture ownership/image differs; refuse removal')


class Pilot:
    def __init__(self,store,work,token):
        self.store,self.work,self.token=store,work,token
        self.expected={};self.report={'status':'running','checks':[],'failures':[],'cleanup_errors':[],
            'scope':'native file sharing/persistence; organizer-operated; no production RPC/SSH/VPN/checker acceptance'}

    def command(self,words,timeout=30,input=None,binary=False):
        return subprocess.run(DOCKER+list(map(str,words)),capture_output=True,text=not binary,
            input=input,check=True,timeout=timeout,env=ENV).stdout

    def info(self,name):return json.loads(self.command(['inspect',name]))[0]

    def create(self,role,team,mounts=(),binds=(),arguments=(),root=False):
        if role not in ('workspace','app','seed','reset') or team not in (1,2):
            raise ValueError('Unknown fixture role/team')
        expected_mounts={
            'workspace':[(volume(team,'source'),'/workspace/challenges/secretbin')],
            'app':[(volume(team,'source'),'/workspace'),(volume(team,'data'),'/data')],
            'seed':[(volume(team,'source'),'/target')],
            'reset':[(volume(team,'source'),'/workspace')]}[role]
        expected_binds=[(self.work/'release','/seed'),(self.work/'reset_source.py','/reset_source.py')] if role=='reset' else []
        if list(mounts)!=expected_mounts or list(binds)!=expected_binds or root!=(role=='reset'):
            raise ValueError('Fixture mount/root boundary differs')
        image=SHELL if role=='workspace' else APP
        name=f'silverhill-native-files-{self.token}-{team}-{role}'
        if name in self.expected:raise ValueError('Fixture name reuse refused')
        self.expected[name]=image
        args=['create','--name',name,'--label','silverhill.native-files='+self.token,
            '--pull','never','--platform','linux/arm64','--runtime','runsc','--network','none',
            '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true',
            '--user','0:0' if root else '1000:1000','--memory','128m','--cpus','.25',
            '--pids-limit','64','--restart','no','--init',
            '--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700',
            '--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1']
        if root:
            if role!='reset':raise ValueError('Root permitted only for source-only reset helper')
            for cap in ('CHOWN','DAC_OVERRIDE','FOWNER'):args+=['--cap-add',cap]
        for src,dst in mounts:args+=['--mount',f'type=volume,src={src},dst={dst}']
        for src,dst in binds:args+=['--mount',f'type=bind,src={src},dst={dst},readonly']
        self.command([*args,image,*arguments],timeout=40)
        info=self.info(name);ownership(info,name,self.token,image)
        host=info['HostConfig']
        if host['Runtime']!='runsc' or host['NetworkMode']!='none' or not host['ReadonlyRootfs'] \
                or host.get('Privileged') or host.get('PortBindings') or host.get('Devices') \
                or host.get('PidMode') or host.get('IpcMode')=='host' or host.get('DeviceRequests') \
                or info['Config'].get('User')!=('0:0' if root else '1000:1000') \
                or host.get('Memory')!=128*1024**2 or host.get('NanoCpus')!=250000000 or host.get('PidsLimit')!=64 \
                or 'ALL' not in (host.get('CapDrop') or []) \
                or not any(flag in (host.get('SecurityOpt') or []) for flag in ('no-new-privileges','no-new-privileges:true')):
            raise ValueError('Unsafe fixture configuration')
        caps={cap.removeprefix('CAP_') for cap in (host.get('CapAdd') or [])}
        if caps!=({'CHOWN','DAC_OVERRIDE','FOWNER'} if root else set()):raise ValueError('Unexpected fixture capabilities')
        actual={row['Destination']:row.get('Name') for row in info['Mounts'] if row['Type']=='volume'}
        if actual!=dict((dst,src) for src,dst in mounts):raise ValueError('Fixture source/data mapping differs')
        actual_binds={(row.get('Source'),row['Destination'],row.get('RW')) for row in info['Mounts'] if row['Type']=='bind'}
        if actual_binds!={(str(src),dst,False) for src,dst in binds} or any(
                row['Type'] not in ('volume','bind') and not (row['Type']=='tmpfs' and row['Destination']=='/tmp')
                for row in info['Mounts']):raise ValueError('Unexpected fixture host mount')
        return name

    def remove(self,name):
        ownership(self.info(name),name,self.token,self.expected[name])
        self.command(['rm','-f',name]);del self.expected[name]

    def helper(self,name,binary=False):
        output=self.command(['start','--attach',name],timeout=50,binary=binary)
        info=self.info(name)
        if info['State']['Running'] or info['State']['ExitCode']!=0:raise ValueError('Fixture helper failed')
        self.remove(name);return output

    def py(self,name,program,payload=None):
        return self.command(['exec','-i','--user','1000:1000',name,'python','-I','-B','-c',program],
            timeout=70,input=json.dumps(payload) if payload is not None else '')

    def api(self,name,record,action):
        payload=dict(record,action=action)
        result=json.loads(self.py(name,API,payload))
        record['paste_id']=result['paste_id']

    def app(self,team):
        supervisor=f'import subprocess;subprocess.run(["python","-I","-B","/workspace/server.py"],timeout={LIFETIME},check=True)'
        name=self.create('app',team,[(volume(team,'source'),'/workspace'),(volume(team,'data'),'/data')],
            arguments=['python','-I','-B','-c',supervisor])
        self.command(['start',name]);return name

    def shell(self,team):
        name=self.create('workspace',team,[(volume(team,'source'),'/workspace/challenges/secretbin')],
            arguments=['python','-I','-B','-c',f'import time;time.sleep({LIFETIME})'])
        self.command(['start',name]);return name

    def passed(self,message):
        self.report['checks'].append(message);print('PASS: '+message,flush=True)

    def run(self):
        release=self.work/'release';release.mkdir(mode=0o700)
        raw=None
        for team in (1,2):
            seed=self.create('seed',team,[(volume(team,'source'),'/target')],
                arguments=['python','-I','-B','-c',SEED,SOURCE_HASH])
            found=self.helper(seed,binary=True)
            if hashlib.sha256(found).hexdigest()!=SOURCE_HASH:raise ValueError('Seed source digest differs')
            if raw is not None and found!=raw:raise ValueError('Frozen seed differs between teams')
            raw=found
        (release/'server.py').write_bytes(raw)
        apps={team:self.app(team) for team in (1,2)}
        shells={team:self.shell(team) for team in (1,2)}
        records={team:{'username':'pilot_'+self.token,'password':secrets.token_hex(16),
            'marker':f'private-team-{team}-'+self.token} for team in (1,2)}
        for team in (1,2):self.api(apps[team],records[team],'seed')
        self.passed('two native runsc services use distinct bounded source/data and retain their own account data')
        for shell in shells.values():
            self.py(shell,'import os;from pathlib import Path;'
                'assert os.getuid()==1000;assert {p.name for p in Path("/workspace/challenges").iterdir()}=={"secretbin"};'
                'assert not Path("/data/secretbin.db").exists();assert not Path("/var/run/docker.sock").exists()')
            self.command(['exec','--user','1000:1000',shell,'vi','--help'])
            self.command(['exec','--user','1000:1000',shell,'silverhill','--help'])
        self.passed('native source-only workspaces show the challenge folder; vi and control-client help execute')
        marker='\n# native-files-'+self.token+'\n'
        self.py(shells[1],'import sys,json;from pathlib import Path;p=Path("/workspace/challenges/secretbin/server.py");'
            'p.write_bytes(p.read_bytes()+json.load(sys.stdin)["marker"].encode())',{'marker':marker})
        changed=hashlib.sha256(raw+marker.encode()).hexdigest()
        for team in (1,2):
            actual=self.py(apps[team],'import hashlib;from pathlib import Path;'
                'print(hashlib.sha256(Path("/workspace/server.py").read_bytes()).hexdigest())').strip()
            if actual!=(changed if team==1 else SOURCE_HASH):raise ValueError('Cross-team source sharing detected')
        self.passed('workspace edit reaches only its matching service; neighboring team source stays frozen')
        self.command(['stop','--timeout','5',apps[1]])
        self.py(shells[1],'from pathlib import Path;assert Path("/workspace/challenges/secretbin/server.py").is_file()')
        self.passed('common workspace and source remain available while its application is stopped')
        self.remove(apps[1]);apps[1]=self.app(1)
        self.api(apps[1],records[1],'read')
        actual=self.py(apps[1],'import hashlib;from pathlib import Path;'
            'print(hashlib.sha256(Path("/workspace/server.py").read_bytes()).hexdigest())').strip()
        if actual!=changed:raise ValueError('Source lost after application replacement')
        self.passed('actual application removal/recreation retains edited source, login and stored paste')
        # Organizer-only reset: stop both writers; live participant pause/RPC is not exercised.
        self.command(['stop','--timeout','5',apps[1],shells[1]])
        reset=self.create('reset',1,[(volume(1,'source'),'/workspace')],
            [(release,'/seed'),(self.work/'reset_source.py','/reset_source.py')],
            arguments=['python','-I','-B','/reset_source.py'],root=True)
        self.helper(reset)
        self.command(['start',apps[1],shells[1]])
        self.api(apps[1],records[1],'read')
        self.api(apps[2],records[2],'read')
        actual=self.py(shells[1],'import hashlib;from pathlib import Path;'
            'print(hashlib.sha256(Path("/workspace/challenges/secretbin/server.py").read_bytes()).hexdigest())').strip()
        if actual!=SOURCE_HASH:raise ValueError('Source reset did not restore frozen source')
        self.passed('source-only helper restores frozen source while stored account/paste and neighboring team remain valid')
        for name in [*apps.values(),*shells.values()]:
            info=self.info(name)
            if info['State']['OOMKilled'] or info['RestartCount']!=0:raise ValueError('Unexpected OOM/automatic restart')
        self.store.verify()
        self.passed('bounded filesystem identities retained; no observed OOM or automatic restart')

    def cleanup(self,original):
        # Audit token-labelled containers, including a create whose response timed out.
        try:
            ids=self.command(['ps','-aq','--no-trunc','--filter','label=silverhill.native-files='+self.token]).split()
            for identity in ids:
                try:
                    info=self.info(identity);name=info['Name'].lstrip('/')
                    if name not in self.expected:raise ValueError('Unregistered fixture identity')
                    ownership(info,name,self.token,self.expected[name])
                    if self.report['status']!='passed-files-and-persistence-only':
                        self.report.setdefault('failure_states',[]).append({'role':name.rsplit('-',1)[-1],
                            'exit_code':info['State'].get('ExitCode'),'oom_killed':info['State'].get('OOMKilled'),
                            'running':info['State'].get('Running')})
                        if not name.endswith('-seed'):
                            try:self.report.setdefault('failure_logs',[]).append(self.command(['logs','--tail','12',identity])[-1600:])
                            except Exception:pass
                    self.command(['rm','-f',identity])
                except Exception as error:self.report['cleanup_errors'].append(type(error).__name__+': '+str(error))
            after=set(self.command(['ps','-aq','--no-trunc']).split())
            self.report['original_inventory_preserved']=after==original
            self.report['zero_running_containers']=not self.command(['ps','-q']).strip()
            if after!=original or not self.report['zero_running_containers']:
                raise ValueError('Original stopped inventory was not restored')
            self.store.verify()
        except Exception as error:self.report['cleanup_errors'].append(type(error).__name__+': '+str(error))


def interrupted(signum,frame):raise InterruptedError('Pilot deadline or session interruption')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host',required=True);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0 or platform.machine() not in ('aarch64','arm64') \
            or socket.gethostname()!=args.expected_host:raise ValueError('Reviewed ARM64 Linux sudo host required')
    storage=load_storage();store=storage.Store.load(STATE)
    expected={volume(team,role) for team in (1,2) for role in ('source','data')}
    if store.plan['host']!='azure-ws-pilot' or {row['name'] for row in store.plan['volumes']}!=expected \
            or any(row['size_mib']!=64 for row in store.plan['volumes']):raise ValueError('Pilot storage plan differs')
    store.verify();store.no_containers()
    probe=Pilot(store,DEPLOY,'preflight')
    original=set(probe.command(['ps','-aq','--no-trunc']).split())
    if probe.command(['ps','-q']).strip():raise ValueError('Running containers found; nothing changed')
    for image in (APP,SHELL):
        info=json.loads(probe.command(['image','inspect',image]))[0]
        if info.get('Id')!=image or info.get('Architecture')!='arm64' or info.get('Os')!='linux' \
                or info['Config'].get('User')!='1000:1000' or info['Config'].get('Volumes'):
            raise ValueError('Reviewed native image metadata differs')
    helper=Path(__file__).resolve().with_name('reset_source.py')
    if not helper.exists():helper=Path(__file__).resolve().parents[1]/'reset_source.py'
    if helper.is_symlink() or hashlib.sha256(helper.read_bytes()).hexdigest()!=RESET_HASH:
        raise ValueError('Reset helper differs from frozen version')
    print('Preflight passed: existing four bounded filesystems, verified images and no running containers.',flush=True)
    if not args.apply:
        print('Read-only check only. --apply starts disposable files/persistence fixtures.');return 0
    parent=DEPLOY/'reports'
    if parent.exists() or parent.is_symlink():trusted(parent)
    else:parent.mkdir(mode=0o700)
    token=secrets.token_hex(8);work=parent/('native-files-'+token);work.mkdir(mode=0o700)
    (work/'reset_source.py').write_bytes(helper.read_bytes())
    (work/'runner.py').write_bytes(Path(__file__).resolve().read_bytes())
    pilot=Pilot(store,work,token);report=work/'report.json'
    print('Private report: '+str(report),flush=True)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM):signal.signal(sig,interrupted)
    signal.alarm(300)
    try:
        pilot.run();pilot.report['status']='passed-files-and-persistence-only'
    except BaseException as error:
        pilot.report['status']='failed';pilot.report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):
            stderr=error.stderr.decode(errors='replace') if isinstance(error.stderr,bytes) else error.stderr
            pilot.report['operation_stderr']=(stderr or '')[-1600:]
    finally:
        signal.alarm(0);pilot.cleanup(original)
        if pilot.report['cleanup_errors']:pilot.report['status']='failed-cleanup'
        pilot.report.update(storage_retained=True,production_rpc_ssh_vpn_tested=False)
        report.write_text(json.dumps(pilot.report,indent=2)+'\n')
    print(json.dumps(pilot.report,indent=2),flush=True)
    print('Report: '+str(report))
    return 0 if pilot.report['status']=='passed-files-and-persistence-only' else 1


if __name__=='__main__':
    os.umask(0o077)
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as error:
        print('STOPPED: '+str(error),file=sys.stderr);raise SystemExit(1)
