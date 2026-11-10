"""Two encrypted peers share actual workspace/SSH/SFTP and scored game instances.

Organizer-operated private integration only. No public/cloud ingress or intended
participant exploit. One systemd cgroup bounds the worker; ExecStopPost owns cleanup.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import platform
import re
import secrets
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path('/opt/silverhill-pilots/arm-game-20261108')
COMPOSE=ROOT/'rehearsal-940fabe22fea/bundle/tools/cli-plugins/docker-compose'
DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','HOME':'/root'}
LABEL='silverhill.native-game'


def digest(raw):return hashlib.sha256(raw).hexdigest()


def write(path,value):
    raw=(json.dumps(value,indent=2)+'\n').encode();temp=path.with_name(path.name+'.new')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as out:out.write(raw)
    os.replace(temp,path)


def trusted(path):
    for p in (path,*path.parents):
        info=p.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise ValueError('Untrusted integration path')


def call(words,timeout=30,check=True,**kw):
    return subprocess.run(list(map(str,words)),capture_output=True,text=True,timeout=timeout,check=check,env=ENV,**kw)


def docker(words,**kw):return call(DOCKER+words,**kw)


def host_links():
    return sorted((row['ifname'],row['ifindex']) for row in json.loads(call(['/usr/sbin/ip','-j','link']).stdout))


def load(name,path):
    trusted(path);spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def state_at(stage):
    if stage.parent!=ROOT or not re.fullmatch('participant-[0-9a-f]{12}',stage.name):raise ValueError('Unexpected integration stage')
    trusted(stage);trusted(stage/'state.json');state=json.loads((stage/'state.json').read_text())
    token=stage.name.removeprefix('participant-')
    if state['token']!=token or state['project']!='silverhill-rehearsal-native-'+token \
            or state['unit']!='silverhill-participant-'+token:
        raise ValueError('Unexpected integration ownership: stage/project/unit identity')
    # Use the exact ID/name/state contract returned by native_game_stack.inventory.
    # Keep names and states in the baseline; accepting the older two-column
    # format would conceal a broken producer/consumer boundary.
    rows=state['originals']
    if not isinstance(rows,list) or len(rows)!=46 or not all(isinstance(row,str) and
            re.fullmatch(r'[0-9a-f]{64} [a-zA-Z0-9][a-zA-Z0-9_.-]* (exited|created)',row) for row in rows):
        raise ValueError('Unexpected integration ownership: require 46 ID/name/stopped-state rows')
    if len({row.split()[0] for row in rows})!=46 or len({row.split()[1] for row in rows})!=46:
        raise ValueError('Unexpected integration ownership: duplicate original ID/name')
    if state['names']!={r:'sh-p-'+token+'-'+r for r in ('gw','under','c1','c2')}:
        raise ValueError('Unexpected integration ownership: namespace mapping')
    if state.get('recover_run') is not None and (not isinstance(state['recover_run'],str) or
            not re.fullmatch('participant-[0-9a-f]{12}',state['recover_run']) or state['recover_run']==stage.name):
        raise ValueError('Unexpected explicit source recovery identity')
    return state


def helpers(bundle,project):
    # Accepted access helpers check their own historical/core pins before use.
    transfer=load('participant_transfer_trial',bundle/'native_workspace_transfer.py')
    common=transfer.load_common(bundle);faults=common.load_faults(bundle);base=faults.load_base(bundle)
    raw=base.bundle(bundle)
    if any(digest(raw[k])!=v for k,v in faults.CORE_HASHES.items()):raise ValueError('Accepted access core differs')
    extra=transfer.helpers(bundle);raw.update(extra)
    gate=(bundle/'ssh_gate.py').read_bytes()
    if digest(gate)!=common.GATE_HASH:raise ValueError('Accepted SSH gate differs')
    Parent=transfer.make_pilot_class(base,faults,common,gate,extra)
    mapping=load('participant_mapping',bundle/'participant_rehearsal_plan.py')
    recovery=load('participant_recovery',bundle/'participant_source_recovery.py')
    prior=base.make_policy
    base.make_policy=lambda reset,shell:mapping.policy(prior(reset,shell),project)
    # Finite bounds explicitly selected for this combined fixture only.
    prior_listener=common.listener_args
    common.listener_args=lambda config:[('540s' if arg=='300s' else arg) for arg in prior_listener(config)]
    if faults.WATCHDOG.count('signal.alarm(420)')!=1:raise ValueError('Unexpected accepted daemon deadline')
    faults.WATCHDOG=faults.WATCHDOG.replace('signal.alarm(420)','signal.alarm(540)')
    guard=load('network_guard',bundle/'network_guard.py');raw['network_guard.py']=(bundle/'network_guard.py').read_bytes()
    gateway=load('participant_gateway',bundle/'participant_gateway.py')
    old=load('participant_wg_helpers',bundle/'native_wireguard_trial.py')
    snapshot=load('participant_snapshot',bundle/'run_network_pilot.py')
    network_trial=load('participant_network_helpers',bundle/'native_network_trial.py')
    game=load('participant_game',bundle/'native_game_stack.py')
    for name in ('roster','platform_images','generate'):load(name,bundle/(name+'.py'))
    game.SUBNETS=(mapping.BACKEND,mapping.GAME);game.VOLUMES=dict(mapping.MANAGED_VOLUMES)
    game.DOCKER.extend(['--config',str(bundle/'tools')])
    store=installed_store(base)
    return dict(transfer=transfer,common=common,faults=faults,base=base,raw=raw,Parent=Parent,
                mapping=mapping,guard=guard,gateway=gateway,old=old,snapshot=snapshot,network_trial=network_trial,
                game=game,generate=sys.modules['generate'],store=store,recovery=recovery,write_report=write)


def installed_store(base):
    base.trusted(base.DEPLOY/'storage.py');installed=(base.DEPLOY/'storage.py').read_bytes()
    if digest(installed)!=base.STORAGE_HASH:raise ValueError('Installed bounded store helper differs')
    storage=base.load('storage.py',installed,base.DEPLOY/'storage.py');store=storage.Store.load(base.STATE)
    expected={base.volume(t,r) for t in (1,2) for r in ('source','data')}
    if store.plan['host']!='azure-ws-pilot' or {r['name'] for r in store.plan['volumes']}!=expected \
            or any(r['size_mib']!=64 for r in store.plan['volumes']):raise ValueError('Bounded pilot storage differs')
    return store


def save_access(stage,access):
    value=dict(owned={str(p):n for p,n in access.owned.items()},
        owned_files={str(p):digest(raw) for p,raw in access.owned_files.items()},
        expected=access.expected,rpc_inodes={str(p):n for p,n in access.rpc_inodes.items()},
        ssh_files={str(p):v for p,v in access.ssh_files.items()},private_keys={str(p):v for p,v in access.private_keys.items()},
        accounts=access.accounts,group=access.group,keys_inode=access.keys_inode,
        policy=access.policy,reset_image=access.reset_image,code_installed=access.code_installed)
    write(stage/'access-ownership.json',value)


def access_class(parts,stage,state):
    Parent=parts['Parent'];common=parts['common']
    class Access(Parent):
        def command(self,words,**kw):
            if words and words[0]=='create':save_access(stage,self)
            try:return super().command(words,**kw)
            finally:
                if words and words[0]=='create':save_access(stage,self)
        def own_dir(self,path):
            super().own_dir(path);save_access(stage,self)
        def put(self,path,raw):
            super().put(path,raw);save_access(stage,self)
        def generate_key(self,path):
            try:return super().generate_key(path)
            finally:save_access(stage,self)
        def put_ssh(self,*args,**kw):
            super().put_ssh(*args,**kw);save_access(stage,self)
        def host(self,args,**kw):
            words=list(map(str,args))
            if words[0] in ('/usr/bin/ssh','/usr/bin/sftp'):
                if words[0]=='/usr/bin/ssh' and kw.get('input')=='set -e\nsilverhill reset-source secretbin\nexit\n':
                    kw['timeout']=130
                targets=[v for v in words if v.endswith('@127.0.0.1')]
                if len(targets)!=1:raise ValueError('Unexpected private SSH target')
                team=next(t for t,(user,uid) in common.USERS.items() if targets[0].startswith(user+'@'))
                words=[v.replace('@127.0.0.1','@10.189.0.254').replace('UserKnownHostsFile='+str(self.work/'known_hosts'),
                    'UserKnownHostsFile='+str(self.work/'vpn_known_hosts')) for v in words]
                for option in ('-p','-P'):
                    if option in words:
                        index=words.index(option)+1
                        if words[index]!='22222':raise ValueError('Unexpected SSH/SFTP port')
                        words[index]='2222'
                words=['/usr/sbin/ip','netns','exec',state['names']['c'+str(team)],*words]
            result=super().host(words,**kw)
            if words[0]=='/usr/sbin/groupadd':
                record=common.group_record()
                if record!={'gid':common.GID,'members':[]}:raise ValueError('Created group identity differs')
                self.group=record;save_access(stage,self)
            if words[0]=='/usr/sbin/useradd':
                name=words[-1];record=common.account_record(name)
                if name not in {u for u,uid in common.USERS.values()} or record['gid']!=common.GID \
                        or record['home']!=str(parts['base'].ROOT/'ssh-homes'/name):raise ValueError('Created account differs')
                self.accounts[name]=record;save_access(stage,self)
            return result
    return Access


def hydrate(stage,state,parts):
    Access=access_class(parts,stage,state)
    access=Access(state['token'],stage/'access',parts['raw'],parts['store'])
    path=stage/'access-ownership.json'
    if not path.exists():return access
    trusted(path);value=json.loads(path.read_text())
    for name in ('owned','rpc_inodes','ssh_files','private_keys'):
        setattr(access,name,{Path(p):v for p,v in value[name].items()})
    allowed_roots=(parts['base'].ROOT,parts['base'].CLIENT.parent,parts['base'].RPC,parts['base'].LOCKS,stage)
    for p in (*access.owned,*access.rpc_inodes,*access.ssh_files,*access.private_keys):
        if not p.is_absolute() or not any(p==r or p.is_relative_to(r) for r in (*allowed_roots,parts['common'].KEYS,parts['common'].SUDOERS)):
            raise ValueError('Unexpected access cleanup path')
    access.owned_files={}
    for p,checksum in value['owned_files'].items():
        path=Path(p)
        if not any(path.is_relative_to(r) for r in allowed_roots):raise ValueError('Unexpected code cleanup path')
        if not path.exists():continue
        trusted(path);raw=path.read_bytes()
        if digest(raw)!=checksum:raise ValueError('Owned code/state changed; preserve')
        access.owned_files[path]=raw
    for key in ('accounts','group','keys_inode','policy','reset_image','code_installed','expected'):setattr(access,key,value[key])
    return access


def owned_container(row,state,parts,policy):
    labels=row['Config'].get('Labels') or {};name=row['Name'].lstrip('/')
    if any(row['Id']==v.split()[0] for v in state['originals']):raise ValueError('Original container cannot be removed')
    for team in ('1','2'):
        if name==f'silverhill-team{int(team):03}-secretbin':
            if labels.get(LABEL)!=state['project'] or labels.get('com.docker.compose.project')!=state['project']:
                raise ValueError('Canonical application fixture label differs')
            parts['base'].load('team_access.py',parts['raw']['team_access.py'],parts['base'].ROOT/'team_access.py').validate_container(row,policy['teams'][team]['secretbin'],policy,team,'secretbin')
            return row['Id']
        if name==f'silverhill-team{int(team):03}-workspace':
            if labels.get(LABEL)!=state['project'] or labels.get('com.docker.compose.project')!=state['project']:
                raise ValueError('Canonical workspace fixture label differs')
            parts['base'].load('workspace_shell.py',parts['raw']['workspace_shell.py'],parts['base'].ROOT/'workspace_shell.py').validate(row,policy,team)
            return row['Id']
    return parts['game'].owned(row,'container',state['project'])


def cleanup(stage):
    """Executed after systemd has retired the worker and every owned host child."""
    state=state_at(stage);parts=helpers(stage/'bundle',state['project']);errors=[];access=None
    old=parts['old'];game=parts['game'];net=parts['guard']
    def attempt(label,fn):
        try:return fn()
        except Exception as error:errors.append(label+': '+type(error).__name__+': '+str(error))
    access=attempt('Access ownership',lambda:hydrate(stage,state,parts))
    # Relay and SSH/controller descendants have been stopped by the service's
    # KillMode=control-group before ExecStopPost. Never signal unrelated PIDs.
    def retire_gateway():
        if not (stage/'gateway-runtime.json').exists():return
        config=json.loads((stage/'gateway-runtime.json').read_text())['config']
        if config['namespace']!=state['names']['gw']:raise ValueError('Gateway namespace differs')
        parts['gateway'].Gateway(config,stage).stop()
        deadline=time.monotonic()+3
        while call(['/usr/sbin/ip','-j','link','show',parts['gateway'].HOST_LINK],check=False).returncode==0:
            if time.monotonic()>=deadline:raise ValueError('Gateway veth did not retire')
            time.sleep(.05)
    attempt('Gateway',retire_gateway)
    journal=stage/'namespace-ownership.json'
    if journal.exists():
        for record in reversed(json.loads(journal.read_text())):
            def remove(record=record):
                if record['name'] not in state['names'].values():raise ValueError('Foreign namespace in journal')
                path=Path('/run/netns',record['name'])
                if not path.exists():return
                if path.stat().st_ino!=record['inode'] or call(['/usr/sbin/ip','netns','pids',record['name']]).stdout.strip():
                    raise ValueError('Namespace identity/consumers changed')
                call(['/usr/sbin/ip','netns','delete',record['name']])
            attempt('Namespace',remove)
    policy=access.policy if access is not None else None
    if access is not None and policy is not None:
        def helpers_cleanup():
            broker=parts['base'].load('team_access.py',parts['raw']['team_access.py'],parts['base'].ROOT/'team_access.py')
            for team in ('1','2'):
                broker.remove_reset_helper(policy,policy['teams'][team]['secretbin'],f'silverhill-team{int(team):03}-secretbin')
        attempt('Reset helpers',helpers_cleanup)
    def containers():
        for identity in docker(['ps','-aq','--filter','label='+LABEL+'='+state['project']]).stdout.split():
            row=json.loads(docker(['inspect',identity]).stdout)[0]
            target=owned_container(row,state,parts,policy)
            if row['State'].get('Paused'):docker(['unpause',target])
            docker(['rm','-f',target],timeout=35)
    attempt('Containers',containers)
    def networking():
        if docker(['ps','-aq','--filter','label='+LABEL+'='+state['project']]).stdout.strip():raise ValueError('Owned containers remain')
        names=docker(['network','ls','-q','--filter','label='+LABEL+'='+state['project']]).stdout.split()
        for identity in names:
            row=json.loads(docker(['network','inspect',identity]).stdout)[0]
            game.owned(row,'network',state['project'])
            if row.get('Containers'):raise ValueError('Owned bridge still has consumers')
            if row['Name']==state['project']+'_game' and policy:
                guard_state=net.configuration(policy,row,[])
                parts['network_trial'].remove_rules(net,guard_state)
            docker(['network','rm',identity])
    attempt('Network/rules',networking)
    def volumes():
        for name in docker(['volume','ls','-q','--filter','label='+LABEL+'='+state['project']]).stdout.split():
            row=json.loads(docker(['volume','inspect',name]).stdout)[0];game.owned(row,'volume',state['project'])
            if name not in {state['project']+'_'+v for v in parts['mapping'].MANAGED_VOLUMES}:raise ValueError('Refuse persistent source/data deletion')
            size=parts['mapping'].MANAGED_VOLUMES[name.removeprefix(state['project']+'_')]
            if row['Driver']!='local' or row.get('Options')!={'type':'tmpfs','device':'tmpfs','o':f'size={size}m,mode=1777,nosuid,nodev'}:
                raise ValueError('Platform RAM volume identity/options changed')
            docker(['volume','rm',name])
    attempt('Platform RAM volumes',volumes)
    if access is not None:
        original={v.split()[0] for v in state['originals']}
        attempt('Temporary access',lambda:access.cleanup(original))
        errors.extend(access.report['cleanup_errors'])
    def modules():
        current=parts['snapshot'].module_state()
        if not state['bridge']['loaded'] and current['loaded']:
            if current['bridge_settings']!=state['bridge']['bridge_settings']:raise ValueError('Other bridge flags differ; retain module')
            if any(v!='0' for v in current['settings'].values()):raise ValueError('Global bridge flags changed; retain module')
            call(['/usr/sbin/rmmod','br_netfilter'])
        old.retire_modules(dict(module_plan=state['module_plan'],before_modules=state['modules']))
    attempt('Modules',modules)
    def final():
        if game.inventory()!=state['originals'] or old.images()!=state['images']:raise ValueError('Original containers/images differ')
        if docker(['ps','-q']).stdout.strip():raise ValueError('Running container remains')
        if parts['snapshot'].module_state()!=state['bridge'] or parts['snapshot'].firewall_snapshot()!=state['firewall']:
            raise ValueError('Original filtering/module state differs')
        if call(['/usr/sbin/ip','netns','list']).stdout!=state['host_namespaces']:raise ValueError('Named namespace state differs')
        if host_links()!=[tuple(v) for v in state['host_links']] or call(['/usr/sbin/ip','-j','route','show','table','all']).stdout!=state['host_routes']:
            raise ValueError('Host interface/route state differs')
        if call(['ss','-H','-lun','sport = :51820']).stdout.strip():raise ValueError('Unexpected host VPN listener')
        if old.kernel_modules()&set(state['module_plan'])!=set(state['modules'])&set(state['module_plan']):raise ValueError('WireGuard dependency state differs')
        parts['store'].verify()
    attempt('Final state',final)
    if not errors:
        def keys_cleanup():
            journal=stage/'key-files.json'
            if not journal.exists():return
            trusted(journal)
            for name,checksum in json.loads(journal.read_text()).items():
                if name not in ('server.wg.conf','c1.wg.conf','c2.wg.conf'):raise ValueError('Unexpected private key path')
                path=stage/name
                if path.exists():
                    trusted(path);info=path.lstat()
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or digest(path.read_bytes())!=checksum:
                        raise ValueError('Private key changed; preserve')
                    path.unlink()
        attempt('VPN keys',keys_cleanup)
    result=dict(status='cleaned-native-participant-stack' if not errors else 'failed-cleanup',cleanup_errors=errors,
        original_inventory_preserved=not errors,original_images_preserved=not errors,zero_running_containers=not errors,
        original_network_state_restored=not errors,private_keys_retired=not errors,storage_retained=True,
        temporary_access_removed=bool(access and access.report.get('temporary_configuration_removed')))
    write(stage/'cleanup-report.json',result);return result


def start_vpn(stage,state,parts):
    old=parts['old'];records=[];keys={};names=state['names']
    call(['/usr/sbin/modprobe','wireguard'])
    def ip(role,*args):return call(['/usr/sbin/ip','-n',names[role],*args])
    def address(role,link,value):ip(role,'addr','add',value,'dev',link)
    for role in ('under','c1','c2'):
        call(['/usr/sbin/ip','netns','add',names[role]])
        records.append(dict(name=names[role],inode=Path('/run/netns',names[role]).stat().st_ino));write(stage/'namespace-ownership.json',records)
        ip(role,'link','set','lo','up')
    ip('under','link','add','underbr','type','bridge');address('under','underbr','192.0.2.1/24');ip('under','link','set','underbr','up')
    for team in (1,2):
        old.ns(names['under'],'/usr/sbin/ip','link','add','u'+str(team),'type','veth','peer','name','under','netns',names['c'+str(team)])
        ip('under','link','set','u'+str(team),'master','underbr');ip('under','link','set','u'+str(team),'up')
        ip('c'+str(team),'link','set','under','up');address('c'+str(team),'under',f'192.0.2.{team+10}/24')
    private={r:old.call(['wg','genkey']).stdout.strip() for r in ('gw','c1','c2')}
    public={r:old.call(['wg','pubkey'],input=k+'\n').stdout.strip() for r,k in private.items()}
    def key(name,text):
        keys[name]=digest(text.encode());write(stage/'key-files.json',keys)
        fd=os.open(stage/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as out:out.write(text)
        return stage/name
    text='[Interface]\nPrivateKey = '+private['gw']+'\nListenPort = 51820\n'
    for team in (1,2):text+=f'\n[Peer]\nPublicKey = {public["c"+str(team)]}\nAllowedIPs = 10.79.{team}.1/32\n'
    key('server.wg.conf',text)
    policy=json.loads((stage/'access-ownership.json').read_text())['policy']
    guard=parts['guard'].Guard.load(parts['base'].ROOT/'network-state.json')
    config=parts['gateway'].layout(policy,parts['mapping'].GAME,names['gw'])
    parts['gateway'].Gateway(config,stage).start(policy,guard,transport_namespace=names['under'])
    for team in (1,2):
        role='c'+str(team)
        path=key(role+'.wg.conf','[Interface]\nPrivateKey = '+private[role]+'\n\n[Peer]\nPublicKey = '+public['gw']+'\nEndpoint = 192.0.2.1:51820\nAllowedIPs = 10.189.0.0/16\n')
        ip(role,'link','add','wg0','type','wireguard');old.ns(names[role],'wg','setconf','wg0',path)
        address(role,'wg0',f'10.79.{team}.1/32');ip(role,'link','set','wg0','mtu','1380');ip(role,'link','set','wg0','up')
        ip(role,'route','add',parts['mapping'].GAME,'dev','wg0')
    private.clear()
    path=stage/'relay.sock'
    for index,words in enumerate((['/usr/bin/python3','-I','-B',stage/'bundle/access_relay.py','host','--unix-path',path],
            ['/usr/sbin/ip','netns','exec',names['gw'],'/usr/bin/python3','-I','-B',stage/'bundle/access_relay.py','vpn','--unix-path',path,'--address','10.189.0.254','--port','2222'])):
        with (stage/f'relay{index}.stderr').open('w') as out:
            child=subprocess.Popen(list(map(str,words)),stdout=subprocess.PIPE,stderr=out,text=True,env=ENV)
        import select
        if not select.select([child.stdout],[],[],4)[0] or child.stdout.readline()!='RELAY_READY\n':raise ValueError('Actual relay did not start')


def participant_request(state,team,code,body=None):
    return call(['/usr/sbin/ip','netns','exec',state['names']['c'+str(team)],'/usr/bin/python3','-I','-B','-c',code],
                timeout=12,input=body).stdout


def workspace_action(access,team,action,last):
    if team not in (1,2) or action not in ('start','stop','status','restart','reset-source'):
        raise ValueError('Unexpected workspace control')
    delay=last.get(team,0)+1.1-time.monotonic()
    if delay>0:time.sleep(delay)
    # The installed client crosses only the team's mounted control socket.
    # set -e propagates an actual control failure through the SSH exit status.
    try:return access.ssh(team,body='set -e\nsilverhill '+action+' secretbin\nexit\n').stdout
    finally:last[team]=time.monotonic()


def verify_platform_images(game,bundle):
    metadata=json.loads((bundle/'platform-images.json').read_text())
    for role,identity in game.IMAGES.items():
        row=json.loads(docker(['image','inspect',identity]).stdout)[0]
        if row['Id']!=identity or row['Architecture']!='arm64' or row['Os']!='linux' \
                or row['RootFS']['Layers']!=metadata['roles'][role]['rootfs_diff_ids']:
            raise ValueError('Imported native platform content differs: '+role)


def host_admin_file_limit():
    import resource
    soft,hard=resource.getrlimit(resource.RLIMIT_FSIZE)
    if soft!=resource.RLIM_INFINITY or hard!=resource.RLIM_INFINITY:
        raise ValueError('Host account-management helpers must not inherit a file-size cap')
    return 'unlimited-for-trusted-host-administration'


def create_private_networks(parts,state):
    mapping=parts['mapping'];project=state['project']
    for role,subnet,gateway,bridge in (
            ('backend',mapping.BACKEND,'10.190.0.1','sh-b'+state['token'][:10]),
            ('game',mapping.GAME,'10.189.0.1','sh-p'+state['token'][:10])):
        labels=[LABEL+'='+project,'com.docker.compose.project='+project,'com.docker.compose.network='+role]
        if role=='game':labels.append('silverhill.kind=guarded-game')
        args=['network','create','--internal','--subnet',subnet,'--gateway',gateway,
              '--opt','com.docker.network.bridge.name='+bridge]
        for label in labels:args+=['--label',label]
        docker([*args,project+'_'+role])
        row=json.loads(docker(['network','inspect',project+'_'+role]).stdout)[0]
        if row['Name']!=project+'_'+role or row['Driver']!='bridge' or row['Internal'] is not True \
                or row.get('EnableIPv6') or row.get('Containers') \
                or len(row['IPAM']['Config'])!=1 or row['IPAM']['Config'][0].get('Subnet')!=subnet \
                or row['IPAM']['Config'][0].get('Gateway')!=gateway \
                or row['IPAM']['Config'][0].get('IPRange') or row['IPAM']['Config'][0].get('AuxiliaryAddresses') \
                or row['Options'].get('com.docker.network.bridge.name')!=bridge \
                or row['Labels'].get(LABEL)!=project:raise ValueError('New private network identity differs: '+role)
    return row


def guard_checkpoint(guard,policy,stage,report,label):
    try:guard.verify(policy)
    except Exception:
        try:
            path=stage/'guard-hooks-before-cleanup.json'
            write(path,dict(checkpoint=label,parents=guard.hook_diagnostics()))
            report['network_guard_diagnostic']=str(path)
        except Exception as error:report['network_guard_diagnostic_error']=str(error)
        raise
    report.setdefault('network_guard_checkpoints',[]).append(label)


def install_participant_theme(stage,project,configuration):
    """Copy only the package's pinned static UI; do not change images or access."""
    theme=load('native_participant_theme',stage/'bundle/participant_theme.py')
    return theme.apply(configuration,stage/project/'config')


