"""Persistent read-only public site with organizer-published real score snapshots.

The HTTP process has no Docker socket, database credentials or write endpoints.
Only the separate organizer CLI can publish. Final results are immutable.
"""
import argparse
from datetime import datetime, timezone, timedelta
from html import escape
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import mimetypes
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from urllib.parse import urlsplit

MAX_SNAPSHOT = 2*1024**2
ASSETS = {
    '/': 'index.html', '/guide/': 'guide.html',
    '/assets/silverhill.css': 'silverhill.css', '/assets/silverhill.js': 'silverhill.js',
    '/assets/scoreboard-theme.css': 'scoreboard-theme.css',
    '/assets/scoreboard-refresh.js': 'scoreboard-refresh.js',
}
STATIC = ('ext/bootstrap/css/bootstrap.min.css', 'ext/fontawesome-free/css/fontawesome.min.css',
          'ext/fontawesome-free/css/solid.min.css', 'ext/fontawesome-free/webfonts/fa-solid-900.woff2',
          'style.css', 'ext/jquery.min.js',
          'ext/bootstrap/js/bootstrap.bundle.min.js', 'service_util.js', 'scoreboard.js')
ASSETS.update({'/static/'+name: 'static/'+name for name in STATIC})


def read(path):
    if path.is_symlink() or path.stat().st_size > MAX_SNAPSHOT:
        raise ValueError('Unsafe or oversized site data')
    return json.loads(path.read_text(encoding='utf-8'))


