"""Operator-run native multi-service acceptance. No cloud API or public listener.

The generated bundle is installed in a fresh root-owned stage. A transient
systemd worker and independent stop timer are armed before any test mutation.
Team disks are bounded and retained. Cleanup never prunes or powers off the VM.
"""
import argparse
import hashlib
import importlib
import importlib.util
import json
import os
import platform
import re
import secrets
import select
import shutil
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode=True
BASE=Path('/opt/silverhill-pilots')
CORE=Path('/opt/silverhill')
CLIENT=Path('/etc/silverhill/docker-client')
KEYS=Path('/etc/ssh/silverhill-multi')
SUDOERS=Path('/etc/sudoers.d/silverhill-multi')
GROUP='silverhill-multi'
GID=18100
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
COMPOSE_SHA='d26373b19e89160546d15407516cc59f453030d9bc5b43ba7faf16f7b4980137'
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','HOME':'/root','LANG':'C.UTF-8'}
LABEL='silverhill.multi-rehearsal'


def call(args,timeout=30,check=True,**kw):
    return subprocess.run(list(map(str,args)),capture_output=True,text=True,check=check,timeout=timeout,env=ENV,**kw)


def docker(*args,**kw):return call(DOCKER+list(args),**kw)
def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,value):
    temp=path.with_name(path.name+'.new')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:json.dump(value,f,indent=2);f.write('\n')
    os.replace(temp,path)


def verify_bundle(path):
    lock=read(path/'bundle-lock.json')
    if any(p.is_symlink() for p in path.rglob('*')):raise ValueError('Linked bundle member refused')
    actual={p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file() and p.relative_to(path).as_posix()!='bundle-lock.json'}
    if set(lock)!=actual:raise ValueError('Bundle contains missing/unlisted files')
    for name,digest in lock.items():
        p=path/name
        if p.is_symlink() or '..' in Path(name).parts or any(x.is_symlink() for x in p.parents) or sha(p)!=digest:
            raise ValueError('Bundle checksum/path differs: '+name)
    return read(path/'runtime-plan.json')


def identity(stage):
    if stage.parent!=BASE or not re.fullmatch(r'silverhill-rehearsal-multi-[0-9a-f]{12}',stage.name):
        raise ValueError('Unexpected native stage')
    for path in (stage,stage/'state.json',*stage.parents):
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise ValueError('Untrusted native stage')
    state=read(stage/'state.json')
    if state['project']!=stage.name or state['unit']!='sh-multi-'+stage.name.rsplit('-',1)[1]:
        raise ValueError('Native stage identity differs')
    validate_state(stage,state)
    return state


def validate_state(stage,state):
    """Refuse widened cleanup journals, even when their file remains root-owned."""
    originals=state['originals']
    if len(originals)!=46 or any(not re.fullmatch(r'[0-9a-f]{64} [a-zA-Z0-9_.-]+ (?:exited|created)',r) for r in originals) \
            or len({r.split()[0] for r in originals})!=46:
        raise ValueError('Original stopped inventory contract differs')
    token=stage.name.rsplit('-',1)[1]
    if set(state['networks'])-{stage.name+'_backend',stage.name+'_game'}:
        raise ValueError('Unexpected network cleanup target')
    names={'sh-mu-'+token}|{f'sh-m{t}-'+token for t in state['plan']['teams']}
    if set(state['namespaces'])-names:raise ValueError('Unexpected namespace cleanup target')
    roots=(CORE,CLIENT,KEYS,stage)
    for name in (*state['owned_files'],*state['keys']):
        p=Path(name)
        if not p.is_absolute() or '..' in p.parts or not (p==SUDOERS or any(p.is_relative_to(r) for r in roots)):
            raise ValueError('Unexpected file cleanup target')
    for name in state['owned_dirs']:
        p=Path(name)
        if not p.is_absolute() or '..' in p.parts or (p not in (CORE,CLIENT,CLIENT.parent,KEYS,Path('/run/silverhill-access')) and not p.is_relative_to(CORE)):
            raise ValueError('Unexpected directory cleanup target')
    rpc=Path('/run/silverhill-control')
    allowed_rpc={str(rpc)}|{str(p) for t in state['plan']['teams'] for p in (rpc/f'team{t:03}',rpc/f'team{t:03}'/'control.sock')}
    if set(state.get('rpc_inodes',{}))-allowed_rpc:raise ValueError('Unexpected RPC cleanup target')
    for row in state['accounts']:
        if not any(row==dict(name=f'silverhill-team{t:03}',uid=18000+t,home=str(CORE/'ssh-homes'/f'silverhill-team{t:03}')) for t in state['plan']['teams']):
            raise ValueError('Unexpected account cleanup target')


def modules(stage):
    sys.path.insert(0,str(stage/'core'))
    return {n:importlib.import_module(n) for n in
            ('rehearsal_host','storage','network_guard','participant_gateway','team_access','workspace_shell','platform_images')}


def inventory():
    return sorted(docker('ps','-a','--no-trunc','--format','{{.ID}} {{.Names}} {{.State}}').stdout.splitlines())


def images():
    return sorted(docker('image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}').stdout.splitlines())


def verify_ssh_port_free():
    """Reject live sockets while allowing the owned SSH listener's TIME_WAIT."""
    rows=call(['ss','-H','-tan','sport = :22222']).stdout.splitlines()
    if any(row.split()[0].replace('_','-')!='TIME-WAIT' for row in rows if row.strip()):
        raise ValueError('Active TCP socket remains on the private SSH port')
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as probe:
        # OpenSSH enables REUSEADDR. Its closing connections can otherwise
        # prevent this check from binding for a minute after all access is gone.
        if rows:probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        probe.bind(('127.0.0.1',22222))


def docker_subnets(networks):
    """Built-in host/null networks have no allocated subnet; other drivers must declare it."""
    import ipaddress
    if not isinstance(networks,list):raise ValueError('Unexpected Docker network inspection response')
    result=[]
    for network in networks:
        if not isinstance(network,dict):raise ValueError('Unexpected Docker network record')
        name=network.get('Name','<unnamed>');driver=network.get('Driver')
        ipam=network.get('IPAM')
        if not isinstance(ipam,dict):raise ValueError('Missing Docker IPAM metadata: '+str(name))
        configurations=ipam.get('Config')
        if configurations is None or configurations==[]:
            if driver not in ('host','null'):
                raise ValueError('Missing subnet configuration for Docker network: '+str(name))
            continue
        if not isinstance(configurations,list):raise ValueError('Unexpected subnet configuration: '+str(name))
        for row in configurations:
            if not isinstance(row,dict) or not isinstance(row.get('Subnet'),str) or not row['Subnet']:
                raise ValueError('Missing subnet entry for Docker network: '+str(name))
            result.append(ipaddress.ip_network(row['Subnet']))
    return result


