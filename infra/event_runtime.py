"""Root-only installed event platform lifecycle. No cloud calls or destructive stop.

Requires separately installed team storage, guard, access policy and networks.
Provision/initialize are explicit; start never formats or initializes a database.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import socket
import stat
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
if __name__=='__main__':
    # -I excludes the script directory. Admit only trusted installed code before
    # importing local helpers; never repair isolation with the user's cwd/PATH.
    here=Path(__file__).absolute().parent
    for p in (here,*here.parents,*here.glob('*.py')):
        info=p.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Untrusted installed event code')
    sys.path.insert(0,str(here))
import platform_images
import platform_storage
import storage
import team_access
import workspace_shell

BASE=Path('/opt/silverhill-events')
COMPOSE_SHA='d26373b19e89160546d15407516cc59f453030d9bc5b43ba7faf16f7b4980137'


def read(path):return json.loads(Path(path).read_text())


def verify_bundle(stage):
    storage.trusted(stage,directory=True)
    lock=read(stage/'bundle-lock.json')
    generated={'runtime-state.json','runtime-state.next','runtime.lock',
               'last-operation-error.json','last-operation-error.next'}
    actual={p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()
            and p!=stage/'bundle-lock.json' and p.relative_to(stage).as_posix() not in generated}
    if set(lock)!=actual:raise ValueError('Installed bundle missing/unlisted files')
    for rel,digest in lock.items():
        p=stage/rel
        if Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('Invalid bundle member')
        storage.trusted(p)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Installed bundle changed')
    if any(p.is_symlink() for p in stage.rglob('*')):raise ValueError('Linked bundle refused')


def timer_text(stage,deadline):
    if stage.parent!=BASE or not re.fullmatch('silverhill-event-[a-z0-9-]{1,40}',stage.name):
        raise ValueError('Unexpected event installation path')
    if not isinstance(deadline,(int,float)) or not 0<deadline<4102444800:raise ValueError('Invalid event deadline')
    instant=datetime.fromtimestamp(deadline,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    service='[Unit]\nDescription=Stop only the SilverHill event platform\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 -I -B '+str(stage)+'/event_runtime.py stop --stage '+str(stage)+'\nTimeoutStartSec=180\nRestart=on-failure\nRestartSec=5s\n'
    timer='[Unit]\nDescription=Fixed SilverHill event stop deadline\n[Timer]\nOnCalendar='+instant+'\nPersistent=true\nAccuracySec=1s\nUnit='+stage.name+'-deadline.service\n[Install]\nWantedBy=timers.target\n'
    return service,timer


def roles(config):
    result=['db','web','participant-web','controller','submission']
    result+=sorted(n for n in config['services'] if n.startswith('checker-'))
    if not all(n in config['services'] for n in result) or len(result)<6:raise ValueError('Incomplete platform roles')
    return result


class Runtime:
    def __init__(self,stage,compose,expected_host=None):
        self.stage=Path(stage);self.compose=Path(compose)
        timer_text(self.stage,1)
        if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Use Linux/root on the reviewed host')
        if expected_host is not None and socket.gethostname()!=expected_host:raise ValueError('Wrong host')
        verify_bundle(self.stage);storage.trusted(self.compose)
        if hashlib.sha256(self.compose.read_bytes()).hexdigest()!=COMPOSE_SHA:raise ValueError('Pinned Compose differs')
        self.config=read(self.stage/'compose.yaml');self.plan=read(self.stage/'inputs/event-plan.json')
        if self.config['services']['db']['environment'].get('PGDATA')!='/var/lib/postgresql/data/pgdata':
            raise ValueError('Database requires the verified filesystem-root preserving child directory')
        self.project=self.stage.name;self.platform_roles=roles(self.config)
        seal=hashlib.sha256((self.stage/'bundle-lock.json').read_bytes()).hexdigest()
        self.state_path=self.stage/'runtime-state.json'
        if self.state_path.exists():
            storage.trusted(self.state_path);self.state=read(self.state_path)
            if self.state.get('host')!=socket.gethostname() or self.state.get('project')!=self.project \
                    or self.state.get('bundle_sha256')!=seal:
                raise ValueError('Event runtime binding differs')
        else:self.state={'project':self.project,'host':socket.gethostname(),'initialized':False,'bundle_sha256':seal}

    def save(self):
        temporary=self.state_path.with_suffix('.next')
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as f:json.dump(self.state,f);f.flush();os.fsync(f.fileno())
        os.replace(temporary,self.state_path)

    def run(self,*args,timeout=100):
        try:
            return storage.command([self.compose,'--project-directory',self.stage,'-p',self.project,
                                    '-f',self.stage/'compose.yaml',*args],timeout=timeout)
        except __import__('subprocess').CalledProcessError as error:
            # An init --rm container disappears before later Docker logs. Keep
            # its actual output privately; routine/public status never emits it.
            report={'arguments':list(map(str,args)),'returncode':error.returncode,
                    'stdout':(error.stdout or '')[-32768:],'stderr':(error.stderr or '')[-32768:]}
            temporary=self.stage/'last-operation-error.next'
            fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'w') as handle:
                json.dump(report,handle);handle.flush();os.fsync(handle.fileno())
            os.replace(temporary,self.stage/'last-operation-error.json')
            raise

    def store(self):
        selected=platform_storage.plan(self.project,read(self.stage/'platform-storage.json'))
        result=platform_storage.Store.load(Path(selected['root'])/'state.json')
        if result.plan!=selected:raise ValueError('Installed platform disk plan differs')
        result.verify();return result

    def prerequisites(self):
        deadline=self.plan['schedule']['stop_deadline_unix']
        if time.time()>=deadline:raise ValueError('Event window expired; start refused')
        lock=platform_images.load(self.stage/'platform-lock.json')
        loaded={k:json.loads(storage.command(storage.DOCKER+['image','inspect',v]).stdout)[0] for k,v in lock['images'].items()}
        platform_images.verify_loaded(lock,loaded,platform.machine())
        self.store()
        policy=read(self.stage/'inputs/access-policy.json')
        storage.trusted(team_access.POLICY);installed=read(team_access.POLICY)
        expected=dict(policy)
        for key in ('participant_access_enabled','workspace_access_enabled','workspace_file_transfer_enabled','service_control_enabled'):
            if installed.get(key) is not True:raise ValueError('Installed access policy is not ready')
            expected[key]=True
        if installed!=expected:raise ValueError('Installed team policy differs from event inputs')
        team_store=storage.Store.load(Path(policy['storage_state']))
        if team_store.plan!=read(self.stage/'inputs/storage-plan.json'):raise ValueError('Team disk plan differs')
        team_store.verify()
        team_access.load_network_guard(Path(policy['network_state'])).verify(installed)
        self.state['team_container_ids']=[r['Id'] for r in self.teams(installed)]
        for net in self.config['networks'].values():
            storage.command(storage.DOCKER+['network','inspect',net['name']])

    def arm_timer(self):
        texts=timer_text(self.stage,self.plan['schedule']['stop_deadline_unix'])
        root=Path('/etc/systemd/system');storage.trusted(root,directory=True)
        for suffix,text in zip(('service','timer'),texts):
            path=root/(self.project+'-deadline.'+suffix)
            if path.exists():
                storage.trusted(path)
                if path.read_text()!=text:raise ValueError('Existing event deadline unit differs')
            else:
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
                with os.fdopen(fd,'w') as f:f.write(text)
        storage.command(['/usr/bin/systemctl','daemon-reload'])
        storage.command(['/usr/bin/systemctl','enable','--now',self.project+'-deadline.timer'])

    def owned(self):
        ids=storage.command(storage.DOCKER+['ps','-aq','--filter','label=com.docker.compose.project='+self.project]).stdout.split()
        rows=json.loads(storage.command(storage.DOCKER+['inspect',*ids]).stdout) if ids else []
        for row in rows:
            labels=row['Config'].get('Labels') or {};role=labels.get('com.docker.compose.service')
            spec=self.config['services'].get(role)
            name=row['Name'].lstrip('/')
            expected_name=spec.get('container_name',self.project+'-'+str(role)+'-1') if spec else None
            init_run=role=='init' and re.fullmatch(re.escape(self.project)+'-init-run-[0-9a-f]{8,64}',name)
            if not spec or labels.get('com.docker.compose.project.working_dir')!=str(self.stage) \
                    or row['Image']!=spec['image'] or (name!=expected_name and not init_run):
                raise ValueError('Uncertain event container ownership; preserve')
        return rows

    def teams(self,policy):
        apps={v['container']:(team,slug,v) for team,services in policy['teams'].items() for slug,v in services.items()}
        shells={v['container']:team for team,v in policy['workspaces'].items()}
        names=[*apps,*shells]
        rows=json.loads(storage.command(storage.DOCKER+['inspect',*names]).stdout)
        if {r['Name'].lstrip('/') for r in rows}!=set(names):raise ValueError('Prepared team container set incomplete')
        for row in rows:
            name=row['Name'].lstrip('/')
            if name in apps:
                team,slug,selected=apps[name];team_access.validate_container(row,selected,policy,team,slug)
            else:workspace_shell.validate(row,policy,shells[name])
        return rows

    def initialize(self):
        if self.state['initialized']:raise ValueError('Already initialized; use start without initialization')
        self.prerequisites();self.owned();self.arm_timer();self.save()
        self.run('up','-d','--wait','db')
        self.run('run','--rm','-T','init')
        self.prerequisites()
        self.state['initialized']=True;self.save()
        return {'status':'initialized','platform_started':False}

    def start(self):
        if not self.state['initialized']:raise ValueError('Explicit initialization required; start never resets a database')
        self.prerequisites();self.owned();self.arm_timer();self.save()
        self.run('up','-d','--wait',*self.platform_roles)
        self.prerequisites()
        return {'status':'platform-started','applications_auto_started':False,'deadline':self.plan['schedule']['stop_deadline_unix']}

    def stop(self):
        # Do not require healthy mounts/guard to stop an owned failing platform.
        rows=self.owned()
        ids=self.state.get('team_container_ids',[])
        if ids:
            if not isinstance(ids,list) or len(set(ids))!=len(ids) or any(not re.fullmatch('[0-9a-f]{64}',x) for x in ids):
                raise ValueError('Invalid bound team container identities')
            bound=json.loads(storage.command(storage.DOCKER+['inspect',*ids]).stdout)
            if {r['Id'] for r in bound}!=set(ids):raise ValueError('Bound team container disappeared; inspect before stopping')
            rows+=bound
        running=[key for key,row in {r['Id']:r for r in rows}.items() if row['State']['Running']]
        if running:storage.command(storage.DOCKER+['stop','--timeout','10',*running],timeout=150)
        self.state['phase']='stopped';self.save()
        return {'status':'stopped','containers':len(running),'volumes_removed':False,'files_removed':False}

    def status(self):
        rows=self.owned()
        return {'initialized':self.state['initialized'],'expired':time.time()>=self.plan['schedule']['stop_deadline_unix'],
                'scope':'platform','running':sum(r['State']['Running'] for r in rows),'containers':len(rows),
                'team_containers_bound':len(self.state.get('team_container_ids',[])),'host':self.state['host']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('provision-platform','initialize','start','status','stop'))
    p.add_argument('--stage',type=Path,required=True);p.add_argument('--compose',type=Path);p.add_argument('--expected-host');p.add_argument('--max-total-mib',type=int)
    a=p.parse_args()
    # Timer invokes stop using the exact trusted binary bound during explicit preparation.
    if a.compose is None:
        storage.trusted(a.stage/'runtime-state.json');a.compose=Path(read(a.stage/'runtime-state.json')['compose'])
    if a.action not in ('status','stop') and not a.expected_host:p.error('Explicit --expected-host required')
    runtime=Runtime(a.stage,a.compose,a.expected_host)
    runtime.state['compose']=str(a.compose)
    import fcntl
    if a.action=='status':print(json.dumps(runtime.status(),indent=2));raise SystemExit(0)
    fd=os.open(a.stage/'runtime.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.action=='provision-platform':
            selected=platform_storage.plan(runtime.project,read(a.stage/'platform-storage.json'))
            result=platform_storage.provision(selected,a.max_total_mib);runtime.save();output={'status':'platform-storage-prepared','verified':result.verify()}
        else:output=getattr(runtime,a.action)()
        print(json.dumps(output,indent=2))
