#!/usr/bin/python3 -I
"""Owned bridge-only IPv4 game allowlist and IPv6 drop; never changes global policies."""
import argparse
import hashlib
import ipaddress
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

DOCKER=['/usr/bin/docker','--host','unix:///var/run/docker.sock']


def command(args, **kwargs):
    return subprocess.run([str(x) for x in args],check=True,capture_output=True,text=True,timeout=10,**kwargs)


def trusted(path):
    import stat
    if not path.is_absolute():raise ValueError('Expected absolute organizer network state')
    for part in (path,*path.parents):
        info=part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Network code/state must be root-owned and not team-writable')


def endpoints(policy):
    result=[]
    for team,services in policy['teams'].items():
        if not re.fullmatch(r'[1-9][0-9]{0,2}',team) or not 1<=int(team)<=250:
            raise ValueError('Invalid network team identity')
        if not 1<=len(services)<=6:raise ValueError('Expected one to six team services')
        for selected in services.values():
            address=str(ipaddress.IPv4Address(selected['game_address']));port=selected['port']
            if type(port)!=int or not 1024<=port<=65535:raise ValueError('Invalid game port')
            result.append([address,port])
    if not result or len(result)>1500 or len({x[0] for x in result})!=len(result):
        raise ValueError('Ambiguous game addresses')
    return sorted(result)


def participant_endpoints(policy, subnet, challenge_endpoints):
    """Only the private participant HTTP proxy and submission listener, never admin/DB."""
    declared=policy.get('participant_endpoints',{})
    if not isinstance(declared,dict) or set(declared)-{'scoreboard','submission'}:
        raise ValueError('Unknown participant control endpoint')
    if not declared:return []
    if subnet.prefixlen!=16:raise ValueError('Participant control endpoints require the VPN /16 layout')
    expected_ports={'scoreboard':8080,'submission':6666};result=[]
    for role,entry in declared.items():
        if not isinstance(entry,dict) or set(entry)!={'address','port'}:
            raise ValueError('Unexpected participant endpoint fields')
        address=ipaddress.IPv4Address(entry['address']);port=entry['port']
        # Reserve .0.10..200 for platform containers, distinct from the host's
        # .0.1, VPN .0.254, team .N.254 identities and all declared challenges.
        if address not in subnet or address.packed[2]!=0 or not 10<=address.packed[3]<=200 \
                or str(address) in {ip for ip,_ in challenge_endpoints} \
                or type(port)!=int or port!=expected_ports[role]:
            raise ValueError('Participant endpoint is outside its reserved role/address/port')
        result.append([str(address),port])
    if len({address for address,_ in result})!=len(result):
        raise ValueError('Participant control endpoints must have distinct addresses')
    return sorted(result)