def compose(stage,state,*args,timeout=100):
    return call([state['compose'],'--project-directory',stage,'-p',state['project'],'-f',stage/'compose.yaml',*args],timeout=timeout)


def install_modes(stage,plan):
    """Directly executed checkers need x bits on native Linux bind mounts."""
    executables={stage/'config/challenges'/slug/'checker.py' for slug in plan['services']}
    for path in (stage,*stage.rglob('*')):
        if path.is_symlink():raise ValueError('Linked install member refused')
        path.chmod(0o755 if path.is_dir() or path in executables else 0o644)
    stage.chmod(0o700);(stage/'.env').chmod(0o600)
    if any(not p.is_file() or stat.S_IMODE(p.stat().st_mode)!=0o755 for p in executables):
        raise ValueError('Checker executable mode differs')


def retained_store(bundle,storage,before):
    """Read-only validation of one explicitly frozen, cleaned prior attempt."""
    plan=read(bundle/'runtime-plan.json');reuse=plan.get('storage_reuse')
    if not isinstance(reuse,dict) or set(reuse)!={'previous_project','bundle_lock_sha256','storage_plan_sha256'} \
            or not re.fullmatch(r'silverhill-rehearsal-multi-[0-9a-f]{12}',reuse.get('previous_project','')):
        raise ValueError('Explicit retained-storage contract required')
    previous=BASE/reuse['previous_project'];old=identity(previous)
    for filename,key in (('bundle-lock.json','bundle_lock_sha256'),('storage-plan.json','storage_plan_sha256')):
        storage.trusted(previous/filename)
        if sha(previous/filename)!=reuse[key]:raise ValueError('Frozen prior storage contract changed')
    storage.trusted(previous/'report.json');report=read(previous/'report.json')
    if report.get('status')!='failed' or report.get('cleanup_errors')!=[] \
            or not all(report.get(k) is True for k in ('original_inventory_preserved','original_host_network_state_restored','private_keys_retired')) \
            or old['originals']!=before or old['images']!=images():
        raise ValueError('Prior attempt does not prove clean cleanup and unchanged inventory')
    disk_plan=read(bundle/'storage-plan.json')
    if disk_plan!=read(previous/'storage-plan.json') or old['plan']['teams']!=plan['teams'] \
            or old['plan']['services']!=plan['services'] or old['plan']['input_sha256']!=plan['input_sha256']:
        raise ValueError('Retained disk/source identity differs')
    store=storage.Store.load(Path(disk_plan['root'])/'state.json')
    if store.plan!=disk_plan:raise ValueError('Retained storage state differs from the frozen plan')
    store.no_containers();store.verify()
    return store


def select_store(r):
    if 'storage_reuse' in r.plan:
        return retained_store(r.stage,r.m['storage'],r.state['originals'])
    return r.m['storage'].provision(read(r.stage/'storage-plan.json'),r.plan['storage_allocation_mib'])


# Runs only in a network-none, non-root helper with source and seed mounted RO
# for reuse. Data volumes are deliberately absent. No existing source is repaired.
SOURCE_VERIFY="""from pathlib import Path
import hashlib,os,stat
assert os.getuid()==1000
def files(root):
    result={}
    for p in root.rglob('*'):
        rel=p.relative_to(root).as_posix()
        if rel=='lost+found':continue
        mode=p.lstat().st_mode
        assert not stat.S_ISLNK(mode), 'Linked source refused'
        if stat.S_ISREG(mode):result[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            assert stat.S_ISDIR(mode), 'Special source refused'
            result[rel+'/']=None
    return result
assert files(Path('/workspace'))==files(Path('/seed')), 'Retained source changed; preserve for review'
"""


