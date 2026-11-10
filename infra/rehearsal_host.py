"""Read-only host snapshots and scoped module retirement for native rehearsals."""
import hashlib
import platform
import re
import stat
import subprocess
import time
from pathlib import Path


def call(args, **kwargs):
    return subprocess.run(list(map(str,args)),capture_output=True,text=True,check=True,timeout=15,**kwargs)


def trusted(path):
    for item in (path,*path.parents):
        info=item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Untrusted native code/state path')


def bridge_state():
    return {'loaded':Path('/sys/module/br_netfilter').exists(),
        'settings':{p.name:p.read_text().strip() for p in Path('/proc/sys/net/bridge').glob('bridge-nf-*')},
        'bridge_settings':{str(p.relative_to('/sys/class/net')):p.read_text().strip()
                           for p in Path('/sys/class/net').glob('*/bridge/nf_call_*')}}


def firewall_state():
    return {tool:hashlib.sha256('\n'.join(re.sub(r'\[\d+:\d+\]','[counters]',line)
        for line in call(['/usr/sbin/'+tool,'-t','filter']).stdout.splitlines()
        if line and not line.startswith('#') and line not in ('*filter','COMMIT')
        and not re.fullmatch(r':(?:INPUT|FORWARD|OUTPUT) ACCEPT \[\d+:\d+\]',line)).encode()).hexdigest()
        for tool in ('iptables-save','ip6tables-save')}


def modules():
    return sorted(line.split()[0] for line in Path('/proc/modules').read_text().splitlines())


def wireguard_plan():
    root=Path('/lib/modules',platform.release()).resolve();records=[]
    for line in call(['/usr/sbin/modprobe','--show-depends','wireguard']).stdout.splitlines():
        words=line.split()
        if words and words[0]=='builtin':continue
        if len(words)!=2 or words[0]!='insmod':raise ValueError('Unexpected installed module dependency plan')
        path=Path(words[1]).resolve(strict=True)
        if not path.is_relative_to(root) or not re.search(r'\.ko(?:\.(?:zst|xz|gz))?$',path.name):
            raise ValueError('Module is outside this kernel tree')
        trusted(path);name=call(['/usr/sbin/modinfo','-F','name',path]).stdout.strip()
        if not re.fullmatch('[a-zA-Z0-9_]+',name):raise ValueError('Unexpected module name')
        records.append(name)
    if not records or records[-1]!='wireguard' or len(records)>16 or len(set(records))!=len(records):
        raise ValueError('Expected the installed loadable WireGuard dependency closure')
    return records


def retire_modules(before, planned):
    for name in reversed(planned):
        if name in before or not Path('/sys/module',name).exists():continue
        ref=Path('/sys/module',name,'refcnt');until=time.monotonic()+2
        while ref.is_file() and int(ref.read_text())!=0:
            if time.monotonic()>=until:raise ValueError('New module remains in use; retained '+name)
            time.sleep(.05)
        call(['/usr/sbin/rmmod',name])


def snapshot():
    import json
    links=json.loads(call(['/usr/sbin/ip','-j','link']).stdout)
    return dict(bridge=bridge_state(),firewall=firewall_state(),modules=modules(),
        namespaces=call(['/usr/sbin/ip','netns','list']).stdout,
        links=sorted([r['ifname'],r['ifindex']] for r in links),
        routes=call(['/usr/sbin/ip','-j','route','show','table','all']).stdout)
