"""Disposable local runc workspace/source/control probe. No cloud or SSH access.

An organizer-only adapter has Docker access for this fixture. Participant shells
receive only their own source volumes and read-only, team-scoped socket volume.
This is not native gVisor, production bind-mount or SSH authentication acceptance.
"""
import argparse
import contextlib
import http.client
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path


def inside():
    sys.path.insert(0,'/probe')
    import workspace_control
    config=json.loads(Path('/probe/config.json').read_text())
    policy=config['policy']; prefix=config['prefix']
    class DockerConnection(http.client.HTTPConnection):
        def connect(self):
            self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); self.sock.settimeout(10)
            self.sock.connect('/var/run/docker.sock')
    def api(method,path):
        with contextlib.closing(DockerConnection('localhost',timeout=10)) as client:
            client.request(method,'/v1.52'+path); response=client.getresponse(); data=response.read(65537)
            if len(data)>65536: raise ValueError('Fixture Docker response too large')
            if response.status not in (200,204,304): raise ValueError('Fixture operation failed')
            return data
    def worker(team,words):
        action,slug=words; selected=policy['teams'][team][slug]; name=selected['container']
        info=json.loads(api('GET','/containers/'+name+'/json'))
        labels=info['Config'].get('Labels') or {}
        if labels.get('silverhill.local-probe')!=prefix or labels.get('silverhill.team')!=team \
                or info['Image']!=selected['image'] or info['HostConfig']['Runtime']!='runc' \
                or info['Config']['User']!='1000:1000' or not info['HostConfig']['ReadonlyRootfs']:
            raise ValueError('Refuse foreign or changed fixture container')
        if action=='status':return True,json.dumps({'service':slug,'running':info['State']['Running']})
        if action not in ('start','stop','restart'):return False,'This neutral adapter tests start/stop/restart/status only'
        api('POST','/containers/'+name+'/'+action+('?t=2' if action!='start' else ''))
        return True,'completed '+action+' '+slug
    def listen(team):
        directory=Path('/run/silverhill-control')/('team'+team.zfill(3)); directory.chmod(0o711)
        path=directory/'control.sock'
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
            listener.bind(str(path)); path.chmod(0o600); os.chown(path,1000,1000); listener.listen(2)
            while True:
                connection,_=listener.accept();workspace_control.handle(connection,team,policy,worker)
    for team in policy['teams']:threading.Thread(target=listen,args=(team,),daemon=True).start()
    time.sleep(180)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inside',action='store_true')
    parser.add_argument('--runtime',choices=('runc',))
    parser.add_argument('--image');parser.add_argument('--workspace-image');parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    if args.inside:return inside()
    if args.runtime!='runc' or not args.image or not args.workspace_image or not args.report:
        parser.error('Supply explicit local runc, app/workspace images and a new report')
    if args.report.exists():raise FileExistsError('Preserve existing report')
    endpoint='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
    docker=['docker','--host',endpoint]
    def run(words,timeout=30,check=True,**kw):
        return subprocess.run(docker+list(map(str,words)),capture_output=True,text=True,timeout=timeout,check=check,**kw)
    image=json.loads(run(['image','inspect',args.image]).stdout)[0]['Id']
    workspace_image=json.loads(run(['image','inspect',args.workspace_image]).stdout)[0]['Id']
    prefix='silverhill-local-shell-'+secrets.token_hex(4); containers=[];volumes=[];controller=None
    original=set(run(['ps','-q','--no-trunc']).stdout.split())
    report=dict(status='running',runtime='runc',checks=[],cleanup_errors=[],started_unix=time.time(),
        scope='Local source sharing and real scoped Unix-socket protocol; neutral runc adapter, no production broker/SSH/gVisor claim')
    policy=dict(participant_access_enabled=True,workspace_access_enabled=True,service_control_enabled=True,teams={},workspaces={})
    def passed(message):report['checks'].append(message);print('PASS:',message,flush=True)
    def create(words):
        cid=run(['create','--pull','never','--label','silverhill.local-probe='+prefix,*words]).stdout.strip()
        containers.append(cid);return cid
    try:
        for team in ('1','2'):
            policy['teams'][team]={};policy['workspaces'][team]={}
            for slug in ('alpha','beta'):
                name=f'silverhill-team{int(team):03}-{slug}'
                if run(['inspect',name],check=False).returncode==0:raise ValueError('Refuse existing fixture name')
                policy['teams'][team][slug]=dict(container=name,image=image)
            if run(['inspect',f'silverhill-team{int(team):03}-workspace'],check=False).returncode==0:
                raise ValueError('Refuse existing workspace')
        for team,services in policy['teams'].items():
            for slug,item in services.items():
                for role in ('source','data'):
                    name=item['container']+'-'+role
                    if run(['volume','inspect',name],check=False).returncode==0:raise ValueError('Refuse existing volume')
                    run(['volume','create','--label','silverhill.local-probe='+prefix,name]);volumes.append(name)
                starter='from pathlib import Path\nimport time\nprint(Path("/workspace/message.txt").read_text(),flush=True)\nwhile True: time.sleep(1)\n'
                seed='from pathlib import Path;import os;os.chown("/source",0,0);os.chown("/data",0,0);'+\
                    'Path("/source/server.py").write_text('+repr(starter)+');'+\
                    f'Path("/source/message.txt").write_text("team{team}-{slug}-original");'+\
                    'Path("/data/keep.txt").write_text("persistent");'+\
                    '[os.chown(p,1000,1000) for p in ["/source/server.py","/source/message.txt","/data/keep.txt","/source","/data"]]'
                run(['run','--rm','--pull','never','--network','none','--user','0:0','--cap-drop','ALL','--cap-add','CHOWN',
                     '--read-only','--memory','64m','--pids-limit','32','--mount',f'type=volume,src={item["container"]}-source,dst=/source',
                     '--mount',f'type=volume,src={item["container"]}-data,dst=/data',image,'python','-I','-c',seed])
                cid=create(['--name',item['container'],'--runtime','runc','--network','none','--user','1000:1000',
                     '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','64m','--cpus','.25','--pids-limit','32',
                     '--label','silverhill.team='+team,'--mount',f'type=volume,src={item["container"]}-source,dst=/workspace',
                     '--mount',f'type=volume,src={item["container"]}-data,dst=/data',image,'python','-I','-B','/workspace/server.py'])
                run(['start',cid])
        with tempfile.TemporaryDirectory(prefix='silverhill-shell-probe-') as temp:
            root=Path(temp);(root/'config.json').write_text(json.dumps(dict(policy=policy,prefix=prefix)))
            shutil.copyfile(Path(__file__).resolve(),root/'probe.py')
            shutil.copyfile(Path(__file__).resolve().parents[1]/'workspace_control.py',root/'workspace_control.py')
            control_mounts=[]
            for team in policy['teams']:
                name=prefix+'-control-'+team;run(['volume','create','--label','silverhill.local-probe='+prefix,name]);volumes.append(name)
                control_mounts+=['--mount',f'type=volume,src={name},dst=/run/silverhill-control/team{team.zfill(3)}']
            controller=create(['--name',prefix+'-adapter','--network','none','--user','0:0','--cap-drop','ALL','--cap-add','CHOWN',
                '--read-only','--memory','96m','--cpus','.25','--pids-limit','32','--mount',f'type=bind,src={root},dst=/probe,readonly',
                '--mount','type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock',*control_mounts,
                workspace_image,'python','-B','/probe/probe.py','--inside'])
            run(['start',controller])
            shells={}
            for team in policy['teams']:
                source_mounts=[]
                for slug,item in policy['teams'][team].items():
                    source_mounts+=['--mount',f'type=volume,src={item["container"]}-source,dst=/workspace/challenges/{slug}']
                cid=create(['--name',f'silverhill-team{int(team):03}-workspace','--runtime','runc','--network','none','--user','1000:1000',
                    '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','128m','--cpus','.25','--pids-limit','64',
                    '--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700',*source_mounts,
                    '--mount',f'type=volume,src={prefix}-control-{team},dst=/run/silverhill-control,readonly',workspace_image])
                run(['start',cid]);shells[team]=cid
            deadline=time.monotonic()+15
            while True:
                check=run(['exec',shells['1'],'silverhill','status','alpha'],check=False)
                if check.returncode==0:break
                if time.monotonic()>deadline:raise ValueError('Scoped local control did not become ready: '+check.stderr[-300:])
                time.sleep(.2)
            for team,cid in shells.items():
                output=run(['exec',cid,'python','-c','import os;print(os.getuid());print(sorted(os.listdir("/workspace/challenges")))']).stdout
                if output.strip()!="1000\n['alpha', 'beta']":raise ValueError('Workspace user/layout differs')
            passed('two UID1000 common workspaces show both assigned challenge directories')
            run(['exec',shells['1'],'python','-c','from pathlib import Path;Path("/workspace/challenges/alpha/message.txt").write_text("patched-team1")'])
            observed=run(['exec',policy['teams']['1']['alpha']['container'],'cat','/workspace/message.txt']).stdout
            other=run(['exec',policy['teams']['2']['alpha']['container'],'cat','/workspace/message.txt']).stdout
            if observed!='patched-team1' or other!='team2-alpha-original':raise ValueError('Source sharing/team separation failed')
            passed('workspace edits reach only the matching team/service source volume')
            for slug in ('alpha','beta'):run(['exec',shells['1'],'silverhill','stop',slug])
            if json.loads(run(['exec',shells['1'],'silverhill','status','alpha']).stdout)['running'] is not False:
                raise ValueError('Service did not stop')
            run(['exec',shells['1'],'test','-f','/workspace/challenges/alpha/server.py'])
            passed('scoped control stops applications while common shell and files remain available')
            run(['exec',shells['1'],'silverhill','start','alpha'])
            run(['exec',shells['1'],'silverhill','restart','alpha'])
            if run(['exec',policy['teams']['1']['alpha']['container'],'cat','/data/keep.txt']).stdout!='persistent':
                raise ValueError('Application data changed')
            if 'patched-team1' not in run(['logs',policy['teams']['1']['alpha']['container']]).stdout:
                raise ValueError('Restart did not use edited source')
            passed('start/restart use edited source and preserve separate application data')
            for cid in shells.values():
                run(['exec',cid,'python','-c','import os;assert not os.path.exists("/var/run/docker.sock");assert not os.access("/etc",os.W_OK)'])
                if run(['exec',cid,'silverhill','status','../../host'],check=False).returncode==0:raise ValueError('Unsafe control accepted')
                if run(['exec',cid,'silverhill','start','alpha','--team','2'],check=False).returncode==0:raise ValueError('Team override accepted')
            passed('participant shells lack Docker socket/writable root and reject host paths/team overrides')
            report['status']='passed'
    except Exception as error:
        report.update(status='failed',failure=type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):report['operation_stderr']=(error.stderr or '')[-2000:]
        if controller:
            report['adapter_logs']=run(['logs',controller],check=False).stderr[-4000:]
            report['adapter_state']=json.loads(run(['inspect',controller]).stdout)[0]['State']
    finally:
        for cid in reversed(containers):
            try:
                info=json.loads(run(['inspect',cid]).stdout)[0]
                if info['Config']['Labels'].get('silverhill.local-probe')!=prefix:raise ValueError('Changed fixture ownership')
                run(['rm','-f',cid])
            except Exception as error:report['cleanup_errors'].append(str(error))
        for name in volumes:
            try:
                info=json.loads(run(['volume','inspect',name]).stdout)[0]
                if info['Labels'].get('silverhill.local-probe')!=prefix:raise ValueError('Changed volume ownership')
                run(['volume','rm',name])
            except Exception as error:report['cleanup_errors'].append(str(error))
        report['original_running_containers_preserved']=original<=set(run(['ps','-q','--no-trunc']).stdout.split())
        if report['cleanup_errors'] or not report['original_running_containers_preserved']:report['status']='failed-cleanup'
        report['finished_unix']=time.time();args.report.parent.mkdir(parents=True,exist_ok=True)
        with args.report.open('x',encoding='utf-8') as output:json.dump(report,output,indent=2);output.write('\n')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'cleanup_errors':report['cleanup_errors']}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