def preflight(bundle,expected_host,compose_path):
    if sys.platform!='linux' or os.geteuid()!=0 or socket.gethostname()!=expected_host:
        raise ValueError('Use root on the explicitly reviewed Linux host')
    for tool in ('ip','ss','wg','modprobe','modinfo','rmmod','iptables','ip6tables','iptables-save','ip6tables-save',
                 'systemd-run','systemctl','sshd','ssh','sftp','ssh-keygen','sudo','visudo',
                 'useradd','userdel','groupadd','groupdel','mkfs.ext4','mount','findmnt','losetup','blkid'):
        if not shutil.which(tool,path=ENV['PATH']):raise ValueError('Required installed tool missing: '+tool)
    plan=verify_bundle(bundle)
    if plan['teams'][0]<3 or len(plan['teams'])!=2 or plan['native_executed'] is not False:
        raise ValueError('Only two fresh pilot teams >=3 are allowed')
    for p in (CORE,CLIENT,KEYS,SUDOERS,Path('/run/silverhill-control'),Path('/run/silverhill-access')):
        if p.exists() or p.is_symlink():raise ValueError('Existing access/code state; preserve '+str(p))
    import grp,pwd
    try:grp.getgrnam(GROUP)
    except KeyError:pass
    else:raise ValueError('Pilot group exists')
    try:grp.getgrgid(GID)
    except KeyError:pass
    else:raise ValueError('Pilot GID exists')
    for team in plan['teams']:
        for lookup,arg in ((pwd.getpwnam,f'silverhill-team{team:03}'),(pwd.getpwuid,18000+team)):
            try:lookup(arg)
            except KeyError:continue
            raise ValueError('Pilot account/UID exists')
    verify_ssh_port_free()
    if call(['ss','-H','-lun','sport = :51820']).stdout.strip():raise ValueError('Existing host UDP listener on 51820')
    if sha(compose_path)!=COMPOSE_SHA:raise ValueError('Pinned existing Compose binary differs')
    result=call([compose_path,'version','--short']).stdout.strip()
    if result not in ('2.40.3','v2.40.3'):raise ValueError('Pinned Compose version differs')
    before=inventory()
    if len(before)!=46 or any(r.split()[-1] not in ('exited','created') for r in before):
        raise ValueError('Require the reviewed 46 stopped original containers')
    runtime=json.loads(docker('info','--format','{{json .Runtimes}}').stdout)
    if not {'runsc','runsc-workspace'}<=set(runtime):raise ValueError('Both native sandbox profiles are required')
    lock=read(bundle/'platform-lock.json')
    aliases={'aarch64':'arm64','x86_64':'amd64'}
    if lock['architecture']!=aliases.get(platform.machine(),platform.machine()):raise ValueError('Native image architecture differs')
    expected={s['image'] for s in read(bundle/'compose.yaml')['services'].values()}|{lock['images']['reset']}
    for image in expected:
        row=json.loads(docker('image','inspect',image).stdout)[0]
        volumes=row['Config'].get('Volumes') or {}
        allowed_volumes={'/var/lib/postgresql/data'} if image==lock['images']['postgres'] else set()
        if row['Id']!=image or row['Os']!='linux' or row['Architecture']!=lock['architecture'] or set(volumes)-allowed_volumes:
            raise ValueError('Loaded native image identity/configuration differs')
    policy=read(bundle/'access-policy.json')
    for image in {r['image'] for x in policy['teams'].values() for r in x.values()}|{x['image'] for x in policy['workspaces'].values()}:
        if json.loads(docker('image','inspect',image).stdout)[0]['Config'].get('User')!='1000:1000':
            raise ValueError('Application/workspace image must default to UID1000')
    if 'storage_reuse' in plan:
        spec=importlib.util.spec_from_file_location('_silverhill_retained_storage',bundle/'core/storage.py')
        storage=importlib.util.module_from_spec(spec);spec.loader.exec_module(storage)
        retained_store(bundle,storage,before)
    else:
        for row in read(bundle/'storage-plan.json')['volumes']:
            found=docker('volume','inspect',row['name'],check=False)
            if found.returncode==0:raise ValueError('Fresh bounded pilot volume already exists')
            docker('info','--format','{{.ServerVersion}}')
        if Path(read(bundle/'storage-plan.json')['root']).exists():raise ValueError('New storage root already exists')
    for name in read(bundle/'compose.yaml')['services']:
        spec=read(bundle/'compose.yaml')['services'][name]
        if spec.get('container_name') and docker('inspect',spec['container_name'],check=False).returncode==0:
            raise ValueError('Assigned container already exists')
    memory={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()}
    if memory['MemAvailable']<4*1024**3:raise ValueError('Need at least 4 GiB available for this bounded pilot')
    if shutil.disk_usage('/var/lib').free<4*1024**3:raise ValueError('Insufficient disk reserve for fresh pilot storage')
    if call(['/usr/sbin/ip','netns','list']).stdout.strip():raise ValueError('Existing network namespaces require separate review')
    # Both new ranges must be clear of every current Docker subnet and host route.
    import ipaddress
    wanted=[ipaddress.ip_network(x) for x in ('10.78.0.0/16','10.190.0.0/24','192.0.2.0/24','10.79.0.0/16')]
    ids=docker('network','ls','-q').stdout.split()
    nets=json.loads(docker('network','inspect',*ids).stdout) if ids else []
    occupied=docker_subnets(nets)
    for row in json.loads(call(['/usr/sbin/ip','-j','route','show','table','all']).stdout):
        if row.get('dst') and row['dst']!='default':occupied.append(ipaddress.ip_network(row['dst'],strict=False))
    if any(a.overlaps(b) for a in wanted for b in occupied if a.version==b.version):raise ValueError('Pilot subnet collision')
    return plan,before


def launch(bundle,expected_host,compose_path,seconds):
    plan,before=preflight(bundle,expected_host,compose_path)
    if not 600<=seconds<=plan['timing']['fixture_hard_deadline_seconds']-180:raise ValueError('Unreviewed worker time budget')
    stage=BASE/bundle.name
    if stage.exists() or stage.is_symlink():raise ValueError('Native stage already exists; inspect rather than rerun')
    BASE.mkdir(mode=0o700,exist_ok=True)
    shutil.copytree(bundle,stage)
    install_modes(stage,plan)
    verify_bundle(stage)
    m=modules(stage);m['rehearsal_host'].trusted(compose_path)
    host=m['rehearsal_host'].snapshot();wg_plan=m['rehearsal_host'].wireguard_plan()
    token=stage.name.rsplit('-',1)[1]
    state=dict(project=stage.name,unit='sh-multi-'+token,compose=str(compose_path),plan=plan,
        originals=before,images=images(),host=host,module_plan=wg_plan,expires_unix=time.time()+seconds,
        seconds=seconds,phase='armed',owned_files={},owned_dirs={},namespaces={},networks={},accounts=[],
        keys={},storage_retained=True,public_ports_opened=False)
    write(stage/'state.json',state)
    # Persist the shared expiry before starting any container. It cannot be extended by begin/reconnect.
    with (stage/'.env').open('a') as f:f.write(f'SILVERHILL_EXPIRES_UNIX={state["expires_unix"]}\n')
    cleanup=f'/usr/bin/python3 -I -B {stage}/native_multi_service.py cleanup --stage {stage}'
    command=['systemd-run','--unit',state['unit'],'--service-type=exec',
        '--property=RuntimeMaxSec='+str(seconds),'--property=TimeoutStopSec=130',
        '--property=KillMode=control-group','--property=LimitFSIZE=infinity',
        '--property=MemoryMax=2G','--property=TasksMax=192','--property=ExecStopPost='+cleanup,
        '/usr/bin/python3','-I','-B',stage/'native_multi_service.py','worker','--stage',stage]
    # The independent timer's action targets only this unique worker unit.
    call(['systemd-run','--unit',state['unit']+'-deadline','--on-active='+str(seconds+180)+'s',
          '/usr/bin/systemctl','stop',state['unit']])
    try:call(command)
    except BaseException:
        state['phase']='launch-failed';write(stage/'state.json',state)
        call(['systemctl','stop',state['unit']+'-deadline.timer'],check=False)
        raise
    print(json.dumps(dict(stage=str(stage),unit=state['unit'],seconds=seconds,report=str(stage/'report.json'),public_ports_opened=False),indent=2))


