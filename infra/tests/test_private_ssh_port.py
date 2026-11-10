import socket
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import native_multi_service as native


class PortPreservation(unittest.TestCase):
    def test_live_listener_and_established_connection_are_refused(self):
        for state in ('LISTEN','ESTAB','FIN-WAIT-2'):
            with self.subTest(state=state),patch.object(native,'call',return_value=SimpleNamespace(stdout=state+' 0 0 127.0.0.1:22222 127.0.0.1:1\n')):
                with self.assertRaises(ValueError):native.verify_ssh_port_free()

    @unittest.skipIf(sys.platform=='win32','Real Linux TIME_WAIT binding semantics')
    def test_real_closed_ssh_style_socket_can_be_rebound_without_hiding_listener(self):
        server=socket.socket()
        server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        server.bind(('127.0.0.1',22222));server.listen(1)
        client=socket.create_connection(('127.0.0.1',22222))
        peer,_=server.accept()
        peer.close();client.close();server.close()
        with patch.object(native,'call',return_value=SimpleNamespace(stdout='TIME-WAIT 0 0 127.0.0.1:22222 127.0.0.1:1\n')):
            native.verify_ssh_port_free()
        with socket.socket() as live:
            live.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            live.bind(('127.0.0.1',22222));live.listen(1)
            with patch.object(native,'call',return_value=SimpleNamespace(stdout='LISTEN 0 1 127.0.0.1:22222 0.0.0.0:*\n')):
                with self.assertRaises(ValueError):native.verify_ssh_port_free()


if __name__=='__main__':unittest.main()