def bundle_member_name(name):
    if not isinstance(name,str) or not re.fullmatch(r'(?:challenge/|templates/|participant_ui/)?[a-zA-Z0-9_.-]+',name) \
            or name.rsplit('/',1)[-1] in ('.','..'):
        raise ValueError('Unsafe bundle path')
    return name


def prepare_runtime(stage,state,parts,report,*,fixture_seconds=540,participant_theme=False):
    if fixture_seconds not in (540,1500):raise ValueError('Unreviewed fixture lifetime')
    base=parts['base'];game=parts['game']
    report['host_admin_file_limit']=host_admin_file_limit()
    if game.inventory()!=state['originals'] or parts['old'].images()!=state['images'] \
            or docker(['ps','-q']).stdout.strip():raise ValueError('Inventory changed after preflight')
    if parts['snapshot'].module_state()!=state['bridge'] or parts['snapshot'].firewall_snapshot()!=state['firewall']:
        raise ValueError('Host network state changed after preflight')
    parts['store'].verify();parts['store'].no_containers()
    Access=access_class(parts,stage,state);work=stage/'access';work.mkdir(mode=0o700)
    access=Access(state['token'],work,parts['raw'],parts['store']);access.reset_image=parts['faults'].RESET_IMAGE
    access.install();save_access(stage,access)
    if state.get('recover_run'):
        parts['recovery'].recover(access,parts,stage,ROOT/state['recover_run'],report,trusted,save_access)
        message='known source edits from the failed rehearsal backed up and restored; application data not mounted'
        report['checks'].append(message);write(stage/'worker-report.json',report);print('PASS: '+message,flush=True)
    raw=None
    for team in (1,2):
        found=access.one_shot(access.create('seed',team),binary=True);save_access(stage,access)
        if digest(found)!=base.SOURCE_HASH or raw is not None and found!=raw:raise ValueError('Existing starter differs; preserve edits')
        raw=found
    access.put(base.ROOT/'releases/secretbin/server.py',raw)
    row=create_private_networks(parts,state)
    guard_state=parts['guard'].configuration(access.policy,row,[]);guard_state.update(phase='installing',prepare_owned_bridge=True)
    access.put(base.ROOT/'network-state.json',(json.dumps(guard_state)+'\n').encode())
    guard=parts['guard'].Guard(guard_state);guard.prepare(access.policy);guard.install(access.policy)
    guard_state['phase']='ready';new=(json.dumps(guard_state,indent=2)+'\n').encode()
    (base.ROOT/'network-state.json').write_bytes(new);access.owned_files[base.ROOT/'network-state.json']=new;save_access(stage,access)
    access.start_daemon();save_access(stage,access)
    public_key_dir=parts['common'].create_public_keys_directory
    def keys(path):
        inode=public_key_dir(path);access.keys_inode=inode;save_access(stage,access);return inode
    parts['common'].create_public_keys_directory=keys
    access.install_ssh();save_access(stage,access)
    key=(work/'host_key.pub').read_text().split()
    access.put_ssh(work/'vpn_known_hosts',f'[10.189.0.254]:2222 {key[0]} {key[1]}\n'.encode(),0o600,True)
    prepared=json.loads((stage/state['project']/'compose.yaml').read_text())
    _,workspace=access.shell.prepare(access.policy,parts['mapping'].WORKSPACE)
    config=parts['mapping'].compose(prepared,access.policy,workspace,state['project'],LABEL)
    if participant_theme:
        config=install_participant_theme(stage,state['project'],config)
        report['participant_theme']='terminal-silver'
    if fixture_seconds!=540:
        for team in (1,2):config['services'][f'workspace{team}']['command'][-1]=f'import time;time.sleep({fixture_seconds})'
    write(stage/state['project']/'compose.yaml',config)
    engine=game.Pilot(stage,state['project'],config)
    # Keep the platform RAM filesystems mounted across the one-shot init
    # container's exit. Persistent team storage is external and never held
    # or removed by this keeper.
    mounts=[]
    for name,spec in config['volumes'].items():
        if name not in parts['mapping'].MANAGED_VOLUMES:continue
        volume=state['project']+'_'+name
        docker(['volume','create','--label',LABEL+'='+state['project'],
            '--label','com.docker.compose.project='+state['project'],
            '--label','com.docker.compose.volume='+name,'--driver','local',
            '--opt','type=tmpfs','--opt','device=tmpfs','--opt','o='+spec['driver_opts']['o'],volume])
        mounts+=['--mount',f'type=volume,src={volume},dst=/hold/{name}']
    docker(['run','-d','--name',state['project']+'-keeper','--label',LABEL+'='+state['project'],
        '--pull','never','--runtime','runsc','--network','none','--user','1000:1000','--read-only',
        '--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','128m','--cpus','.1',
        '--pids-limit','64','--restart','no','--log-opt','max-size=1m','--log-opt','max-file=1',*mounts,
        base.APP,'python','-I','-B','-c',f'import time;time.sleep({fixture_seconds})'])
    engine.compose('create','team1','team2','workspace1','workspace2',timeout=70)
    engine.compose('up','-d','--no-deps','workspace1','workspace2',timeout=40)
    for team in ('1','2'):
        app=access.info(f'silverhill-team{int(team):03}-secretbin')
        access.broker.validate_container(app,access.policy['teams'][team]['secretbin'],access.policy,team,'secretbin')
        access.shell.validate(access.info(f'silverhill-team{int(team):03}-workspace'),access.policy,team)
    guard_checkpoint(guard,access.policy,stage,report,'after application/workspace setup')
    return access,engine,raw,guard


