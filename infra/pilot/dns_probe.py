"""Synthetic .invalid DNS responder/client; never recursively queries another server."""
import json
import os
import select
import socket
import struct
import sys


def question(name):
    labels=name.rstrip('.').encode('ascii').split(b'.')
    if not name.endswith('.invalid') or any(not 1<=len(x)<=63 for x in labels):
        raise ValueError('Only bounded synthetic .invalid names')
    return b''.join(bytes([len(x)])+x for x in labels)+b'\0'+struct.pack('!HH',1,1)


def answer(data):
    if len(data)<17:raise ValueError('Short DNS question')
    offset=12;labels=[]
    while data[offset]:
        length=data[offset]
        if length>63:raise ValueError('Compressed/unbounded synthetic query')
        labels.append(data[offset+1:offset+1+length].decode('ascii'));offset+=length+1
        if offset>=len(data):raise ValueError('Truncated DNS name')
    name='.'.join(labels);end=offset+5
    if not name.endswith('.invalid') or not name.startswith(('shcontrol','shguard')):
        raise ValueError('Unexpected DNS test name')
    payload=data[:2]+struct.pack('!HHHHH',0x8180,1,1,0,0)+data[12:end]
    payload+=b'\xc0\x0c'+struct.pack('!HHIH',1,1,0,4)+socket.inet_aton('198.51.100.7')
    return name,payload


def exact(connection,count):
    result=b''
    while len(result)<count:
        chunk=connection.recv(count-len(result))
        if not chunk:raise ValueError('Truncated TCP DNS')
        result+=chunk
    return result


def query(server,name,transport):
    packet=b'\x12\x34'+struct.pack('!HHHHH',0x0100,1,0,0,0)+question(name)
    response=b''
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM if transport=='udp' else socket.SOCK_STREAM) as client:
            client.settimeout(.8);client.connect((server,53))
            if transport=='udp':client.send(packet);response=client.recv(1024)
            else:
                client.sendall(struct.pack('!H',len(packet))+packet)
                response=exact(client,struct.unpack('!H',exact(client,2))[0])
    except (OSError,ValueError):pass
    return {'resolved':len(response)>=12 and response[:2]==packet[:2] and
            (response[3]&15)==0 and struct.unpack('!H',response[6:8])[0]>0,
            'rcode':response[3]&15 if len(response)>=12 else None}


def serve(addresses,log):
    os.umask(0o077);listeners=[]
    for address in addresses:
        for kind in [socket.SOCK_DGRAM,socket.SOCK_STREAM]:
            listener=socket.socket(socket.AF_INET,kind)
            listener.bind((address,53))
            if kind==socket.SOCK_STREAM:listener.listen(8)
            listeners.append(listener)
    print('ready',flush=True)
    while True:
        for listener in select.select(listeners,[],[],1)[0]:
            try:
                if listener.type==socket.SOCK_DGRAM:
                    data,peer=listener.recvfrom(1024);name,response=answer(data);listener.sendto(response,peer)
                    transport='udp'
                else:
                    with listener.accept()[0] as connection:
                        connection.settimeout(1)
                        data=exact(connection,struct.unpack('!H',exact(connection,2))[0]);name,response=answer(data)
                        connection.sendall(struct.pack('!H',len(response))+response)
                    transport='tcp'
                with open(log,'a') as output:output.write(json.dumps({'name':name,'transport':transport})+'\n')
            except (OSError,ValueError,IndexError):pass


if __name__=='__main__':
    if sys.argv[1]=='serve':serve(sys.argv[2].split(','),sys.argv[3])
    elif sys.argv[1]=='query':print(json.dumps(query(*sys.argv[2:5])))
    else:raise SystemExit('Use serve|query')
