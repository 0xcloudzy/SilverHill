"""Actual loopback SSH regression; no shell execution, VM or real credentials."""
import hashlib
import importlib.util
import json
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import legacy_backup_client as client


@unittest.skipUnless(importlib.util.find_spec('paramiko'), 'Optional local Paramiko transport test')
class SSHTransport(unittest.TestCase):
    def exchange(self, payload, receipt=b'', destination=None):
        import paramiko
        key = paramiko.RSAKey.generate(2048)
        ready = threading.Event(); stop = threading.Event(); errors = []
        class Server(paramiko.ServerInterface):
            def check_auth_password(self, username, password): return paramiko.AUTH_SUCCESSFUL
            def check_channel_request(self, kind, chanid): return paramiko.OPEN_SUCCEEDED
            def check_channel_exec_request(self, channel, command): ready.set(); return True
        listener = socket.socket(); listener.bind(('127.0.0.1', 0)); listener.listen(1); listener.settimeout(10)
        def serve():
            transport = None
            try:
                connection, _ = listener.accept()
                transport = paramiko.Transport(connection); transport.add_server_key(key)
                transport.start_server(server=Server())
                channel = transport.accept(10)
                if channel is None or not ready.wait(10): raise RuntimeError('Local test channel did not open')
                channel.sendall(payload[:196608]); channel.send_exit_status(0)
                time.sleep(.08)  # Status is deliberately delivered before final stdout.
                channel.sendall(payload[196608:])
                if receipt: channel.sendall_stderr(receipt)
                channel.shutdown_write(); stop.wait(10)
            except Exception as error: errors.append(error)
            finally:
                if transport: transport.close()
        worker = threading.Thread(target=serve, daemon=True); worker.start()
        transport = paramiko.Transport(listener.getsockname())
        try:
            transport.connect(username='fixture', password='fixture-password')
            remote = client.Remote(SimpleNamespace(get_transport=lambda: transport),
                                   'fixture-password', 'legacy-fixture', b'pass')
            result = remote.call('images' if destination else 'inventory', destination)
        finally:
            stop.set(); transport.close(); listener.close(); worker.join(timeout=10)
        if worker.is_alive(): raise AssertionError('Local SSH test thread did not exit')
        if errors: raise errors[0]
        return result

    def test_large_json_is_drained_after_early_exit_status(self):
        value = {'payload': 'x' * 700000, 'complete': True}
        self.assertEqual(self.exchange(json.dumps(value).encode()), value)

    def test_large_stream_and_late_stderr_receipt_are_drained(self):
        raw = b'filesystem-archive-' * 40000
        receipt = dict(name='images.tar.gz', sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        stderr = ('SILVERHILL_STREAM ' + json.dumps(receipt) + '\n').encode()
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / 'images.tar.gz'
            self.assertEqual(self.exchange(raw, stderr, destination), receipt)
            self.assertEqual(destination.read_bytes(), raw)


if __name__ == '__main__': unittest.main()