def worker(stage):
    state=state_at(stage);parts=helpers(stage/'bundle',state['project']);base=parts['base'];game=parts['game']
    report=dict(status='failed',checks=[],failures=[],scope='organizer two-peer combined VPN/SSH/SFTP and diagnostic scored game',
        participant_solve_tested=False,external_participant_device_tested=False,public_ports_opened=False,storage_retained=True)
    def passed(message):report['checks'].append(message);write(stage/'worker-report.json',report);print('PASS: '+message,flush=True)
    def sample():
        names=docker(['ps','--filter','label='+LABEL+'='+state['project'],'--format','{{.Names}}']).stdout.split()
        if names:
            report.setdefault('resource_samples_not_peaks',[]).append(docker(['stats','--no-stream',
                '--format','{{.Name}} {{.MemUsage}} {{.CPUPerc}} {{.PIDs}}',*names]).stdout.strip().splitlines())
    def interrupted(signum,frame):raise InterruptedError('Combined participant worker deadline/interruption')
    for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):signal.signal(sig,interrupted)
    try:
        access,engine,raw,guard=prepare_runtime(stage,state,parts,report)
        start_vpn(stage,state,parts)
        last_control={}
        def control(team,action):
            return workspace_action(access,team,action,last_control)
        for team in (1,2):
            output=access.ssh(team,body='id -u\npwd\ntest -f secretbin/server.py && echo COMMON_FILE_OK\nexit\n').stdout
            if '1000' not in output or '/workspace/challenges' not in output or 'COMMON_FILE_OK' not in output:raise ValueError('VPN common shell differs')
            if json.loads(control(team,'status'))['running']:raise ValueError('Application did not begin stopped')
            access.sftp(team,['get secretbin/server.py '+str(work/f'download{team}.py')])
            if (work/f'download{team}.py').read_bytes()!=raw:raise ValueError('VPN source download differs')
        refused=access.ssh(2,key_team=1,allowed=False)
        if 'Permission denied' not in refused.stderr:raise ValueError('Wrong-team key did not fail authentication')
        passed('both encrypted peers authenticate into their own common SSH/SFTP workspace; wrong-team key rejected and applications begin stopped')
        edited=raw+b'\n# combined participant edit\n';(work/'edited.py').write_bytes(edited)
        access.sftp(1,['put '+str(work/'edited.py')+' secretbin/upload.py','rename secretbin/upload.py secretbin/server.py'])
        for team in (1,2):control(team,'start')
        records={t:dict(username='combined_'+state['token'],password=secrets.token_hex(16),marker='combined-team'+str(t)) for t in (1,2)}
        for team in (1,2):access.api(f'silverhill-team{team:03}-secretbin',records[team],'seed')
        if access.source_hash('silverhill-team001-secretbin','/workspace/server.py')!=digest(edited) \
                or access.source_hash('silverhill-team002-secretbin','/workspace/server.py')!=digest(raw):raise ValueError('VPN edit escaped matching service')
        access.wait_cooldown(1);control(1,'stop')
        access.sftp(1,['get secretbin/server.py '+str(work/'stopped.py')])
        access.wait_cooldown(1);control(1,'start');access.api('silverhill-team001-secretbin',records[1],'read')
        passed('VPN source upload changes only the matching application; stopped-app SFTP remains usable and explicit start retains source/data')
        engine.compose('up','-d','--wait','db',timeout=70)
        guard_checkpoint(guard,access.policy,stage,report,'after database startup')
        engine.compose('run','--rm','-T','init',timeout=80)
        guard_checkpoint(guard,access.policy,stage,report,'after database initialization')
        engine.compose('up','-d','--wait','web','participant-web',timeout=70)
        guard_checkpoint(guard,access.policy,stage,report,'after participant web startup')
        # All participant HTTP/submission observations execute through real peers.
        def http(path,team=1):
            if path not in ('/health','/competition/scoreboard.json','/competition/teams.json','/admin/'):
                raise ValueError('Unexpected participant request')
            code="import urllib.request,urllib.error,json;c=urllib.request.build_opener(urllib.request.ProxyHandler({}));url="+repr('http://10.189.0.11:8080'+path)+"\ntry:\n r=c.open(url,timeout=3);raw=r.read(131073);assert len(raw)<=131072;print(json.dumps({'status':r.status,'body':raw.decode()}))\nexcept urllib.error.HTTPError as e:print(json.dumps({'status':e.code}))"
            return json.loads(participant_request(state,team,code))
        if http('/admin/')['status']!=403:raise ValueError('Participant HTTP exposed organizer route')
        def board():
            result=http('/competition/scoreboard.json')
            if result['status']!=200:raise ValueError('Participant scoreboard unavailable')
            return json.loads(result['body'])
        report['scoreboard_before']=board()
        engine.web("import django;django.setup();from datetime import timedelta;from django.utils import timezone;from ctf_gameserver.web.scoring.models import GameControl,CheckerTask;c=GameControl.get_instance();assert c.current_tick==-1 and not CheckerTask.objects.exists() and c.start is None;c.start=timezone.now()+timedelta(seconds=5);c.end=c.start+timedelta(seconds=240);c.valid_ticks=5;c.cancel_checks=False;c.save()")
        engine.compose('up','-d','--wait','controller','submission','checker',timeout=65)
        guard_checkpoint(guard,access.policy,stage,report,'after controller/checker/submission startup')
        engine.wait(lambda s:{r['task__team__net_number'] for r in s['checks'] if r['task__tick']==0 and r['status']==0}=={1,2},85)
        passed('actual controller and checker place real flags into the same two participant-edited applications; both teams pass and organizer HTTP is blocked')
        sample()
        params=json.loads(engine.web("import django,json;django.setup();from ctf_gameserver.web.scoring.models import *;c=GameControl.get_instance();f=Flag.objects.get(task__team__net_number=2,task__tick=0);print(json.dumps(dict(start=c.start.isoformat(),duration=c.tick_duration,valid=c.valid_ticks,tick=f.task.tick,flag_id=f.pk,public_id=f.flagid,team=2,prefix=c.flag_prefix)))"))
        signer="import os,base64,json,datetime;from ctf_gameserver.lib.flag import generate;p=json.loads("+repr(json.dumps(params))+");expiry=datetime.datetime.fromisoformat(p['start'])+datetime.timedelta(seconds=(p['valid']+p['tick'])*p['duration']);print(generate(expiry,p['flag_id'],p['team'],base64.b64decode(os.environ['CTF_FLAGSECRET']),p['prefix']))"
        flag=engine.compose('exec','-T','submission','python','-I','-B','-c',signer).strip()
        sender=r"""import socket,sys,json
p=sys.stdin.buffer.read().strip()
with socket.create_connection(('10.189.0.10',6666),3) as s:
 s.settimeout(3)
 def read(marker):
  out=bytearray()
  while not out.endswith(marker):
   chunk=s.recv(1)
   if not chunk:raise EOFError('Submission closed')
   out.extend(chunk)
   if len(out)>4096:raise ValueError('Submission response limit')
  return bytes(out)
 read(b'\n\n');s.sendall(p+b'\n');reply=read(b'\n')
 print(json.dumps({'code':reply[len(p)+1:].split(b' ',1)[0].strip().decode()}))
"""
        submitted=json.loads(participant_request(state,1,sender,flag+'\n'))
        if submitted!={'code':'OK'}:raise ValueError('Real peer diagnostic submission was not accepted')
        report['submission_code']='OK'
        engine.wait(lambda s:s['captures']==1 and any(r['team__net_number']==1 and r['attack']>0 for r in s['scores']),85)
        report['scoreboard_after']=board()
        if not any(row['name']=='Rehearsal01' and row['offense']>0 for row in report['scoreboard_after']['teams']):raise ValueError('VPN public scoreboard did not show offense increase')
        engine.wait(lambda s:s['tick']>=1,75)
        published=json.loads(http('/competition/teams.json')['body'])
        if params['public_id'] not in [v for values in published['flag_ids']['SecretBin']['2'].values() for v in values]:raise ValueError('VPN feed did not publish real opponent flag ID')
        passed('diagnostic engine flag submitted through team1 encrypted identity is accepted; the real participant scoreboard and opponent flag-ID feed reflect it')
        patched=stage/'bundle/challenge/patched_server.py'
        access.sftp(2,['put '+str(patched)+' secretbin/patch.py','rename secretbin/patch.py secretbin/server.py'])
        guard_checkpoint(guard,access.policy,stage,report,'before patched application restart')
        access.wait_cooldown(2);control(2,'restart');tick=engine.snapshot()['tick']
        report['patch_tick']=tick
        engine.wait(lambda s:{r['task__team__net_number'] for r in s['checks'] if r['task__tick']>tick and r['status']==0}=={1,2},90)
        passed('defensive source patch uploaded over encrypted SFTP and restarted through SSH retains later legitimate and historical flag checks')
        sample()
        engine.compose('stop','--timeout','5','checker','controller',timeout=25)
        for team in (1,2):
            access.wait_cooldown(team);control(team,'reset-source')
            access.sftp(team,['get secretbin/server.py '+str(work/f'reset{team}.py')])
            if (work/f'reset{team}.py').read_bytes()!=raw:raise ValueError('Source reset did not restore starter')
            access.api(f'silverhill-team{team:03}-secretbin',records[team],'read')
        parts['store'].verify();parts['guard'].Guard.load(base.ROOT/'network-state.json').verify(access.policy)
        passed('both brokered source resets through the encrypted path restore starter code while retaining both teams application data and bounded storage')
        report.update(status='passed-native-participant-stack',actual_ssh_tested=True,actual_sftp_tested=True,
            actual_platform_tested=True,production_network_guard_tested=True,ssh_vpn_game_tested=True)
    except BaseException as error:
        report['status']='failed';report['failures'].append(type(error).__name__+': '+str(error))
        if isinstance(error,subprocess.CalledProcessError):report['operation_stderr']=(error.stderr or '')[-4000:]
        try:
            path=base.ROOT/'network-state.json'
            if path.exists():
                guard=parts['guard'].Guard.load(path)
                diagnostic=stage/'guard-hooks-on-failure.json'
                write(diagnostic,guard.hook_diagnostics());report['network_guard_failure_snapshot']=str(diagnostic)
        except Exception as diagnostic_error:report['network_guard_snapshot_error']=str(diagnostic_error)
    finally:
        write(stage/'worker-report.json',report)
    return report['status']!='passed-native-participant-stack'


