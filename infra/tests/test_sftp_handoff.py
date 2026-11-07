"""Ensure diagnostic logging cannot contaminate the binary transfer stream."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1]/'pilot/native_sftp_handoff.py'
spec = importlib.util.spec_from_file_location('handoff_diagnostic_test',PATH)
handoff = importlib.util.module_from_spec(spec);spec.loader.exec_module(handoff)


class HandoffLogging(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'linux' and os.geteuid() == 0, 'root-owned Linux stderr handling')
    def test_binary_stdout_survives_and_error_is_retained_privately(self):
        with tempfile.TemporaryDirectory(dir='/root') as directory:
            log = Path(directory)/'broker.log';log.write_bytes(b'');log.chmod(0o600)
            raw = b'#!/usr/bin/python3 -I\nimport os,sys\nos.write(1,bytes(range(256)))\nprint("root-error-marker",file=sys.stderr)\n'
            proc = subprocess.run([sys.executable,'-I','-B','-c',handoff.instrument(raw,log)],capture_output=True)
            self.assertEqual(proc.returncode,0);self.assertEqual(proc.stdout,bytes(range(256)))
            self.assertEqual(proc.stderr,b'');self.assertIn('root-error-marker',log.read_text())

    @unittest.skipUnless(sys.platform == 'linux' and os.geteuid() == 0, 'root-owned Linux log validation')
    def test_writable_or_linked_diagnostic_log_is_refused_before_payload(self):
        with tempfile.TemporaryDirectory(dir='/root') as directory:
            log = Path(directory)/'broker.log';log.write_bytes(b'');log.chmod(0o644)
            raw = b'#!/usr/bin/python3 -I\nprint("PAYLOAD_RAN")\n'
            proc = subprocess.run([sys.executable,'-I','-B','-c',handoff.instrument(raw,log)],capture_output=True)
            self.assertNotEqual(proc.returncode,0);self.assertNotIn(b'PAYLOAD_RAN',proc.stdout)
            self.assertEqual(log.read_bytes(),b'')
            log.chmod(0o600);link = Path(directory)/'linked.log';link.symlink_to(log)
            proc = subprocess.run([sys.executable,'-I','-B','-c',handoff.instrument(raw,link)],capture_output=True)
            self.assertNotEqual(proc.returncode,0);self.assertEqual(log.read_bytes(),b'')


if __name__ == '__main__':unittest.main()