def configuration(policy, network, checkers):
    identifier=network['Id'];bridge=network['Options'].get('com.docker.network.bridge.name','br-'+identifier[:12])
    if not re.fullmatch(r'[0-9a-f]{64}',identifier) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,15}',bridge):
        raise ValueError('Invalid Docker bridge identity')
    if network['Name']!=policy['network'] or network['Driver']!='bridge' or network['Internal'] is not True \
            or network.get('EnableIPv6') or network.get('Labels',{}).get('silverhill.kind')!='guarded-game':
        raise ValueError('Expected owned internal IPv4-only game bridge')
    configs=network['IPAM']['Config']
    if len(configs)!=1:raise ValueError('Expected one game subnet')
    subnet=ipaddress.IPv4Network(configs[0]['Subnet'])
    if not subnet.subnet_of(ipaddress.IPv4Network('10.0.0.0/8')) or not 16<=subnet.prefixlen<=24:
        raise ValueError('Expected bounded private game subnet')
    peers=endpoints(policy)
    if any(ipaddress.IPv4Address(ip) not in subnet or ip in
           [str(subnet.network_address),str(subnet.broadcast_address),configs[0].get('Gateway')] for ip,port in peers):
        raise ValueError('Game endpoint outside subnet or on gateway')
    if not isinstance(checkers,list) or len(checkers)>16:raise ValueError('Invalid checker allowlist')
    allowed=[]
    for value in checkers:
        ip=ipaddress.IPv4Address(value)
        if not any(ip in ipaddress.IPv4Network(net) for net in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']) \
                or ip in subnet:raise ValueError('Checker must be an explicit private address outside game bridge')
        allowed.append(str(ip))
    state=dict(schema_version=1,network=network['Name'],network_id=identifier,bridge=bridge,
        subnet=str(subnet),endpoints=peers,checker_sources=sorted(set(allowed)),
        prefix='SH'+hashlib.sha256(identifier.encode()).hexdigest()[:10].upper())
    controls=participant_endpoints(policy,subnet,peers)
    if controls:
        base=str(subnet.network_address).rsplit('.',2)[0]
        sources=sorted(f'{base}.{int(team)}.254' for team in policy['teams'])
        if {ip for ip,_ in peers}&set(sources):raise ValueError('Challenge uses a reserved participant source')
        state.update(participant_endpoints=controls,participant_sources=sources)
    return state


def rules(state):
    prefix=state['prefix'];bridge=state['bridge']
    destinations=[]
    for ip,port in state['endpoints']:
        destinations.append(['-d',ip+'/32','-p','tcp','-m','tcp','--dport',str(port),'-j','ACCEPT'])
    destinations.append(['-j','DROP'])
    forward=[['-m','conntrack','--ctstate','ESTABLISHED','-j','ACCEPT']]
    for source in state.get('participant_sources',[]):
        # iptables -S prints source before interface, regardless of insertion
        # argument order. Generate that exact representation for strict review.
        forward.append(['-s',source+'/32','-i',bridge,'-j',prefix+'P'])
    forward.append(['-i',bridge,'-j',prefix+'G'])
    for checker in state['checker_sources']:
        forward.append(['-s',checker+'/32','-o',bridge,'-j',prefix+'G'])
    forward.append(['-j','DROP'])
    result={('iptables',prefix+'G'):destinations,('iptables',prefix+'F'):forward,
        ('iptables',prefix+'H'):[['-m','conntrack','--ctstate','ESTABLISHED','-j','ACCEPT'],['-j','DROP']],
        ('ip6tables',prefix+'6'):[['-j','DROP']]}
    if state.get('participant_endpoints'):
        result['iptables',prefix+'P']=[['-d',ip+'/32','-p','tcp','-m','tcp','--dport',str(port),'-j','ACCEPT']
            for ip,port in state['participant_endpoints']]+[['-j',prefix+'G']]
    return result


def hooks(state):
    p=state['prefix'];b=state['bridge']
    return [('iptables','DOCKER-USER',['-i',b,'-j',p+'F']),
            ('iptables','DOCKER-USER',['-o',b,'-j',p+'F']),
            ('iptables','INPUT',['-i',b,'-j',p+'H']),
            ('ip6tables','INPUT',['-i',b,'-j',p+'6']),
            ('ip6tables','FORWARD',['-i',b,'-j',p+'6']),
            ('ip6tables','FORWARD',['-o',b,'-j',p+'6'])]


def firewall(tool,*args):return command(['/usr/sbin/'+tool,'-w','5',*args])


def bridge_filtering(bridge):
    for protocol in ['iptables','ip6tables']:
        global_path=Path('/proc/sys/net/bridge')/('bridge-nf-call-'+protocol)
        per_bridge=Path('/sys/class/net')/bridge/'bridge'/('nf_call_'+protocol)
        # Loading the module is an explicit host prerequisite, never a hidden
        # side effect of guard verification. Kernel filtering is enabled by
        # either the global setting or this bridge's own flag.
        if not global_path.is_file() or not (global_path.read_text().strip()=='1'
                or per_bridge.read_text().strip()=='1'):
            raise ValueError('Bridge filtering support/flags missing; prepare the host and owned bridge first')


class Guard:
    def __init__(self,state):self.state=state

    @classmethod
    def load(cls,path):
        trusted(path)
        state=json.loads(path.read_text())
        if state.get('phase')!='ready':raise ValueError('Network guard is not ready')
        return cls(state)

    def identity(self,policy,empty=False):
        network=json.loads(command(DOCKER+['network','inspect',self.state['network']]).stdout)[0]
        expected=configuration(policy,network,self.state['checker_sources'])
        if {key:self.state.get(key) for key in expected}!=expected:
            raise ValueError('Network identity or game endpoint mapping changed')
        if empty and network.get('Containers'):raise ValueError('Stop/remove game containers before changing guard')

    def prepare(self,policy):
        """Explicitly opted-in host preparation, before any app is attached."""
        self.identity(policy,empty=True)
        if self.state.get('prepare_owned_bridge') is not True:
            bridge_filtering(self.state['bridge'])
            return {'managed':False}
        module=Path('/sys/module/br_netfilter')
        loaded=False
        if not module.exists():
            for path in Path('/sys/class/net').glob('*/bridge/nf_call_*'):
                if path.parts[-3]!=self.state['bridge'] and path.read_text().strip()!='0':
                    raise ValueError('Other bridge requests filtering; refusing automatic module activation')
            command(['/usr/sbin/modprobe','br_netfilter']);loaded=True
            # A previously absent module means other bridges were not filtering.
            # Keep that effective behavior and enable only the owned bridge.
            for protocol in ['iptables','ip6tables','arptables']:
                Path('/proc/sys/net/bridge',f'bridge-nf-call-{protocol}').write_text('0\n')
        command(['/usr/sbin/ip','link','set','dev',self.state['bridge'],'type','bridge',
                 'nf_call_iptables','1','nf_call_ip6tables','1'])
        bridge_filtering(self.state['bridge'])
        return {'managed':True,'module_loaded_by_startup':loaded,'bridge':self.state['bridge'],
                'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

    def topology(self,policy,empty=False):
        self.identity(policy,empty=empty)
        bridge_filtering(self.state['bridge'])
        firewall('iptables','-S','DOCKER-USER')
        forwarding=[shlex.split(line) for line in firewall('iptables','-S','FORWARD').stdout.splitlines()
                    if line.startswith('-A ')]
        if not forwarding or forwarding[0]!=['-A','FORWARD','-j','DOCKER-USER']:
            raise ValueError('Docker user chain must precede other IPv4 forwarding rules')

    def verify(self,policy):
        self.topology(policy)
        for (tool,chain),expected in rules(self.state).items():
            lines=[shlex.split(line) for line in firewall(tool,'-S',chain).stdout.splitlines()]
            if lines!=[['-N',chain]]+[['-A',chain,*rule] for rule in expected]:
                raise ValueError('Network guard rules changed or are incomplete: '+tool+' '+chain)
        grouped={}
        for tool,parent,rule in hooks(self.state):grouped.setdefault((tool,parent),[]).append(rule)
        for (tool,parent),expected in grouped.items():
            actual=[shlex.split(line) for line in firewall(tool,'-S',parent).stdout.splitlines()
                    if line.startswith('-A ')]
            # Install in reverse order at position 1; our entire scoped prefix
            # must precede unrelated ACCEPT rules and Docker's forwarding rules.
            if actual[:len(expected)]!=[['-A',parent,*rule] for rule in expected]:
                raise ValueError('Network guard hook priority changed or is incomplete: '+tool+' '+parent)
        return {'status':'verified','endpoints':len(self.state['endpoints']),'ipv6':'blocked'}

    def hook_diagnostics(self):
        """Read-only bounded parent-chain context; never reorders or repairs rules."""
        grouped={}
        for tool,parent,rule in hooks(self.state):grouped.setdefault((tool,parent),[]).append(rule)
        result=[]
        for (tool,parent),expected in grouped.items():
            raw=firewall(tool,'-S',parent).stdout
            actual=[shlex.split(line) for line in raw.splitlines() if line.startswith('-A ')]
            result.append(dict(tool=tool,parent=parent,expected_prefix=[['-A',parent,*r] for r in expected],
                actual_prefix=actual[:16],actual_rule_count=len(actual)))
        return result

    def preflight(self,policy):
        self.topology(policy,empty=True)
        for tool,chain in rules(self.state):
            result=subprocess.run(['/usr/sbin/'+tool,'-w','5','-S',chain],capture_output=True,timeout=10)
            if result.returncode!=1:raise ValueError('Guard chain exists or firewall unavailable; refusing reuse')

    def install(self,policy):
        self.preflight(policy)
        # Only fresh owned chains; failure leaves a recorded non-ready guard for
        # review. Never flush or restore the host's complete firewall.
        for tool,chain in rules(self.state):firewall(tool,'-N',chain)
        for (tool,chain),entries in rules(self.state).items():
            for rule in entries:firewall(tool,'-A',chain,*rule)
        for tool,parent,rule in reversed(hooks(self.state)):firewall(tool,'-I',parent,'1',*rule)
        return self.verify(policy)

    def remove(self,policy):
        self.topology(policy,empty=True);self.verify(policy)
        for tool,parent,rule in hooks(self.state):firewall(tool,'-D',parent,*rule)
        for tool,chain in rules(self.state):firewall(tool,'-F',chain)
        for tool,chain in rules(self.state):firewall(tool,'-X',chain)

    def ensure(self,policy):
        try:return self.verify(policy)
        except (ValueError,subprocess.SubprocessError):
            # A reboot can remove every volatile chain. Recreate only on an
            # empty network with all chain names absent. Partial/tampered state
            # or an attached application always refuses installation.
            return self.install(policy)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['install','verify','remove'])
    parser.add_argument('--project',type=Path,required=True)
    args=parser.parse_args()
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Linux root session required')
    trusted(Path(__file__).resolve());trusted(args.project)
    policy_path=args.project/'access-policy.json';trusted(policy_path)
    policy=json.loads(policy_path.read_text());path=args.project/'network-state.json'
    import fcntl
    lockdir=Path('/run/silverhill-access');lockdir.mkdir(mode=0o700,exist_ok=True);trusted(lockdir)
    fd=os.open(lockdir/'operations.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.action=='install':
            trusted(args.project/'network-spec.json')
            spec=json.loads((args.project/'network-spec.json').read_text())
            if not {'checker_sources'}<=set(spec)<= {'checker_sources','prepare_owned_bridge'} \
                    or type(spec.get('prepare_owned_bridge',False)) is not bool:
                raise ValueError('Unexpected network spec fields')
            network=json.loads(command(DOCKER+['network','inspect',policy['network']]).stdout)[0]
            state=configuration(policy,network,spec['checker_sources']);state['phase']='installing'
            state['prepare_owned_bridge']=spec.get('prepare_owned_bridge',False)
            if not state['prepare_owned_bridge']:Guard(state).preflight(policy)
            with path.open('x') as output:
                os.chmod(path,0o600);json.dump(state,output)
            if state['prepare_owned_bridge']:
                state['initial_preparation']=Guard(state).prepare(policy)
            result=Guard(state).install(policy)
            state['phase']='ready';path.write_text(json.dumps(state,indent=2)+'\n')
        else:
            guard=Guard.load(path)
            result=guard.verify(policy) if args.action=='verify' else guard.remove(policy)
            if args.action=='remove':path.unlink()
    print(json.dumps(result or {'status':'removed'}))


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as error:
        print('Network guard refused or failed: '+str(error),file=sys.stderr);raise SystemExit(1)