def service_command(stage):
    state=state_at(stage)
    return ['/usr/bin/systemd-run','--unit='+state['unit'],'--wait','--pipe',
        '--property=Type=exec','--property=RuntimeMaxSec=480s','--property=TimeoutStopSec=180s',
        '--property=KillMode=control-group','--property=UMask=0077','--property=MemoryMax=512M','--property=TasksMax=256',
        # This trusted unit runs useradd/userdel and SSH host accounting. A
        # process-wide file cap can kill sparse UID-indexed database writes.
        # Team disks/cgroups and Docker log rotation retain their own bounds.
        '--property=LimitCORE=0','--property=LimitFSIZE=infinity',
        '--property=ExecStopPost=/usr/bin/python3 -I -B '+str(stage/'bundle/native_participant_stack.py')+' --cleanup-stage '+str(stage),
        '/usr/bin/python3','-I','-B',str(stage/'bundle/native_participant_stack.py'),'--worker-stage',str(stage)]


def launch_service(stage):
    # Validate the saved producer output before calling systemd. If that boundary
    # fails, preserve an explicit report instead of printing a nonexistent path.
    try:command=service_command(stage)
    except Exception as error:
        write(stage/'report.json',dict(status='failed-before-worker',checks=[],
            failures=[type(error).__name__+': '+str(error)],worker_started=False,
            service_launch_attempted=False,containers_started=False,network_changes_started=False))
        raise
    return subprocess.run(command,capture_output=True,text=True,timeout=900,env=ENV)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-host')
    parser.add_argument('--bundle',type=Path);parser.add_argument('--manifest-sha');parser.add_argument('--apply',action='store_true')
    parser.add_argument('--recover-own-sources',help='Explicit failed-run identity; only exact known source edits are backed up/restored')
    parser.add_argument('--worker-stage',type=Path);parser.add_argument('--cleanup-stage',type=Path);args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root required')
    if args.worker_stage:return worker(args.worker_stage)
    if args.cleanup_stage:return bool(cleanup(args.cleanup_stage)['cleanup_errors'])
    if args.expected_host!='hack0n2025-vm' or socket.gethostname()!=args.expected_host or platform.machine() not in ('arm64','aarch64'):
        raise ValueError('Require the reviewed ARM host')
    manifest=(args.bundle/'bundle-lock.json').read_bytes()
    if digest(manifest)!=args.manifest_sha:raise ValueError('Combined bundle lock differs')
    values=json.loads(manifest);files={}
    for name,checksum in values.items():
        bundle_member_name(name)
        path=args.bundle/name;info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>128*1024:raise ValueError('Unsafe bundle member')
        raw=path.read_bytes()
        if digest(raw)!=checksum:raise ValueError('Bundle member differs: '+name)
        files[name]=raw
    trusted(ROOT);token=secrets.token_hex(6);stage=ROOT/('participant-'+token);stage.mkdir(mode=0o700)
    bundle=stage/'bundle';bundle.mkdir(mode=0o700)
    for name,raw in files.items():
        path=bundle/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        path.chmod(0o755 if name=='challenge/checker.py' else 0o644)
    project='silverhill-rehearsal-native-'+token;parts=helpers(bundle,project);game=parts['game'];base=parts['base']
    game.trusted(COMPOSE);game.verify_compose(COMPOSE.read_bytes())
    plugin=bundle/'tools/cli-plugins/docker-compose';plugin.parent.mkdir(parents=True);plugin.write_bytes(COMPOSE.read_bytes());plugin.chmod(0o755)
    if game.docker(['compose','version','--short']).stdout.strip()!='2.40.3':raise ValueError('Exact previously accepted Compose tool unavailable')
    lock,originals=game.preflight();verify_platform_images(game,bundle)
    parts['store'].verify();parts['store'].no_containers();parts['common'].preflight(base)
    for path in (base.ROOT,base.CLIENT,base.RPC,base.LOCKS):
        if path.exists() or path.is_symlink():raise ValueError('Existing SilverHill paths; preserve')
    for team in (1,2):
        for suffix in ('secretbin','workspace','secretbin-reset-helper'):
            if docker(['inspect',f'silverhill-team{team:03}-'+suffix],check=False).returncode==0:
                raise ValueError('Existing canonical pilot container; preserve')
    for image in (base.APP,parts['mapping'].WORKSPACE,parts['faults'].RESET_IMAGE):
        row=json.loads(docker(['image','inspect',image]).stdout)[0]
        if row['Id']!=image or row['Architecture']!='arm64' or row['Os']!='linux':raise ValueError('Native pilot image differs')
    base.verify_reset(json.loads(docker(['image','inspect',parts['faults'].RESET_IMAGE]).stdout)[0],
        json.loads(docker(['image','inspect',base.APP]).stdout)[0],parts['faults'].RESET_IMAGE_ATTEMPT)
    runtime=base.load('workspace_runtime.py',parts['raw']['workspace_runtime.py'],bundle/'workspace_runtime.py');runtime.verify()
    if call(['/usr/sbin/ip','netns','list']).stdout.strip():raise ValueError('Existing named namespaces; review')
    if call(['ss','-H','-lun','sport = :51820']).stdout.strip():raise ValueError('Existing public VPN port')
    if args.recover_own_sources:
        if not re.fullmatch('participant-[0-9a-f]{12}',args.recover_own_sources):raise ValueError('Invalid explicit recovery run')
        parts['recovery'].validate_prior(ROOT/args.recover_own_sources,trusted)
    modules=parts['old'].module_plan()
    print('Preflight passed: accepted native images/storage/access, exact Compose tool, 46 stopped originals and private subnets.',flush=True)
    if not args.apply:return 0
    with contextlib.redirect_stdout(io.StringIO()):parts['generate'].generate(stage/project,2,game.PORT,lock)
    work=stage/project;config=game.configure(json.loads((work/'compose.yaml').read_text()),project,bundle);write(work/'compose.yaml',config)
    path=work/'config/manifest.json';value=json.loads(path.read_text());value['tick_seconds']=60;write(path,value);path.chmod(0o644)
    path=work/'config/initialize.py';path.write_text(path.read_text().replace("slug='practice-store'","slug='secretbin'").replace("'name': 'Practice Store'","'name': 'SecretBin'").replace("'margin': 30","'margin': 10"))
    state=dict(token=token,project=project,unit='silverhill-participant-'+token,originals=originals,images=parts['old'].images(),
        modules=sorted(parts['old'].kernel_modules()),module_plan=modules,bridge=parts['snapshot'].module_state(),
        firewall=parts['snapshot'].firewall_snapshot(),host_namespaces=call(['/usr/sbin/ip','netns','list']).stdout,
        host_links=host_links(),host_routes=call(['/usr/sbin/ip','-j','route','show','table','all']).stdout,
        names={r:'sh-p-'+token+'-'+r for r in ('gw','under','c1','c2')},recover_run=args.recover_own_sources)
    write(stage/'state.json',state);print('Private report: '+str(stage/'report.json'),flush=True)
    result=launch_service(stage)
    report=json.loads((stage/'worker-report.json').read_text()) if (stage/'worker-report.json').exists() else dict(status='failed',checks=[],failures=['Worker produced no final report'])
    final=json.loads((stage/'cleanup-report.json').read_text()) if (stage/'cleanup-report.json').exists() else dict(cleanup_errors=['Missing independent cleanup report'])
    report.update({k:v for k,v in final.items() if k!='status'})
    if result.returncode or report['cleanup_errors']:report['status']='failed-cleanup' if report['cleanup_errors'] else 'failed'
    write(stage/'service-diagnostic.json',dict(stderr=result.stderr[-4000:]));write(stage/'report.json',report)
    public={k:v for k,v in report.items() if k not in ('operation_stderr','scoreboard_before','scoreboard_after')}
    print(json.dumps(public,indent=2));print('Report: '+str(stage/'report.json'))
    return report['status']!='passed-native-participant-stack'


if __name__=='__main__':
    os.umask(0o077);sys.dont_write_bytecode=True
    try:raise SystemExit(main())
    except Exception as error:
        print('STOPPED: '+type(error).__name__+': '+str(error),file=sys.stderr);raise SystemExit(1)
