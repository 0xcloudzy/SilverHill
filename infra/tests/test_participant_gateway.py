import socket
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from participant_gateway import layout,filter_text
from access_relay import relay


class ParticipantGatewayTests(unittest.TestCase):
    def policy(self):
        return {'teams':{str(t):{'notes':{'game_address':f'10.187.{t}.2','port':8080}} for t in (1,2)}}

    def test_rules_allow_only_declared_services_and_vpn_ssh(self):
        config=layout(self.policy(),'10.187.0.0/16')
        text=filter_text(config)
        self.assertIn('-i wg0 -s 10.79.0.0/16 -d 10.187.0.254/32 -p tcp --dport 2222 -j ACCEPT',text)
        self.assertIn('-d 10.187.2.2/32 -p tcp --dport 8080 -j ACCEPT',text)
        self.assertNotIn('--dport 22 ',text)
        self.assertNotIn('-i wg0 -o wg0',text)
        self.assertNotIn('0.0.0.0/0',text)
        self.assertIn(':INPUT DROP',text)
        self.assertIn(':FORWARD DROP',text)
        self.assertIn('-s 10.79.2.0/24 -d 10.187.0.0/16 -o game -j SNAT --to-source 10.187.2.254',text)

    def test_rejects_overlap_foreign_endpoint_reserved_address_and_namespace(self):
        for subnet in ('10.79.0.0/16','203.0.113.0/24','10.187.0.0/24','10.188.0.0/16'):
            with self.subTest(subnet=subnet),self.assertRaises(ValueError):layout(self.policy(),subnet)
        policy=self.policy();policy['teams']['1']['notes']['game_address']='10.187.0.254'
        with self.assertRaises(ValueError):layout(policy,'10.187.0.0/16')
        with self.assertRaises(ValueError):layout(self.policy(),'10.187.0.0/16','unsafe;id')

    def test_explicit_participant_scoreboard_submission_and_identity_translation(self):
        policy=self.policy();policy['participant_endpoints']={
            'submission':{'address':'10.187.0.10','port':6666},
            'scoreboard':{'address':'10.187.0.11','port':8080}}
        config=layout(policy,'10.187.0.0/16');text=filter_text(config)
        self.assertIn('-i wg0 -o game -d 10.187.0.10/32 -p tcp --dport 6666 -j ACCEPT',text)
        self.assertIn('-i wg0 -o game -d 10.187.0.11/32 -p tcp --dport 8080 -j ACCEPT',text)
        self.assertIn('-s 10.79.1.0/24 -d 10.187.0.0/16 -o game -j SNAT --to-source 10.187.1.254',text)
        self.assertIn(':FORWARD DROP',text);self.assertNotIn('--dport 5432',text)
        policy['participant_endpoints']['scoreboard']['port']=22
        with self.assertRaises(ValueError):layout(policy,'10.187.0.0/16')

    def test_relay_preserves_bytes_and_half_close(self):
        client,left=socket.socketpair();right,server=socket.socketpair()
        thread=threading.Thread(target=relay,args=(left,right,3));thread.start()
        client.settimeout(2);server.settimeout(2)
        try:
            client.sendall(b'SSH-2.0-test\r\n');client.shutdown(socket.SHUT_WR)
            self.assertEqual(server.recv(100),b'SSH-2.0-test\r\n')
            self.assertEqual(server.recv(1),b'')
            server.sendall(b'host-reply');server.shutdown(socket.SHUT_WR)
            self.assertEqual(client.recv(100),b'host-reply')
            self.assertEqual(client.recv(1),b'')
        finally:client.close();server.close();thread.join(4)
        self.assertFalse(thread.is_alive())

    def test_idle_relay_has_finite_deadline(self):
        client,left=socket.socketpair();right,server=socket.socketpair()
        start=time.monotonic();thread=threading.Thread(target=relay,args=(left,right,.1));thread.start();thread.join(2)
        try:
            self.assertFalse(thread.is_alive())
            self.assertLess(time.monotonic()-start,1.5)
        finally:client.close();server.close()

    def test_tcp_legs_disable_batching_and_deliver_interactive_bytes(self):
        def pair():
            with socket.socket() as listener:
                listener.bind(('127.0.0.1',0));listener.listen(1)
                outgoing=socket.create_connection(listener.getsockname(),timeout=2)
                incoming,_=listener.accept()
                return outgoing,incoming
        client,left=pair();right,server=pair()
        thread=threading.Thread(target=relay,args=(left,right,3));thread.start()
        client.settimeout(2);server.settimeout(2)
        try:
            client.sendall(b'x')
            self.assertEqual(server.recv(1),b'x')
            server.sendall(b'y')
            self.assertEqual(client.recv(1),b'y')
            self.assertEqual(left.getsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY),1)
            self.assertEqual(right.getsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY),1)
        finally:client.close();server.close();thread.join(4)
        self.assertFalse(thread.is_alive())