class Run:
    def __init__(self,stage):
        self.stage=stage;self.state=identity(stage);self.m=modules(stage);self.children=[]
        self.policy=read(stage/'access-policy.json');self.plan=self.state['plan']
        self.report=dict(status='running',checks=[],participant_solve_tested=False,
            native_capacity_tested=False,public_ports_opened=False,storage_retained=True)
    def save(self):write(self.stage/'state.json',self.state)
    def check(self,message):
        self.report['checks'].append(message);write(self.stage/'worker-report.json',self.report);print('PASS: '+message,flush=True)
    def own_dir(self,path,mode=0o700):
        self.m['rehearsal_host'].trusted(path.parent)
        if path.exists() or path.is_symlink():raise ValueError('New owned path already exists: '+str(path))
        path.mkdir(mode=mode);path.chmod(mode);self.state['owned_dirs'][str(path)]=path.stat().st_ino;self.save()
    def put(self,path,raw,mode=0o644,key=False):
        if isinstance(raw,str):raw=raw.encode()
        self.m['rehearsal_host'].trusted(path.parent)
        if path.exists() or path.is_symlink():raise ValueError('New owned file already exists; preserve '+str(path))
        # Intended content is journaled before creating the file. Partial writes are retained on mismatch.
        self.state['owned_files'][str(path)]=hashlib.sha256(raw).hexdigest()
        self.state.setdefault('file_inodes',{})[str(path)]=None;self.save()
        try:fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
        except FileExistsError:
            self.state['owned_files'].pop(str(path));self.state['file_inodes'].pop(str(path));self.save();raise
        self.state['file_inodes'][str(path)]=os.fstat(fd).st_ino;self.save()
        with os.fdopen(fd,'wb') as f:f.write(raw)
        path.chmod(mode)
        if key:self.state['keys'][str(path)]=hashlib.sha256(raw).hexdigest();self.save()
    def child(self,args,name,ready=None):
        log=(self.stage/(name+'.stderr')).open('w')
        p=subprocess.Popen(list(map(str,args)),stdout=subprocess.PIPE,stderr=log,text=True,env=ENV)
        self.children.append(p)
        if ready and (not select.select([p.stdout],[],[],5)[0] or p.stdout.readline().strip()!=ready):
            raise ValueError('Owned '+name+' failed its readiness signal; inspect its log')
        return p
    def ns(self,team,*words,**kw):return call(['/usr/sbin/ip','netns','exec',self.state['peer_names'][str(team)],*words],**kw)
    def ssh(self,team,body='',request=None,key_team=None,allowed=True):
        args=['/usr/bin/ssh','-F','/dev/null','-T','-p','2222','-i',str(self.stage/f'client{key_team or team}'),
              '-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes',
              '-o','UserKnownHostsFile='+str(self.stage/'known_hosts'),'-o','ConnectTimeout=5',
              f'silverhill-team{team:03}@10.78.0.254']
        if request is not None:args.append(request)
        result=self.ns(team,*args,input=body,check=False,timeout=125)
        if (result.returncode==0)!=allowed:raise ValueError('Unexpected authenticated SSH result: '+(result.stdout+result.stderr)[-1200:])
        return result.stdout
    def sftp(self,team,batch):
        return self.ns(team,'/usr/bin/sftp','-F','/dev/null','-b','-','-P','2222',
            '-i',str(self.stage/f'client{team}'),'-o','BatchMode=yes','-o','IdentitiesOnly=yes',
            '-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(self.stage/'known_hosts'),
            f'silverhill-team{team:03}@10.78.0.254',input='\n'.join(batch)+'\n',timeout=40)
    def guard(self):
        self.m['network_guard'].Guard.load(CORE/'network-state.json').verify(self.policy)
    def query(self,code):
        return compose(self.stage,self.state,'exec','-T','web','python','-B','-c',
            'import django;django.setup();'+code).stdout
    def wait_round(self,after=-1):
        until=min(time.monotonic()+160,time.monotonic()+self.state['expires_unix']-time.time()-30)
        while time.monotonic()<until:
            value=json.loads(self.query("import json;from ctf_gameserver.web.scoring.models import StatusCheck;print(json.dumps(list(StatusCheck.objects.values('task__tick','task__team__net_number','task__service__slug','status'))))"))
            self.report['last_team_service_checks']=value[-64:]
            rows=[r for r in value if r['task__tick']>after and r['status']==0]
            for tick in sorted({r['task__tick'] for r in rows}):
                if {(r['task__team__net_number'],r['task__service__slug']) for r in rows if r['task__tick']==tick}=={(t,s) for t in self.plan['teams'] for s in self.plan['services']}:return tick
            time.sleep(3)
        raise ValueError('No complete successful two-team/all-service round before deadline')

    def diagnostics(self):
        # Private root-only evidence, captured before ephemeral DB/logs disappear.
        # Failure to collect it must never mask the original error or skip cleanup.
        result={'last_team_service_checks':self.report.get('last_team_service_checks',[]),
                'checker_modes':{slug:oct(stat.S_IMODE((self.stage/'config/challenges'/slug/'checker.py').stat().st_mode))
                                 for slug in self.plan['services']}}
        roles=['controller',*['checker-'+slug for slug in self.plan['services']]]
        try:
            value=compose(self.stage,self.state,'ps','--all','--format','json',timeout=8)
            result['role_state']=value.stdout[-16000:]
        except Exception as error:result['state_error']=type(error).__name__
        try:
            value=compose(self.stage,self.state,'logs','--no-color','--tail','30',*roles,timeout=8)
            result['private_log_tail']=(value.stdout+value.stderr)[-24000:]
        except Exception as error:result['log_error']=type(error).__name__
        write(self.stage/'private-failure-diagnostics.json',result)
        self.report['private_failure_diagnostics']='private-failure-diagnostics.json'


