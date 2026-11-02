#!/usr/bin/python3
"""One real reboot joining bounded storage, automatic bridge preparation and DNS checks."""
import hashlib
import json
import os
import socket
import sys
from pathlib import Path

import run_reboot_pilot as base
import run_network_pilot as network_lab
import network_guard as net

PREFIX='silverhill-guarded-reboot-20261102-1'
BRIDGE='sh-gboot1'
base.ROOT=Path('/opt')/PREFIX;base.STATE=Path('/var/lib')/PREFIX
base.HOST='guardboot-20261102-1';base.DISK=Path(str(base.storage.BASE/base.HOST))
base.NETWORK='silverhill-guardboot-game';base.IP_PREFIX='10.184';base.SUBNET='10.184.0.0/16'
base.UNIT='silverhill-guarded-reboot.service';base.GUARD='silverhill-guarded-deadline'
base.UNITS=[base.UNIT,base.GUARD+'.service',base.GUARD+'.timer']
old_fixture=base.fixture


def fixture():
    policy,compose,plan=old_fixture()
    policy.update(network_guard_required=True,network_state=str(base.ROOT/'network-state.json'))
    compose['name']='silverhill-guarded-reboot'
    for spec in compose['services'].values():spec['dns']=['127.0.0.1']
    return policy,compose,plan


def publish(report,suffix):
    import pwd
    owner=pwd.getpwnam('ubuntu');payload=json.dumps(report,indent=2)+'\n'
    path=Path(owner.pw_dir)/(PREFIX+'-'+suffix+'.json')
    base.save(path,payload);os.chown(path,owner.pw_uid,owner.pw_gid)
    print('SILVERHILL_REPORT_BEGIN\n'+payload+'SILVERHILL_REPORT_END\nSILVERHILL_REPORT_SHA256='+
          hashlib.sha256(payload.encode()).hexdigest(),flush=True)


