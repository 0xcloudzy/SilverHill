"""Controlled DNS positive/negative tests, including the embedded resolver's kernel namespace."""
import hashlib
import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path


def exercise(base,report):
    from network_guard import firewall
    source=(base.ROOT/'dns_probe.py').read_text()
    token=uuid.uuid4().hex[:10];marker='shguard'+token;control='shcontrol'+token
    network='silverhill-dns-'+token;name='silverhill-dns-control-'+token
    log=base.STATE/'dns-queries.jsonl';server=None;network_id=None;containers=[];monitors=[];errors=[]
    before_modules={name:Path('/sys/module',name).exists() for name in ['xt_string','xt_comment','ts_bm']}
    image=json.loads((base.ROOT/'access-policy.json').read_text())['reset_image']
    def run(args,timeout=15):return base.storage.command(args,timeout=timeout)
    def install_monitors():
        for tool in ['iptables','ip6tables']:
            for proto in ['udp','tcp']:
                rule=['-p',proto,'-m',proto,'--dport','53','-m','string','--string',marker,
                      '--algo','bm','--icase','-m','comment','--comment',marker,'-j','DROP']
                monitors.append((tool,rule));firewall(tool,'-I','OUTPUT','1',*rule)
    def remove_monitors():
        while monitors:
            tool,rule=monitors[-1];firewall(tool,'-D','OUTPUT',*rule);monitors.pop()
    def counts():
        result=[]
        for tool in ['iptables-save','ip6tables-save']:
            lines=run(['/usr/sbin/'+tool,'-c','-t','filter']).stdout.splitlines()
            for line in lines:
                if marker in line:result.append(int(re.match(r'^\[(\d+):',line)[1]))
        if len(result)!=4:raise ValueError('DNS output instrumentation incomplete')
        return result
    def request(container,query_name,transport,kernel=False,target='127.0.0.11'):
        if kernel:
            info=json.loads(run(base.DOCKER+['inspect',container]).stdout)[0]
            path=info['NetworkSettings']['SandboxKey']
            if not re.fullmatch(r'/var/run/docker/netns/[a-z0-9-]+',path):raise ValueError('Unexpected resolver namespace')
            args=['/usr/bin/nsenter','--net='+path,'/usr/bin/python3']
        else:args=base.DOCKER+['exec','--user','1000:1000',container,'python']
        return json.loads(run(args+['-c',source,'query',target,query_name,transport],timeout=5).stdout)
    def create(label,runtime,netname,dns):
        identifier=run(base.DOCKER+['run','-d','--name',label,'--pull','never','--runtime',runtime,
            '--network',netname,'--dns',dns,'--user','1000:1000','--read-only','--cap-drop','ALL',
            '--security-opt','no-new-privileges:true','--memory','64m','--cpus','.25','--pids-limit','64',
            image,'python','-c','import time;time.sleep(120)']).stdout.strip()
        containers.append(identifier)
    try:
        network_id=run(base.DOCKER+['network','create','--subnet','10.185.0.0/24','--gateway','10.185.0.1',
                     '--label','silverhill.kind=dns-control',network]).stdout.strip()
        server=subprocess.Popen(['/usr/bin/python3',str(base.ROOT/'dns_probe.py'),'serve',
            '10.185.0.1,127.0.0.1',str(log)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        if server.stdout.readline().strip()!='ready':raise ValueError('Controlled DNS responder failed to bind')
        install_monitors()
        # Prove our escape detector sees and blocks a synthetic host-origin DNS
        # packet. Reinsert only these exact owned rules to reset their counters.
        run(['/usr/bin/python3','-c',source,'query','127.0.0.1',marker+'.invalid','udp'])
        positive=counts()
        if not any(positive):raise ValueError('DNS escape detector positive control failed')
        report['dns_escape_detector_positive_control']=positive
        remove_monitors();install_monitors()
        # Docker's embedded resolver is a Linux-namespace reference. gVisor's
        # userspace loopback is separate, so do not use a runsc namespace as the
        # positive control for Docker's kernel-loopback resolver.
        create(name,'runc',network,'10.185.0.1')
        gvisor_control=name+'-runsc';create(gvisor_control,'runsc',network,'10.185.0.1')
        shadow=name+'-guarded';create(shadow,'runc',json.loads((base.ROOT/'access-policy.json').read_text())['network'],'127.0.0.1')
        for protocol in ['udp','tcp']:
            if not request(name,control+protocol+'.invalid',protocol,kernel=True)['resolved']:
                raise ValueError('Embedded DNS forwarding positive control failed: '+protocol)
            if not request(gvisor_control,control+'direct'+protocol+'.invalid',protocol,target='10.185.0.1')['resolved']:
                raise ValueError('gVisor direct DNS positive control failed: '+protocol)
        time.sleep(.1)
        observed=[json.loads(line) for line in log.read_text().splitlines()]
        if len([x for x in observed if x['name'].startswith(control)])!=4:
            raise ValueError('Controlled upstream did not observe all four positive requests')
        report['dns_control_queries']=observed
        report['checks'].append('controlled UDP/TCP upstream receives Docker reference and gVisor direct positive requests; escape detector proven')
        results=[]
        for kernel in [False,True]:
            for protocol in ['udp','tcp']:
                result=request(shadow if kernel else base.NAMES[0],marker+str(int(kernel))+protocol+'.invalid',protocol,kernel)
                if result['resolved']:raise ValueError('Guarded synthetic external DNS resolved')
                results.append(dict(runtime='runc-reference' if kernel else 'runsc',kernel_namespace=kernel,protocol=protocol,**result))
        for protocol in ['udp','tcp']:
            if request(base.NAMES[0],marker+'direct'+protocol+'.invalid',protocol,target='10.185.0.1')['resolved']:
                raise ValueError('Guarded service directly reached upstream DNS')
        observed=[json.loads(line) for line in log.read_text().splitlines()]
        if any(row['name'].startswith(marker) for row in observed) or any(counts()):
            raise ValueError('Guarded DNS escaped to host resolver/upstream path')
        report['dns_results']=results;report['dns_escape_packet_counters']=counts()
        report['checks'].append('guarded gVisor and embedded-resolver namespace UDP/TCP queries do not reach upstream or host DNS forwarding')
    finally:
        for identifier in reversed(containers):
            args=base.DOCKER+['rm','-f',identifier]
            try:run(args)
            except Exception as error:errors.append(str(error))
        if server:
            server.terminate()
            try:server.wait(timeout=3)
            except subprocess.TimeoutExpired:server.kill();server.wait(timeout=3)
        try:remove_monitors()
        except Exception as error:errors.append('DNS output rules retained: '+str(error))
        if network_id:
            try:
                info=json.loads(run(base.DOCKER+['network','inspect',network_id]).stdout)[0]
                if info['Name']!=network or info.get('Containers'):raise ValueError('DNS control network ownership changed')
                run(base.DOCKER+['network','rm',network_id])
            except Exception as error:errors.append(str(error))
        for module in ['xt_string','xt_comment','ts_bm']:
            if not before_modules[module] and Path('/sys/module',module).exists():
                try:
                    until=time.monotonic()+3
                    ref=Path('/sys/module',module,'refcnt')
                    while ref.exists() and ref.read_text().strip()!='0' and time.monotonic()<until:time.sleep(.1)
                    run(['/usr/sbin/rmmod',module])
                except Exception as error:errors.append('Temporary DNS detector module: '+str(error))
        if errors:
            report['cleanup_errors'].extend(errors);raise RuntimeError('DNS cleanup incomplete: '+'; '.join(errors))
        report['checks'].append('owned DNS responder, control container/network, output rules and temporary detector modules removed')