def setup(r):
    s=r.state;stage=r.stage;m=r.m
    if inventory()!=s['originals'] or images()!=s['images'] or m['rehearsal_host'].snapshot()!=s['host']:
        raise ValueError('Host state changed since preflight')
    store=select_store(r)
    r.check('retained bounded source/data verified without provisioning; accepted teams 1/2 disks excluded'
            if 'storage_reuse' in r.plan else 'fresh bounded source/data filesystems provisioned; accepted teams 1/2 disks excluded')
    r.own_dir(CORE,0o711)
    for p in (stage/'core').iterdir():r.put(CORE/p.name,p.read_bytes(),0o755 if p.name in ('team_access.py','ssh_gate.py','transfer_gate.py','team_transfer.py') else 0o644)
    r.own_dir(CORE/'releases',0o755)
    for slug in r.plan['services']:
        source=stage/'config/challenges'/slug/'release';r.own_dir(CORE/'releases'/slug,0o755)
        for p in sorted(source.rglob('*')):
            target=CORE/'releases'/slug/p.relative_to(source)
            if p.is_dir():r.own_dir(target,0o755)
            else:r.put(target,p.read_bytes())
    if not CLIENT.parent.exists():r.own_dir(CLIENT.parent,0o755)
    r.own_dir(CLIENT);r.put(CLIENT/'config.json','{}\n',0o600)
    for role,subnet in (('backend','10.190.0.0/24'),('game','10.78.0.0/16')):
        name=s['project']+'_'+role
        args=['network','create','--internal','--subnet',subnet,'--label',LABEL+'='+s['project']]
        if role=='game':args+=['--label','silverhill.kind=guarded-game']
        s['networks'][name]=None;r.save();identifier=docker(*args,name).stdout.strip();s['networks'][name]=identifier;r.save()
    net=json.loads(docker('network','inspect',r.policy['network']).stdout)[0]
    guard_state=m['network_guard'].configuration(r.policy,net,[])
    guard_state.update(phase='installing',prepare_owned_bridge=True)
    r.put(CORE/'network-state.json',json.dumps(guard_state)+'\n',0o600)
    guard=m['network_guard'].Guard(guard_state);guard.prepare(r.policy);guard.install(r.policy)
    guard_state['phase']='ready';raw=(json.dumps(guard_state)+'\n').encode()
    (CORE/'network-state.json').write_bytes(raw);s['owned_files'][str(CORE/'network-state.json')]=hashlib.sha256(raw).hexdigest();r.save()
    r.policy.update(participant_access_enabled=True,workspace_access_enabled=True,workspace_file_transfer_enabled=True,service_control_enabled=True)
    r.put(CORE/'access-policy.json',json.dumps(r.policy)+'\n',0o600)
    r.own_dir(Path('/run/silverhill-access'))
    r.child(['/usr/bin/python3','-I','-B',CORE/'workspace_control.py'],'control')
    until=time.monotonic()+8
    while not all(Path(x['control_directory'],'control.sock').exists() for x in r.policy['workspaces'].values()):
        if time.monotonic()>until:raise ValueError('Control sockets did not initialize')
        time.sleep(.1)
    s['rpc_inodes']={str(p):p.stat().st_ino for p in (Path('/run/silverhill-control'),*Path('/run/silverhill-control').rglob('*'))};r.save()
    for team,rows in r.policy['teams'].items():
        for slug,row in rows.items():
            name=s['project']+'-seed-'+team+'-'+slug;s['seed_names']=s.get('seed_names',[])+[name];r.save()
            code="from pathlib import Path;import shutil,os;assert os.getuid()==1000;p=Path('/workspace');assert not [x for x in p.iterdir() if x.name!='lost+found'];shutil.copytree('/seed',p,dirs_exist_ok=True)"
            reuse='storage_reuse' in r.plan
            if reuse:code=SOURCE_VERIFY
            docker('run','--rm','--name',name,'--label',LABEL+'='+s['project'],'--pull','never','--runtime','runsc',
                '--network','none','--user','1000:1000','--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges:true','--memory','128m','--cpus','.25','--pids-limit','64',
                '--mount','type=volume,src='+row['source_volume']+',dst=/workspace'+(',readonly' if reuse else ''),
                '--mount','type=bind,src='+str(CORE/'releases'/slug)+',dst=/seed,readonly',r.policy['reset_image'],
                'python','-I','-B','-c',code,timeout=50)
    # Hold tmpfs platform volumes across init's exit. They never contain team disks.
    mounts=[]
    for name,mib in (('pgdata',512),('staticfiles',128)):
        volume=s['project']+'_'+name
        docker('volume','create','--label',LABEL+'='+s['project'],'--label','com.docker.compose.project='+s['project'],
            '--label','com.docker.compose.volume='+name,'--opt','type=tmpfs','--opt','device=tmpfs','--opt',f'o=size={mib}m,mode=1777',volume)
        mounts+=['--mount',f'type=volume,src={volume},dst=/hold/{name}']
    docker('run','-d','--name',s['project']+'-keeper','--label',LABEL+'='+s['project'],'--pull','never',
        '--runtime','runsc','--network','none','--user','1000:1000','--read-only','--cap-drop','ALL',
        '--security-opt','no-new-privileges:true','--memory','128m','--cpus','.1','--pids-limit','64',
        *mounts,read(stage/'platform-lock.json')['images']['app'],'python','-I','-B','-c',f'import time;time.sleep({s["seconds"]})')
    names=[v['container'] for rows in r.policy['teams'].values() for v in rows.values()]+[v['container'] for v in r.policy['workspaces'].values()]
    compose(stage,s,'create',*names)
    compose(stage,s,'up','-d','--no-deps',*[v['container'] for v in r.policy['workspaces'].values()])
    for team,item in r.policy['workspaces'].items():m['workspace_shell'].validate(json.loads(docker('inspect',item['container']).stdout)[0],r.policy,team)
    store.verify();r.guard();r.check('all applications begin stopped; two common workspaces contain only matching source mounts')