def atomic(path, value, exclusive=False):
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
    if len(raw) > MAX_SNAPSHOT:
        raise ValueError('Public snapshot exceeds the bounded size')
    fd, temp = tempfile.mkstemp(prefix='.publish-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        os.chmod(temp, 0o644)
        if exclusive:
            os.link(temp, path)  # Atomic no-overwrite publication, including competing finalizers.
        else:
            os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def configure(data, start, end):
    start, end = (datetime.fromisoformat(value) for value in (start, end))
    if start.utcoffset() is None or end.utcoffset() is None or start >= end:
        raise ValueError('Supply ordered timezone-aware event dates')
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    if any(data.iterdir()):
        raise ValueError('Existing site data preserved; do not reset the schedule or final results')
    atomic(data/'schedule.json', {'start': start.timestamp(), 'end': end.timestamp(),
                                 'start_iso': start.isoformat(), 'end_iso': end.isoformat()})


class BoardMarkup(HTMLParser):
    """Remove the upstream navbar and competition tabs, retaining the table."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []; self.depth = 0

    def handle_starttag(self, tag, attrs):
        classes = dict(attrs).get('class', '').split()
        if self.depth:
            if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'):
                self.depth += 1
        elif tag == 'nav' or tag == 'ul' and 'nav-pills' in classes:
            self.depth = 1
        else:
            self.out.append(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if not self.depth: self.out.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if self.depth: self.depth -= 1
        else: self.out.append('</'+tag+'>')

    def handle_data(self, data):
        if not self.depth: self.out.append(data)

    def handle_entityref(self, name):
        if not self.depth: self.out.append('&'+name+';')

    def handle_charref(self, name):
        if not self.depth: self.out.append('&#'+name+';')

    def handle_comment(self, text):
        if not self.depth: self.out.append('<!--'+text+'-->')

    def handle_decl(self, text):
        if not self.depth: self.out.append('<!'+text+'>')


def clean_board(markup):
    if not isinstance(markup, str) or len(markup.encode()) > 512*1024 or 'team-template-row' not in markup:
        raise ValueError('Expected the real native scoreboard template')
    parser = BoardMarkup(); parser.feed(markup); parser.close()
    if parser.depth:
        raise ValueError('Incomplete scoreboard navigation markup')
    result = ''.join(parser.out)
    # Keep native columns and renderer; public status/team/login pages are absent.
    if '/assets/scoreboard-theme.css' not in result:
        result = result.replace('</head>', '<link rel="stylesheet" href="/assets/scoreboard-theme.css"></head>')
    return result


def scores(value):
    if not isinstance(value, dict) or type(value.get('tick')) is not int or value['tick'] < -1:
        raise ValueError('Invalid real scoreboard feed')
    teams = value.get('teams'); descriptions = value.get('status-descriptions')
    if not isinstance(teams, list) or len(teams) > 250 or not isinstance(descriptions, dict):
        raise ValueError('Invalid teams/status descriptions')
    result = {'tick': value['tick'], 'teams': [], 'status-descriptions': {str(k): str(v)[:100] for k,v in descriptions.items()}}
    seen = set()
    def points(row, names=('offense','defense','sla','total')):
        out = {}
        for name in names:
            number = row.get(name)
            if type(number) not in (int,float) or not math.isfinite(number):
                raise ValueError('Invalid score value')
            out[name] = number
        return out
    for team in teams:
        if type(team.get('id')) is not int or team['id'] in seen or type(team.get('rank')) is not int:
            raise ValueError('Invalid/duplicate team identity')
        seen.add(team['id'])
        if not isinstance(team.get('name'), str) or len(team['name']) > 150:
            raise ValueError('Invalid team name')
        row = dict(id=team['id'], rank=team['rank'], name=team['name'], services=[], **points(team))
        if not isinstance(team.get('services'),list) or not 1 <= len(team['services']) <= 6:
            raise ValueError('Invalid service count')
        for service in team['services']:
            status = service.get('status')
            if status != '' and (type(status) is not int or not 0 <= status <= 10):
                raise ValueError('Invalid service status')
            stores = service.get('flagstores',[])
            if not isinstance(stores,list) or len(stores)>16: raise ValueError('Invalid flagstores')
            row['services'].append(dict(status=status, flagstores=[points(s,('offense','defense')) for s in stores],
                                       **points(service,('offense','defense','sla'))))
        result['teams'].append(row)
    return result


def publish(data, payload, now=None):
    now = time.time() if now is None else now
    data = Path(data); schedule = read(data/'schedule.json')
    if data.joinpath('final.json').exists():
        raise ValueError('Final results are frozen; overwrite refused')
    if payload.get('start') != schedule['start'] or payload.get('end') != schedule['end']:
        raise ValueError('Source game dates differ from this public event; rehearsal results refused')
    if now < schedule['start']: raise ValueError('Official scoring has not started')
    final = payload.get('final') is True
    if final != (now >= schedule['end']):
        raise ValueError('After event end only an explicitly finalized export may be published')
    result = dict(published_unix=now, final=final, scoreboard=scores(payload['scoreboard']),
                  html=clean_board(payload['html']))
    if final and (payload.get('finalized') is not True or payload.get('captures_closed') is not True):
        raise ValueError('Final publication requires closed submissions and completed final scoring')
    prior = data/'live.json'
    if prior.exists() and result['scoreboard']['tick'] < read(prior)['scoreboard']['tick']:
        raise ValueError('Older scoring round refused')
    atomic(data/('final.json' if final else 'live.json'), result, exclusive=final)
    return {'status': 'final-results-frozen' if final else 'live-results-published', 'tick': result['scoreboard']['tick']}


def phase(data, now=None):
    now = time.time() if now is None else now
    schedule = read(Path(data)/'schedule.json')
    if now < schedule['start']: return 'upcoming'
    if now < schedule['end']: return 'live'
    return 'frozen' if (Path(data)/'final.json').exists() else 'finalizing'


def handler(assets, data):
    assets, data = Path(assets), Path(data)
    class Handler(BaseHTTPRequestHandler):
        server_version = 'SilverHill'
        def do_HEAD(self): self.respond(head=True)
        def do_GET(self): self.respond()
        def do_POST(self): self.send_error(405)
        def do_PUT(self): self.send_error(405)
        def do_DELETE(self): self.send_error(405)
        def respond(self, head=False):
            path = urlsplit(self.path).path
            try:
                state = phase(data)
                code = 200; mime = 'text/html; charset=utf-8'
                if path in ASSETS:
                    file = assets/ASSETS[path]
                    if file.is_symlink(): raise ValueError('Linked asset refused')
                    body = file.read_bytes(); mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
                    if path == '/static/scoreboard.js':
                        old = b"service_node.querySelector('a').href += `#team-${team.id}-row`"
                        if body.count(old) != 1: raise ValueError('Native renderer version changed; review required')
                        body = body.replace(old, b"service_node.querySelector('a').removeAttribute('href')")
                elif path == '/competition/state.json':
                    schedule = read(data/'schedule.json'); mime = 'application/json'
                    body = json.dumps(dict(state=state,start=schedule['start_iso'],end=schedule['end_iso'])).encode()
                elif path in ('/competition/scoreboard/','/competition/scoreboard.json'):
                    snapshot = data/('final.json' if state == 'frozen' else 'live.json')
                    if state == 'upcoming' or not snapshot.exists():
                        if path.endswith('.json'):
                            code = 404 if state == 'upcoming' else 503; mime = 'application/json'
                            body = json.dumps({'state':state,'error':'Rankings are not published yet'}).encode()
                        else:
                            schedule = read(data/'schedule.json')
                            message = {'upcoming':'The leaderboard opens when the CTF starts.',
                                       'live':'Waiting for the first completed scoring round.',
                                       'finalizing':'The CTF has ended. Final results are being confirmed.'}[state]
                            body = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                                '<title>SilverHill scoreboard</title><link rel="stylesheet" href="/assets/silverhill.css">'
                                '<script defer src="/assets/scoreboard-refresh.js"></script></head><body>'
                                '<main class="page-content"><h1>Scoreboard</h1><p>'+message+'</p><p>'+
                                escape(datetime.fromtimestamp(schedule['start'],timezone(timedelta(hours=5,minutes=30))).strftime('%d %B %Y · %H:%M'))+
                                '–'+escape(datetime.fromtimestamp(schedule['end'],timezone(timedelta(hours=5,minutes=30))).strftime('%H:%M IST'))+'</p>'
                                '<a href="/">SilverHill home</a></main></body></html>').encode()
                    else:
                        saved = read(snapshot)
                        if path.endswith('.json'):
                            mime = 'application/json'; body = json.dumps(saved['scoreboard']).encode()
                        else:
                            note = 'Final results · frozen' if state == 'frozen' else 'Scoring closed · final results pending' if state == 'finalizing' else 'Live results'
                            if state == 'live' and time.time()-saved['published_unix'] > 90:
                                note = 'Updates delayed · showing the last successfully published results'
                            text = saved['html'].replace('<body>', '<body><p class="container text-muted">'+escape(note)+'</p>',1)
                            if state != 'frozen': text = text.replace('</head>','<script defer src="/assets/scoreboard-refresh.js"></script></head>')
                            body = text.encode()
                else:
                    self.send_error(404); return
                self.send_response(code)
                self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(body)))
                self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('X-Frame-Options','DENY')
                self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                self.end_headers()
                if not head: self.wfile.write(body)
            except (OSError,ValueError,KeyError,TypeError):
                self.send_error(503,'Site data unavailable; please try again later')
    return Handler


class BoundedServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32
    def __init__(self,*args,**kwargs):
        self.slots = threading.BoundedSemaphore(32)
        super().__init__(*args,**kwargs)
    def get_request(self):
        sock,address = super().get_request(); sock.settimeout(5); return sock,address
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request); return
        try: super().process_request(request,address)
        except BaseException:
            self.slots.release(); raise
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action',required=True)
    setup = sub.add_parser('configure'); setup.add_argument('--data',type=Path,required=True)
    setup.add_argument('--start',required=True); setup.add_argument('--end',required=True)
    push = sub.add_parser('publish'); push.add_argument('--data',type=Path,required=True); push.add_argument('--input',type=Path,required=True)
    serve = sub.add_parser('serve'); serve.add_argument('--data',type=Path,required=True); serve.add_argument('--assets',type=Path,required=True)
    serve.add_argument('--bind',default='127.0.0.1'); serve.add_argument('--port',type=int,default=8080)
    args = parser.parse_args()
    if args.action == 'configure': configure(args.data,args.start,args.end)
    elif args.action == 'publish': print(json.dumps(publish(args.data,read(args.input))))
    else:
        server = BoundedServer((args.bind,args.port),handler(args.assets,args.data))
        server.serve_forever()


if __name__ == '__main__': main()
