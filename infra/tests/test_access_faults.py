"""Fault-run preparation guards, without Linux process signals or Docker access."""
import importlib.util
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

PILOT=Path(__file__).resolve().parents[1]/'pilot'
spec=importlib.util.spec_from_file_location('access_faults',PILOT/'access_faults.py')
faults=importlib.util.module_from_spec(spec);spec.loader.exec_module(faults)
sys.path.insert(0,str(PILOT))
import build_access_pilot
import run_access_pilot


class FaultPreparation(unittest.TestCase):
    def test_signal_target_requires_exact_broker_action_and_authenticated_uid(self):
        with tempfile.TemporaryDirectory(prefix='silverhill-fault-test-') as directory:
            proc=Path(directory)
            for pid,args,uid in [(100,b'/usr/bin/python3\0-I\0/opt/silverhill/team_access.py\0reset-source\0probe\0',12001),
                (200,b'/usr/bin/python3\0/opt/silverhill/team_access.py\0status\0probe\0',12001),
                (300,b'/usr/bin/python3\0/opt/silverhill/team_access.py\0reset-source\0probe\0',12002)]:
                folder=proc/str(pid);folder.mkdir()
                (folder/'cmdline').write_bytes(args);(folder/'environ').write_bytes(f'SUDO_UID={uid}\0'.encode())
            with patch.dict(sys.modules,{'pwd':SimpleNamespace(getpwnam=lambda name:SimpleNamespace(pw_uid=12001))}):
                self.assertEqual(faults.broker_pid(1,proc=proc),100)
                (proc/'100/environ').write_bytes(b'SUDO_UID=999\0')
                with self.assertRaisesRegex(RuntimeError,'exactly one'):faults.broker_pid(1,proc=proc)

    def test_builder_refuses_combined_modes_before_writing(self):
        with self.assertRaises(ValueError):build_access_pilot.build(disk_access=True,fault_access=True)

    def test_builder_refuses_bad_storage_label_before_remote_work(self):
        with patch.object(run_access_pilot,'FAULT_HOST','access-faults-20261102-1'):
            with self.assertRaisesRegex(ValueError,'storage host label'):
                build_access_pilot.build(fault_access=True)

    def test_timeout_check_accepts_fractional_deadline_and_refuses_wrong_cause_or_duration(self):
        result=subprocess.CompletedProcess([],1,'',"Command ... timed out after 59.99998301299999 seconds")
        report={'operation_errors':[]}
        faults.check_timeout(run_access_pilot,report,result,62.1)
        self.assertEqual(report['observed_timeout_seconds'],62.1)
        for code,stderr,duration in [(0,result.stderr,62),(1,'Permission denied',62),(1,result.stderr,10)]:
            with self.subTest(code=code,stderr=stderr,duration=duration),self.assertRaises(RuntimeError):
                faults.check_timeout(run_access_pilot,{'operation_errors':[]},
                    subprocess.CompletedProcess([],code,'',stderr),duration)


if __name__=='__main__':unittest.main()