def install_ssh(r):
    s=r.state;stage=r.stage
    r.own_dir(KEYS,0o755);r.own_dir(CORE/'ssh-homes',0o711)
    s['accounts']=[dict(name=f'silverhill-team{t:03}',uid=18000+t,home=str(CORE/'ssh-homes'/f'silverhill-team{t:03}')) for t in r.plan['teams']];r.save()
    call(['/usr/sbin/groupadd','--gid',GID,GROUP])
    for row in s['accounts']:
        r.own_dir(Path(row['home']),0o555)
        call(['/usr/sbin/useradd','--uid',row['uid'],'--gid',GID,'--no-create-home','--home-dir',row['home'],'--shell','/bin/sh','--password','*',row['name']])
    def key(path):
        s['keys'][str(path)]=None;r.save()
        try:call(['/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',path])
        finally:
            if path.is_file():s['keys'][str(path)]=sha(path);r.save()
    key(stage/'host_key')
    for t in r.plan['teams']:
        key(stage/f'client{t}');r.put(KEYS/f'silverhill-team{t:03}',(stage/f'client{t}.pub').read_bytes())
    r.put(SUDOERS,f'Defaults:%{GROUP} env_reset, !setenv\n%{GROUP} ALL=(root) NOPASSWD: /opt/silverhill/team_access.py *, /opt/silverhill/team_transfer.py\n',0o440)
    call(['/usr/sbin/visudo','-cf',SUDOERS])
    users=' '.join(x['name'] for x in s['accounts'])
    config=f'''Port 22222
ListenAddress 127.0.0.1
HostKey {stage}/host_key
PidFile {stage}/sshd.pid
AuthorizedKeysFile {KEYS}/%u
ForceCommand /opt/silverhill/transfer_gate.py
UsePAM no
PermitRootLogin no
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
StrictModes yes
PermitTTY yes
PermitUserEnvironment no
PermitUserRC no
DisableForwarding yes
AllowTcpForwarding no
AllowStreamLocalForwarding no
AllowAgentForwarding no
X11Forwarding no
PermitTunnel no
LoginGraceTime 10
MaxAuthTries 2
MaxSessions 2
MaxStartups 2:30:4
Subsystem sftp internal-sftp
AllowUsers {users}
AllowGroups {GROUP}
'''
    r.put(stage/'sshd_config',config,0o600);call(['/usr/sbin/sshd','-t','-f',stage/'sshd_config'])
    effective=dict(x.split(' ',1) for x in call(['/usr/sbin/sshd','-T','-f',stage/'sshd_config']).stdout.splitlines() if ' ' in x)
    for k,v in {'listenaddress':'127.0.0.1:22222','forcecommand':'/opt/silverhill/transfer_gate.py','authenticationmethods':'publickey','passwordauthentication':'no','disableforwarding':'yes'}.items():
        if effective.get(k)!=v:raise ValueError('Dedicated SSH effective settings differ')
    r.child(['/usr/sbin/sshd','-D','-e','-f',stage/'sshd_config'],'sshd')
    pub=(stage/'host_key.pub').read_text().split();r.put(stage/'known_hosts','[10.78.0.254]:2222 '+' '.join(pub[:2])+'\n',0o600)


def vpn(r):
    s=r.state;stage=r.stage;token=s['project'].rsplit('-',1)[1];under='sh-mu-'+token
    s['peer_names']={str(t):f'sh-m{t}-'+token for t in r.plan['teams']};r.save()
    call(['/usr/sbin/modprobe','wireguard'])
    for name in [under,*s['peer_names'].values()]:
        call(['/usr/sbin/ip','netns','add',name]);s['namespaces'][name]=Path('/run/netns',name).stat().st_ino;r.save()
        call(['/usr/sbin/ip','-n',name,'link','set','lo','up'])
    def ip(name,*words):return call(['/usr/sbin/ip','-n',name,*words])
    ip(under,'link','add','underbr','type','bridge');ip(under,'addr','add','192.0.2.1/24','dev','underbr');ip(under,'link','set','underbr','up')
    private={'gw':call(['wg','genkey']).stdout.strip()}
    private.update({str(t):call(['wg','genkey']).stdout.strip() for t in r.plan['teams']})
    public={k:call(['wg','pubkey'],input=v+'\n').stdout.strip() for k,v in private.items()}
    server='[Interface]\nPrivateKey = '+private['gw']+'\nListenPort = 51820\n'
    for team in r.plan['teams']:server+=f'\n[Peer]\nPublicKey = {public[str(team)]}\nAllowedIPs = 10.79.{team}.1/32\n'
    r.put(stage/'server.wg.conf',server,0o600,key=True)
    guard=r.m['network_guard'].Guard.load(CORE/'network-state.json');config=read(stage/'gateway-plan.json')
    r.m['participant_gateway'].Gateway(config,stage).start(r.policy,guard,transport_namespace=under)
    for team in r.plan['teams']:
        name=s['peer_names'][str(team)]
        call(['/usr/sbin/ip','netns','exec',under,'ip','link','add','u'+str(team),'type','veth','peer','name','under','netns',name])
        ip(under,'link','set','u'+str(team),'master','underbr');ip(under,'link','set','u'+str(team),'up')
        ip(name,'link','set','under','up');ip(name,'addr','add',f'192.0.2.{team+10}/24','dev','under')
        path=stage/f'peer{team}.wg.conf'
        r.put(path,'[Interface]\nPrivateKey = '+private[str(team)]+'\n\n[Peer]\nPublicKey = '+public['gw']+'\nEndpoint = 192.0.2.1:51820\nAllowedIPs = 10.78.0.0/16\n',0o600,key=True)
        ip(name,'link','add','wg0','type','wireguard');r.ns(team,'wg','setconf','wg0',path)
        ip(name,'addr','add',f'10.79.{team}.1/32','dev','wg0');ip(name,'link','set','wg0','mtu','1380');ip(name,'link','set','wg0','up');ip(name,'route','add','10.78.0.0/16','dev','wg0')
    private.clear()
    for mode,args in (('host',[]),('vpn',['--address','10.78.0.254','--port','2222'])):
        words=['/usr/bin/python3','-I','-B',stage/'core/access_relay.py',mode,'--unix-path',stage/'relay.sock',*args]
        if mode=='vpn':words=['/usr/sbin/ip','netns','exec',config['namespace'],*words]
        r.child(words,'relay-'+mode,'RELAY_READY')


