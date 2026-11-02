"""Actual private OpenSSH forwarding requests; no participant keys or public listener."""
import json
import os
import secrets
import socket
import stat
import subprocess
import time
from pathlib import Path


def exercise(pilot, report, passed):
    state=pilot.STATE
    destination='silverhill-team001@127.0.0.1'
    options=pilot.ssh_options(1)
    log=state/'sshd-debug.log'
    environment=os.environ.copy()
    agent=None
    remote=Path('/tmp/silverhill-edge-'+secrets.token_hex(8)+'.sock')
    try:
        agent_path=state/'agent.sock'
        agent=subprocess.Popen(['/usr/bin/ssh-agent','-D','-a',str(agent_path)],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+3
        while not agent_path.exists():
            if time.monotonic()>deadline:raise RuntimeError('Private empty agent did not start')
            time.sleep(.05)
        environment['SSH_AUTH_SOCK']=str(agent_path)
        result=subprocess.run(options+['-vv','-A',destination,'status probe'],
            env=environment,capture_output=True,text=True,timeout=15)
        if result.returncode or 'agent forwarding disabled' not in log.read_text():
            raise RuntimeError('Agent request did not reach the explicit server refusal')
        passed('real agent-forwarding request rejected by server; normal broker status succeeds')
        xauth=state/'synthetic-xauth'
        pilot.save(xauth,"#!/bin/sh\nprintf '%s\\n' 'test/unix:99 MIT-MAGIC-COOKIE-1 00112233445566778899aabbccddeeff'\n",0o700)
        environment['DISPLAY']='localhost:99.0'
        result=subprocess.run(options+['-vv','-Y','-o','XAuthLocation='+str(xauth),destination,'status probe'],
            env=environment,capture_output=True,text=True,timeout=15)
        if result.returncode or 'X11 forwarding request failed' not in result.stderr or 'X11 forwarding disabled in server configuration' not in log.read_text():
            raise RuntimeError('Synthetic X11 request did not reach the explicit server refusal')
        passed('real X11-forwarding request rejected; synthetic cookie only, no display connection')
        if remote.exists() or remote.is_symlink():raise RuntimeError('Fresh remote socket path already exists')
        pilot.run(['/usr/sbin/runuser','-u','silverhill-team001','--','test','-w','/tmp'])
        result=pilot.run(options+['-vv','-N','-o','ExitOnForwardFailure=yes','-R',
            str(remote)+':'+str(state/'target.sock'),destination],timeout=10,check=False)
        pilot.must_refuse(report,'remote Unix socket forwarding',result,'remote port forwarding failed')
        if remote.exists() or remote.is_symlink():raise RuntimeError('Denied forwarding created a remote socket')
        passed('real remote Unix-socket forwarding rejected before socket creation')
        if Path('/dev/net/tun').exists() and not any(Path('/sys/class/net',name).exists() for name in ['tun44','tun45']):
            result=pilot.run(options+['-vv','-N','-w','44:45','-o','Tunnel=point-to-point',
                '-o','ExitOnForwardFailure=yes',destination],timeout=10,check=False)
            pilot.must_refuse(report,'SSH TUN forwarding',result,'Server has rejected tunnel device forwarding')
            if any(Path('/sys/class/net',name).exists() for name in ['tun44','tun45']):
                raise RuntimeError('Tunnel interface remains after denied request')
            passed('real TUN request explicitly rejected by server; no tunnel interface remains')
        else:
            report.setdefault('untested',[]).append('TUN: device unavailable or reserved probe interface exists; no host changes attempted')
        image=json.loads((pilot.HERE/'access-policy.json').read_text())['teams']['1']['probe']['image']
        name='silverhill-no-runtime-'+secrets.token_hex(8)
        result=pilot.run(pilot.DOCKER+['create','--name',name,'--pull','never','--runtime',
            'silverhill-not-registered',image,'true'],check=False)
        if result.returncode==0 or 'unknown or invalid runtime name' not in result.stderr:
            if result.returncode==0:pilot.run(pilot.DOCKER+['rm','-f',name],check=False)
            raise RuntimeError('Missing explicitly requested runtime did not fail closed')
        if pilot.run(pilot.DOCKER+['inspect',name],check=False).returncode==0:
            raise RuntimeError('Missing-runtime refusal retained a container')
        passed('Docker refuses an explicitly requested unavailable runtime; no fallback/container created')
    finally:
        if agent:
            agent.terminate()
            try:agent.wait(timeout=3)
            except subprocess.TimeoutExpired:agent.kill();agent.wait(timeout=3)
        agent_path=state/'agent.sock'
        if agent_path.exists() and stat.S_ISSOCK(agent_path.lstat().st_mode):agent_path.unlink()
        # The rejected remote path should never exist. Preserve unexpected objects for review.
        if remote.exists() or remote.is_symlink():
            report['cleanup_errors'].append('Unexpected remote socket path retained: '+str(remote))
