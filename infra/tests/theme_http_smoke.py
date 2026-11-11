"""Local-only real Nginx route smoke with an explicitly synthetic backend.

Starts two capped owned containers, publishes Nginx on loopback only, preserves
unrelated containers and removes its own network/containers in finally.
"""
import argparse
import json
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

DOCKER=['docker','--host','npipe:////./pipe/dockerDesktopLinuxEngine']
APP='sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
NGINX='sha256:ffd136ccde8154eff64f7ceeb3ba67a1fcb5fe2339eb37ff2f28cb6af502cce8'


def run(*args):
    return subprocess.check_output(DOCKER+list(args),text=True,stderr=subprocess.STDOUT,timeout=25).strip()


def smoke(hold_seconds=0):
    if not 0 <= hold_seconds <= 180: raise ValueError('Preview lifetime must be <=180 seconds')
    root=Path(__file__).resolve().parents[1]
    prefix='silverhill-theme-'+uuid.uuid4().hex[:10]
    backend=prefix+'-web'; frontend=prefix+'-ui'
    originals=sorted(run('ps','-aq','--no-trunc').split())
    before_images=run('image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}').splitlines()
    # This fixture has no real participant data or flags. It is never a UI fallback.
    scores=dict(tick=12,teams=[dict(id=i,rank=i,name=n,offense=120/i,defense=75/i,
        sla=98.5,total=120/i+75/i+98.5,services=[{'status':0},{'status':0 if i!=2 else 1}])
        for i,n in enumerate(['Preview Team North','Preview Team Summit','Preview Team Ridge'],1)],
        **{'status-descriptions':{'0':'OK','1':'DOWN'}})
    with tempfile.TemporaryDirectory(prefix='silverhill-theme-') as tmp:
        tmp=Path(tmp)
        (tmp/'scores.json').write_text(json.dumps(scores))
        (tmp/'server.py').write_text('''import http.server,json,os
class H(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  if os.path.exists('/tmp/fail'): self.send_error(503);return
  if self.path=='/competition/scoreboard/':
   body=b'<html><head></head><body><h1>Scoreboard</h1><table id="native-board"></table></body></html>'
   self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body);return
  data=json.load(open('/fixture/scores.json')) if self.path=='/competition/scoreboard.json' else {'services':['ArchiveRoom','SecretBin']}
  body=json.dumps(data).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(body)
http.server.HTTPServer(('0.0.0.0',8000),H).serve_forever()
''')
        try:
            # Desktop suppresses published ports on internal-only bridges. This
            # local fixture uses a normal owned bridge and a loopback-only bind.
            run('network','create',prefix)
            common=['--pull','never','--network',prefix,'--read-only','--cap-drop','ALL',
                    '--security-opt','no-new-privileges:true','--memory','64m','--cpus','.25',
                    '--pids-limit','32','--log-opt','max-size=1m','--log-opt','max-file=1']
            run('run','-d','--name',backend,*common,'--network-alias','web','--user','1000:1000',
                '--tmpfs','/tmp:rw,size=1m,uid=1000,gid=1000',
                '--mount',f'type=bind,src={tmp},dst=/fixture,readonly',APP,
                'python','-I','-B','/fixture/server.py')
            run('run','-d','--name',frontend,*common,'--user','101:101',
                '--tmpfs','/var/cache/nginx:rw,size=4m,mode=1777',
                '--tmpfs','/var/run:rw,size=1m,mode=1777','-p','127.0.0.1::8080',
                '--mount',f'type=bind,src={root / "participant_ui"},dst=/srv/participant-ui,readonly',
                '--mount',f'type=bind,src={root / "participant_ui/nginx.conf"},dst=/etc/nginx/conf.d/default.conf,readonly',
                '--mount',f'type=bind,src={root / "participant_ui/main.conf"},dst=/etc/nginx/nginx.conf,readonly',
                '--mount',f'type=bind,src={root / "templates/public-proxy.inc"},dst=/etc/nginx/conf.d/public-proxy.inc,readonly',
                '--entrypoint','nginx',NGINX,'-g','daemon off;')
            deadline=time.monotonic()+15
            while True:
                bindings=run('port',frontend,'8080/tcp').splitlines()
                owned=[b for b in bindings if b.startswith('127.0.0.1:')]
                if owned:port=owned[0].rsplit(':',1)[1];break
                if time.monotonic()>deadline:raise RuntimeError('No loopback-only published port: '+repr(bindings))
                time.sleep(.2)
            url='http://127.0.0.1:'+port
            def request(path,method='GET'):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url+path,method=method),timeout=4) as response:
                        return response.status,response.headers,response.read()
                except urllib.error.HTTPError as error: return error.code,error.headers,error.read()
            deadline=time.monotonic()+20
            while True:
                try:
                    if request('/')[0]==200:break
                except (OSError,urllib.error.URLError):pass
                if time.monotonic()>deadline:raise RuntimeError('Preview startup timed out')
                time.sleep(.2)
            checks=[]
            # The frontend can accept requests before the separate fixture's
            # Python listener is ready. Wait for the upstream, not only '/' .
            deadline=time.monotonic()+15
            while request('/competition/scoreboard/')[0]!=200:
                if time.monotonic()>=deadline:raise RuntimeError('Synthetic upstream did not become ready')
                time.sleep(.2)
            for path in ('/','/competition/scoreboard/','/guide/','/assets/silverhill.js','/assets/silverhill.css','/assets/scoreboard-theme.css','/assets/scoreboard-live.js',
                         '/competition/scoreboard.json','/competition/teams.json','/competition/status.json'):
                code,headers,body=request(path);assert code==200,(path,code)
                assert "default-src 'none'" in headers['Content-Security-Policy']
                checks.append(path+' returns 200 with restrictive CSP')
            native=request('/competition/scoreboard/')[2]
            expected=b'<html><head><link rel="stylesheet" href="/assets/scoreboard-theme.css"><script defer src="/assets/scoreboard-chrome.js"></script><script defer src="/assets/scoreboard-live.js"></script></head><body><h1>Scoreboard</h1><table id="native-board"></table></body></html>'
            assert native==expected,'Scoreboard must be proxied with CSS only'
            checks.append('original scoreboard table preserved; theme and requested navigation removal script injected')
            for path in ('/admin/','/login/','/config/.env','/static/admin/','/assets/nginx.conf','/competition/scoreboard.json/extra'):
                assert request(path)[0]==403,path
            assert request('/competition/scoreboard.json','POST')[0]==403
            assert request('/','POST')[0]==405
            checks.append('unlisted/admin/config paths and writes denied by actual Nginx')
            # Switch the real backend into a failed state: Nginx must propagate 503.
            run('exec',backend,'python','-c',"open('/tmp/fail','w').close()")
            assert request('/competition/scoreboard.json')[0]==503
            run('exec',backend,'python','-c',"import os;os.unlink('/tmp/fail')")
            checks.append('upstream outage remains HTTP 503, never synthetic success')
            print(json.dumps(dict(preview=url,synthetic_fixture=True,checks=checks)),flush=True)
            if hold_seconds:time.sleep(hold_seconds)
            return dict(status='passed-local-theme-http',checks=checks,synthetic_fixture=True,
                        cloud_accessed=False,real_game_acceptance=False)
        except Exception:
            for name in (frontend,backend):
                if run('ps','-aq','--filter','name=^/'+name+'$'):
                    print(name+' '+run('logs','--tail','30',name),flush=True)
            raise
        finally:
            for name in (frontend,backend):
                found=run('ps','-aq','--filter','name=^/'+name+'$')
                if found:run('rm','-f',name)
            if run('network','ls','-q','--filter','name=^'+prefix+'$'):run('network','rm',prefix)
            assert sorted(run('ps','-aq','--no-trunc').split())==originals,'Original container identities changed'
            assert sorted(run('image','ls','--no-trunc','--format','{{.Repository}}:{{.Tag}} {{.ID}}').splitlines())==sorted(before_images)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hold-seconds',type=int,default=0)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args();report=smoke(args.hold_seconds)
    report.update(own_containers_and_network_removed=True,original_container_and_image_identities_preserved=True)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