def worker(stage):
    r=Run(stage)
    try:
        setup(r);install_ssh(r);vpn(r)
        for team in r.plan['teams']:
            text=r.ssh(team,'id -u\npwd\nls\nexit\n')
            if '1000' not in text or any(slug not in text for slug in r.plan['services']):raise ValueError('Common SSH workspace content differs')
            r.ssh(team,key_team=next(t for t in r.plan['teams'] if t!=team),allowed=False)
            for slug in r.plan['services']:
                output=stage/f'download-{team}-{slug}.py';r.sftp(team,[f'get {slug}/server.py {output}'])
                if output.read_bytes()!=(stage/'config/challenges'/slug/'release/server.py').read_bytes():raise ValueError('Wrong source download')
        r.check('both encrypted peers reach their own common SSH/SFTP with every challenge; wrong-team keys refused')
        for team in r.plan['teams']:
            for slug in r.plan['services']:r.ssh(team,request='start '+slug)
        compose(stage,r.state,'up','-d','--wait','db')
        compose(stage,r.state,'run','--rm','-T','init')
        compose(stage,r.state,'up','-d','--wait','web','participant-web');r.guard()
        for team in r.plan['teams']:
            for slug,row in r.policy['teams'][str(team)].items():
                code=f"import urllib.request;assert b'ok' in urllib.request.urlopen('http://{row['game_address']}:{row['port']}/health',timeout=4).read()"
                r.ns(team,'python3','-I','-B','-c',code,timeout=10)
            r.ns(team,'python3','-I','-B','-c',"import urllib.request;assert b'Scoreboard' in urllib.request.urlopen('http://10.78.0.20:8080/competition/scoreboard/',timeout=5).read()",timeout=10)
        r.check('both services start independently and declared health/approved themed scoreboard load through VPN')
        r.query("from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl;c=GameControl.get_instance();c.start=timezone.now()+timedelta(seconds=3);c.end=c.start+timedelta(seconds="+str(r.plan['timing']['play_seconds'])+");c.save()")
        compose(stage,r.state,'up','-d','--wait','controller','submission',*['checker-'+slug for slug in r.plan['services']]);r.guard()
        tick=r.wait_round();r.check('real per-service checkers complete every team/service combination in the same round')
        first=r.plan['teams'][0];second=r.plan['teams'][1]
        for slug in r.plan['services']:
            original=(stage/'config/challenges'/slug/'release/server.py').read_bytes();edited=stage/('edit-'+slug+'.py');edited.write_bytes(original+b'\n# rehearsal source edit\n')
            r.sftp(first,[f'put {edited} {slug}/upload.py',f'rename {slug}/upload.py {slug}/server.py'])
            r.ssh(first,request='restart '+slug)
            other=stage/('neighbor-'+slug+'.py');r.sftp(second,[f'get {slug}/server.py {other}'])
            if other.read_bytes()!=original:raise ValueError('Source edit escaped its matching team')
        r.check('per-service source uploads and restarts remain team-scoped')
        # Enforce the existing production cooldown rather than weakening the broker for tests.
        time.sleep(31)
        for slug in r.plan['services']:
            r.ssh(first,request='reset-source '+slug)
            downloaded=stage/('reset-'+slug+'.py');r.sftp(first,[f'get {slug}/server.py {downloaded}'])
            if downloaded.read_bytes()!=(stage/'config/challenges'/slug/'release/server.py').read_bytes():raise ValueError('Source reset differs')
        r.wait_round(tick);r.guard();r.m['storage'].Store.load(Path(r.policy['storage_state'])).verify()
        r.check('source reset restores each starter while later real checker/history checks pass for both services and teams')
        r.report.update(status='passed-native-private-multi-service',services=r.plan['services'],teams=r.plan['teams'],
            theme='terminal-silver-native-scoreboard',external_participant_device_tested=False)
    except BaseException as error:
        r.report.update(status='failed',failure=type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):r.report['operation_stderr']=(error.stderr or '')[-4000:]
        try:r.diagnostics()
        except Exception as diagnostic_error:r.report['diagnostic_error']=type(diagnostic_error).__name__
        raise
    finally:
        write(stage/'worker-report.json',r.report)
        # systemd also kills the whole owned cgroup before ExecStopPost, including on forced termination.
        for child in r.children:child.terminate()
        for child in r.children:
            try:child.wait(timeout=120)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=3)


