"""Bounded byte relay between a VPN namespace and an existing SSH-only broker.

The root-only Unix socket crosses network namespaces without exposing the host
management interface or changing the broker's host-network validation context.
"""
import argparse
import ipaddress
import os
import selectors
import socket
import threading
import time
from pathlib import Path

BUFFER_LIMIT = 65536
MAX_CONNECTIONS = 16


def relay(left, right, seconds=600):
    peers = {left:right, right:left}
    buffers = {left:bytearray(), right:bytearray()}
    reading = {left:True, right:True}
    writing = {left:True, right:True}
    deadline = time.monotonic()+seconds
    try:
        for stream in peers:
            # Interactive SSH emits small writes. Avoid Nagle batching on each
            # TCP leg; the root-only Unix leg has no TCP socket options.
            if stream.family in (socket.AF_INET, socket.AF_INET6):
                stream.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            stream.setblocking(False)
        with selectors.DefaultSelector() as selector:
            while time.monotonic()<deadline:
                for stream, peer in peers.items():
                    if not reading[peer] and not buffers[stream] and writing[stream]:
                        try:stream.shutdown(socket.SHUT_WR)
                        except OSError:pass
                        writing[stream]=False
                    events=(selectors.EVENT_READ if reading[stream] and len(buffers[peer])<BUFFER_LIMIT else 0)
                    if buffers[stream]:events |= selectors.EVENT_WRITE
                    try:selector.unregister(stream)
                    except KeyError:pass
                    if events:selector.register(stream,events)
                if not selector.get_map():break
                for key, events in selector.select(min(1,max(0,deadline-time.monotonic()))):
                    stream=key.fileobj;peer=peers[stream]
                    if events & selectors.EVENT_READ:
                        try:data=stream.recv(min(16384,BUFFER_LIMIT-len(buffers[peer])))
                        except BlockingIOError:continue
                        if data:buffers[peer].extend(data)
                        else:reading[stream]=False
                    if events & selectors.EVENT_WRITE:
                        try:sent=stream.send(buffers[stream])
                        except BlockingIOError:continue
                        if sent==0:return
                        del buffers[stream][:sent]
    except OSError:
        pass
    finally:
        left.close();right.close()


def serve(mode, unix_path, address=None, port=None, seconds=600, max_connections=MAX_CONNECTIONS):
    if type(seconds) is not int or not 60 <= seconds <= 10800 \
            or type(max_connections) is not int or not 1 <= max_connections <= 64:
        raise ValueError('Relay duration or connection budget exceeds reviewed bounds')
    path=Path(unix_path)
    if os.geteuid()!=0 or not path.is_absolute() or path.parent.stat().st_uid!=0 or path.parent.stat().st_mode&0o077:
        raise ValueError('Root-only organizer socket directory required')
    listener=socket.socket(socket.AF_UNIX if mode=='host' else socket.AF_INET,socket.SOCK_STREAM)
    if mode=='host':
        if path.exists() or path.is_symlink():raise ValueError('Preserve existing Unix socket')
        listener.bind(str(path));path.chmod(0o600)
    else:
        ip=ipaddress.IPv4Address(address)
        if not ip.is_private or not str(ip).startswith('10.') or port!=2222:
            raise ValueError('VPN relay requires its private control address and declared SSH port')
        listener.bind((str(ip),port))
    listener.listen(max_connections)
    slots=threading.BoundedSemaphore(max_connections)
    def worker(incoming):
        outgoing=None
        try:
            outgoing=socket.socket(socket.AF_INET if mode=='host' else socket.AF_UNIX,socket.SOCK_STREAM)
            outgoing.settimeout(3)
            outgoing.connect(('127.0.0.1',22222) if mode=='host' else str(path))
            relay(incoming,outgoing,seconds=seconds)
        except OSError:
            incoming.close()
            if outgoing:outgoing.close()
        finally:slots.release()
    try:
        print('RELAY_READY',flush=True)
        while True:
            incoming,_=listener.accept()
            if not slots.acquire(blocking=False):incoming.close();continue
            threading.Thread(target=worker,args=(incoming,),daemon=True).start()
    finally:
        listener.close()
        if mode=='host':path.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('host','vpn'))
    parser.add_argument('--unix-path',required=True)
    parser.add_argument('--address')
    parser.add_argument('--port',type=int)
    parser.add_argument('--seconds',type=int,default=600)
    parser.add_argument('--max-connections',type=int,default=MAX_CONNECTIONS)
    args=parser.parse_args();serve(args.mode,args.unix_path,args.address,args.port,args.seconds,args.max_connections)
