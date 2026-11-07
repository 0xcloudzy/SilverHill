"""Loopback-only team-package download backend; deploy behind reviewed HTTPS."""
import argparse
import hashlib
import http.server
import json
import re
import socket
import threading
from pathlib import Path

MAX_ARCHIVE = 2*1024*1024
MAX_CONNECTIONS = 16


def load_packages(directory):
    root=Path(directory).resolve()
    raw=json.loads((root/'downloads.json').read_text(encoding='utf-8'))
    if set(raw)!={'schema_version','downloads'} or raw['schema_version']!=1 or not 2<=len(raw['downloads'])<=250:
        raise ValueError('Expected a bounded team-download index')
    packages={};teams=set()
    for row in raw['downloads']:
        if set(row)!={'team','token_sha256','file','sha256'} or type(row['team'])!=int or not 1<=row['team']<=250:
            raise ValueError('Invalid team download mapping')
        team=row['team'];token=row['token_sha256']
        if team in teams or token in packages or not re.fullmatch(r'[0-9a-f]{64}',token) or not re.fullmatch(r'[0-9a-f]{64}',row['sha256']):
            raise ValueError('Duplicate or invalid team credential mapping')
        if row['file']!=f'packages/team{team:03}.zip':raise ValueError('Unexpected archive path')
        path=root/row['file']
        if path.is_symlink() or path.parent.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size>MAX_ARCHIVE:
            raise ValueError('Unsafe or oversized team archive')
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Changed team archive')
        packages[token]=(team,data);teams.add(team)
    return packages


class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=32

    def __init__(self,directory,port=8098):
        self.packages=load_packages(directory)
        self.slots=threading.BoundedSemaphore(MAX_CONNECTIONS)
        super().__init__(('127.0.0.1',port),Handler)

    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request);return
        try:super().process_request(request,address)
        except BaseException:self.slots.release();raise

    def process_request_thread(self,request,address):
        try:super().process_request_thread(request,address)
        finally:self.slots.release()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass  # URLs contain private team claim tokens.

    def setup(self):
        self.request.settimeout(3)
        super().setup()

    def response(self,code,data,team=None):
        self.send_response(code)
        self.send_header('Content-Type','application/zip' if team is not None else 'text/plain; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; frame-ancestors 'none'")
        self.send_header('Connection','close')
        if team is not None:self.send_header('Content-Disposition',f'attachment; filename="SilverHill-Team{team:03}.zip"')
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(data)

    def do_GET(self):
        if self.path=='/':
            self.response(200,b'Use the private download link on your team check-in card.\n');return
        match=re.fullmatch(r'/download/([A-Za-z0-9_-]{43})',self.path)
        digest=hashlib.sha256(match[1].encode()).hexdigest() if match else None
        selected=self.server.packages.get(digest)
        if selected is None:self.response(404,b'Not found.\n');return
        team,data=selected;self.response(200,data,team)

    def do_HEAD(self):self.do_GET()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--port',type=int,default=8098)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Use a nonprivileged loopback backend port')
    server=Server(args.directory,args.port)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