def cleanup(stage):
    state=identity(stage);m=modules(stage);errors=[]
    unit=call(['systemctl','show',state['unit'],'--property=ActiveState','--property=SubState']).stdout
    if 'ActiveState=active' in unit or 'SubState=running' in unit:raise ValueError('Stop the owned worker unit before cleanup')
    def attempt(label,fn):
        try:fn()
        except BaseException as e:errors.append(label+': '+type(e).__name__+': '+str(e))
    policy=read(CORE/'access-policy.json') if (CORE/'access-policy.json').exists() else read(stage/'access-policy.json')
    def containers():
        originals={x.split()[0] for x in state['originals']}
        rows=[]
        ids=docker('ps','-aq','--filter','label=com.docker.compose.project='+state['project']).stdout.split()
        if ids:rows=json.loads(docker('inspect',*ids).stdout)
        expected=read(stage/'compose.yaml')['services']
        for row in rows:
            role=(row['Config'].get('Labels') or {}).get('com.docker.compose.service')
            if row['Id'] in originals or role not in expected or row['Image']!=expected[role]['image']:
                raise ValueError('Changed project container; preserve')
        for name in state.get('seed_names',[])+[state['project']+'-keeper']:
            found=docker('inspect',name,check=False)
            if found.returncode:
                docker('info','--format','{{.ServerVersion}}');continue
            row=json.loads(found.stdout)[0]
            if row['Id'] in originals or (row['Config'].get('Labels') or {}).get(LABEL)!=state['project']:
                raise ValueError('Changed helper ownership; preserve')
            docker('rm','-f',row['Id'])
        for services in policy['teams'].values():
            for selected in services.values():m['team_access'].remove_reset_helper(policy,selected,selected['container'])
        compose(stage,state,'down','--volumes','--remove-orphans','--timeout','5')
    attempt('Owned containers',containers)
    def network():
        if (stage/'gateway-runtime.json').exists():m['participant_gateway'].Gateway(read(stage/'gateway-plan.json'),stage).stop()
        for name,inode in reversed(list(state['namespaces'].items())):
            p=Path('/run/netns',name)
            if not p.exists():continue
            if p.stat().st_ino!=inode or call(['/usr/sbin/ip','netns','pids',name]).stdout.strip():raise ValueError('Namespace changed or still has processes')
            call(['/usr/sbin/ip','netns','delete',name])
        guard_path=CORE/'network-state.json'
        if guard_path.exists():
            guard=m['network_guard'].Guard(read(guard_path));guard.remove(policy)
        for name,identifier in state['networks'].items():
            found=docker('network','inspect',name,check=False)
            if found.returncode:
                docker('info','--format','{{.ServerVersion}}');continue
            row=json.loads(found.stdout)[0]
            if identifier is not None and row['Id']!=identifier or row.get('Containers') or row.get('Labels',{}).get(LABEL)!=state['project']:
                raise ValueError('Owned network changed/nonempty; preserve')
            docker('network','rm',row['Id'])
        old=state['host']['bridge'];current=m['rehearsal_host'].bridge_state()
        if current['bridge_settings']!=old['bridge_settings']:raise ValueError('Old bridge flags differ')
        if not old['loaded'] and current['loaded']:
            if any(v!='0' for v in current['settings'].values()):raise ValueError('Global bridge flags differ')
            call(['/usr/sbin/rmmod','br_netfilter'])
        m['rehearsal_host'].retire_modules(state['host']['modules'],state['module_plan'])
    attempt('Owned networking',network)
    def accounts():
        import pwd,grp
        for row in state['accounts']:
            try:a=pwd.getpwnam(row['name'])
            except KeyError:continue
            if (a.pw_uid,a.pw_gid,a.pw_dir,a.pw_shell)!=(row['uid'],GID,row['home'],'/bin/sh'):raise ValueError('Account identity changed; preserve')
            call(['/usr/sbin/userdel',row['name']])
        try:g=grp.getgrnam(GROUP)
        except KeyError:return
        if g.gr_gid!=GID or g.gr_mem:raise ValueError('Group identity changed; preserve')
        call(['/usr/sbin/groupdel',GROUP])
    attempt('Temporary accounts',accounts)
    def files():
        rpc=Path('/run/silverhill-control')
        if rpc.exists():
            expected=state.get('rpc_inodes',{})
            for p in (rpc,*rpc.rglob('*')):
                if p.is_symlink() or expected.get(str(p))!=p.stat().st_ino:raise ValueError('Control socket tree changed; preserve')
            for name in sorted(expected,key=lambda n:len(Path(n).parts),reverse=True):
                p=Path(name)
                if p.exists():
                    if p.is_dir():p.rmdir()
                    elif stat.S_ISSOCK(p.lstat().st_mode):p.unlink()
                    else:raise ValueError('Unexpected control endpoint type')
        for name,checksum in {**state['owned_files'],**state['keys']}.items():
            p=Path(name)
            if p.is_symlink():raise ValueError('Owned file replaced by a link; preserve '+name)
            if not p.exists():continue
            if p.is_symlink() or not p.is_file() or p.stat().st_uid!=0 or sha(p)!=checksum:raise ValueError('Owned file changed; preserve '+name)
            if name in state['owned_files'] and state.get('file_inodes',{}).get(name)!=p.stat().st_ino:
                raise ValueError('Owned file identity changed or was not recorded; preserve '+name)
        for name in {**state['owned_files'],**state['keys']}:Path(name).unlink(missing_ok=True)
        access=Path('/run/silverhill-access')
        if access.exists():
            allowed={'operations.lock'}|{f'{team}-{slug}.lock' for team in state['plan']['teams'] for slug in state['plan']['services']}|{f'team{team:03}-{kind}-{n}.lock' for team in state['plan']['teams'] for kind in ('transfer','shell') for n in (0,1)}
            for p in access.iterdir():
                if p.name not in allowed or not p.is_file() or p.is_symlink() or p.stat().st_uid!=0:raise ValueError('Unrecognized broker state; preserve')
                p.unlink()
        for name,inode in sorted(state['owned_dirs'].items(),key=lambda x:len(Path(x[0]).parts),reverse=True):
            p=Path(name)
            if p.exists():
                if p.is_symlink() or p.stat().st_ino!=inode:raise ValueError('Owned directory changed; preserve')
                p.rmdir()
    if not errors:attempt('Temporary files/keys',files)
    def final():
        if inventory()!=state['originals'] or images()!=state['images']:raise ValueError('Original inventory differs')
        if m['rehearsal_host'].snapshot()!=state['host']:raise ValueError('Original host networking/module state differs')
        if any(p.exists() or p.is_symlink() for p in (CORE,CLIENT,KEYS,SUDOERS,Path('/run/silverhill-access'),Path('/run/silverhill-control'))):
            raise ValueError('Temporary access/code path remains; preserve for review')
        verify_ssh_port_free()
        if call(['ss','-H','-lun','sport = :51820']).stdout.strip():raise ValueError('Unexpected host UDP listener remains')
        storage_path=Path(read(stage/'access-policy.json')['storage_state'])
        if storage_path.exists():m['storage'].Store.load(storage_path).verify()
    attempt('Final preservation',final)
    report=read(stage/'worker-report.json') if (stage/'worker-report.json').exists() else {'status':'interrupted-before-report','checks':[]}
    if report.get('status')=='running':report['status']='interrupted-cleaned'
    report.update(cleanup_errors=errors,storage_retained=True,original_inventory_preserved=not errors,
        original_host_network_state_restored=not errors,private_keys_retired=not errors)
    if errors:report['status']='failed-cleanup'
    write(stage/'report.json',report)
    call(['systemctl','stop',state['unit']+'-deadline.timer'],check=False)
    print(json.dumps(report,indent=2))
    if errors:raise ValueError('Cleanup incomplete; preserve stage and inspect report')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('launch','worker','cleanup','status'))
    p.add_argument('--bundle',type=Path);p.add_argument('--stage',type=Path);p.add_argument('--expected-host');p.add_argument('--compose',type=Path);p.add_argument('--seconds',type=int,default=900)
    a=p.parse_args()
    if a.action=='launch':
        if not a.bundle or not a.expected_host or not a.compose:p.error('launch requires --bundle --expected-host --compose')
        launch(a.bundle.resolve(),a.expected_host,a.compose,a.seconds)
    else:
        if not a.stage:p.error('--stage is required')
        identity(a.stage)
        if a.action=='worker':worker(a.stage)
        elif a.action=='cleanup':cleanup(a.stage)
        else:
            target=a.stage/('report.json' if (a.stage/'report.json').exists() else 'worker-report.json')
            result=read(target) if target.exists() else {'status':read(a.stage/'state.json')['phase']}
            if target.name!='report.json' and result.get('status','').startswith('passed'):
                result['worker_status']=result['status'];result['status']='cleanup-pending'
            print(json.dumps(result,indent=2))