class Hooks:
    network_options=['--label','silverhill.kind=guarded-game','--opt','com.docker.network.bridge.name='+BRIDGE]

    def after_network(self,private,report):
        state=network_lab.module_state()
        state['bridge_settings']={key:value for key,value in state['bridge_settings'].items()
                                  if not key.startswith(BRIDGE+'/')}
        if state['loaded']:raise ValueError('Fixture requires initially unloaded bridge filtering; preserve existing setup')
        private['module_before']=state
        report['initial_boot_id']=private['initial_boot_id'];report['mode']='guarded-host-reboot'
        for name in ['network_guard.py','dns_probe.py']:
            base.save(base.ROOT/name,(base.HERE/name).read_text(),0o755)
        base.save(base.ROOT/'network-spec.json',json.dumps({'checker_sources':[],'prepare_owned_bridge':True}))
        base.storage.command(['/usr/bin/python3','-I',base.ROOT/'network_guard.py','install','--project',base.ROOT],timeout=45)
        report['checks'].append('explicit owned-bridge preparation installs firewall before initial application startup')

    def verify(self,private,report):
        policy=json.loads((base.ROOT/'access-policy.json').read_text())
        guard=net.Guard.load(base.ROOT/'network-state.json');guard.verify(policy)
        result=json.loads((base.ROOT/'startup-result.json').read_text())
        preparation=result.get('network_preparation') or {}
        if result.get('network_guard_verified') is not True or preparation.get('boot_id')!=base.boot_id() \
                or preparation.get('module_loaded_by_startup') is not True:
            raise ValueError('This boot did not automatically prepare and verify protected networking')
        private['boot_network_preparation']=preparation
        report['boot_network_preparation']=preparation
        report['checks'].append('real new boot automatically loads bridge support and verifies firewall before app startup')
        for team,other in [(1,2),(2,3)]:
            code=f"import urllib.request; print(urllib.request.urlopen('http://10.184.{other}.2:8080/index.html',timeout=2).read().decode().strip())"
            answer=base.storage.command(base.DOCKER+['exec','--user','1000:1000',base.NAMES[team-1],'python','-c',code]).stdout.strip()
            if answer!=f'boot-source-team{other}':raise ValueError('Intended opponent request failed after boot')
        with socket.create_connection(('10.184.0.1',22),timeout=2):pass
        code="import socket; s=socket.socket(); s.settimeout(.7); print(s.connect_ex(('10.184.0.1',22))==0);s.close()"
        if base.storage.command(base.DOCKER+['exec',base.NAMES[0],'python','-c',code]).stdout.strip()!='False':
            raise ValueError('Service reached listening host SSH after reboot')
        report['checks'].append('after reboot intended opponent requests work while listening host management is blocked')
        statepath=base.ROOT/'network-state.json';saved=base.ROOT/'network-state.saved'
        statepath.rename(saved)
        try:
            refused=base.storage.command(['/usr/bin/python3','-I',base.ROOT/'startup.py','start','--project',base.ROOT],check=False)
            if refused.returncode==0 or 'network-state.json' not in refused.stderr:
                raise ValueError('Missing network state did not refuse startup')
        finally:saved.rename(statepath)
        rule=net.rules(guard.state)['iptables',guard.state['prefix']+'G'][0]
        net.firewall('iptables','-D',guard.state['prefix']+'G',*rule)
        try:
            refused=base.storage.command(['/usr/bin/python3','-I',base.ROOT/'startup.py','start','--project',base.ROOT],check=False)
            if refused.returncode==0 or 'rules changed' not in refused.stderr:
                raise ValueError('Incomplete firewall did not refuse startup')
        finally:net.firewall('iptables','-I',guard.state['prefix']+'G','1',*rule)
        report['checks'].append('actual startup command refuses missing guard state and incomplete rules')
        from dns_containment import exercise
        exercise(base,report)
        base.check_markers();guard.verify(policy)
        report['checks'].append('all source/data markers and guard remain intact after refusal and DNS tests')

    def before_network_remove(self,private,report):
        policy=json.loads((base.ROOT/'access-policy.json').read_text())
        guard=net.Guard.load(base.ROOT/'network-state.json');guard.remove(policy)
        private['removed_guard_prefix']=guard.state['prefix']

    def after_network_remove(self,private,report):
        original=private.get('module_before')
        if original is None:raise ValueError('No initial bridge module ownership record')
        if not original['loaded'] and Path('/sys/module/br_netfilter').exists():
            preparation=private.get('boot_network_preparation')
            if preparation is None:
                state=json.loads((base.ROOT/'network-state.json').read_text())
                preparation=state.get('initial_preparation',{})
            if not preparation.get('module_loaded_by_startup') or preparation.get('boot_id')!=base.boot_id():
                raise ValueError('Current boot module ownership not established')
            base.storage.command(['/usr/sbin/rmmod','br_netfilter'])
        if network_lab.module_state()!=original:raise ValueError('Bridge module/settings not restored')
        for tool in ['iptables-save','ip6tables-save']:
            text=base.storage.command(['/usr/sbin/'+tool,'-t','filter']).stdout
            if private['removed_guard_prefix'] in text:raise ValueError('Owned firewall artifacts remain')
        report['bridge_module_state_restored']=True
        report['checks'].append('owned firewall artifacts removed and initial module/per-bridge settings restored')


base.fixture=fixture;base.publish=publish

if __name__=='__main__':
    if sys.platform!='linux' or os.geteuid()!=0:raise SystemExit('Linux root session required')
    if len(sys.argv)!=2 or sys.argv[1] not in ['prepare','verify','abort']:raise SystemExit('Use prepare|verify|abort')
    try:
        if sys.argv[1]=='prepare':base.prepare(hooks=Hooks())
        else:raise SystemExit(base.verify(abort=sys.argv[1]=='abort',hooks=Hooks()))
    except Exception as error:print('Guarded reboot refused/failed: '+str(error),file=sys.stderr);raise SystemExit(1)
