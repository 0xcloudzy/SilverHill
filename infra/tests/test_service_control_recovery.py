"""Fixed-attempt cleanup refusal tests; no Docker, real /proc or system mutations."""
import copy
import hashlib
import importlib.util
import json
import socket
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[1]/'pilot/recover_service_control_state.py'
spec=importlib.util.spec_from_file_location('service_control_recovery_tests',PATH)
recovery=importlib.util.module_from_spec(spec);spec.loader.exec_module(recovery)


class ServiceControlRecovery(unittest.TestCase):
    def contract(self):
        return {'schema':1,'attempt':recovery.TOKEN,'host':'hack0n2025-vm',
            'reset_image':'sha256:ef8b7b8b6fe9000b5aa2f1182e08dc4d62a8cf65993e68ffbc18f89504f29327',
            'runner_sha256':'a'*64,'helpers':{name:'a'*64 for name in recovery.HELPERS},
            'root_files':{name:'a'*64 for name in recovery.ROOT_NAMES}}

    def test_contract_cannot_target_another_attempt_or_arbitrary_paths(self):
        recovery.validate_contract(self.contract())
        for field,value in [('attempt','another'),('host','other'),('reset_image','sha256:'+'a'*64),('schema',True)]:
            document=self.contract();document[field]=value
            with self.assertRaises(ValueError):recovery.validate_contract(document)
        document=self.contract();document['root_files']['../../source-data']='a'*64
        with self.assertRaises(ValueError):recovery.validate_contract(document)

    def snap(self,path):
        info=path.stat()
        return recovery.snapshot(path,info.st_uid,stat.S_IMODE(info.st_mode),'file')

    def test_one_modified_file_prevents_all_removals(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a';b=Path(tmp)/'b';a.write_bytes(b'frozen-a');b.write_bytes(b'frozen-b')
            entries={a:self.snap(a),b:self.snap(b)};b.write_bytes(b'changed')
            with self.assertRaises(ValueError):recovery.remove_snapshots(entries)
            self.assertEqual(a.read_bytes(),b'frozen-a');self.assertEqual(b.read_bytes(),b'changed')

    def test_replaced_inode_with_same_content_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'a';path.write_bytes(b'frozen');value=self.snap(path)
            replacement=Path(tmp)/'new';replacement.write_bytes(b'frozen');replacement.replace(path)
            with self.assertRaises(ValueError):recovery.assert_same(path,value)
            self.assertEqual(path.read_bytes(),b'frozen')

    def test_process_match_is_exact_and_never_sends_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for number,cmd in [(101,b'python\0/opt/silverhill/workspace_control.py\0'),
                (202,b'python\0/opt/silverhill/team_access.py\0'),
                (303,b'python\0unrelated-/opt/silverhill/workspace_control.py\0')]:
                directory=root/str(number);directory.mkdir();(directory/'cmdline').write_bytes(cmd)
            self.assertEqual(sorted(recovery.matching_processes(root)),[101,202])

    def test_failed_report_and_runner_must_match_before_recovery(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(recovery,'WORK',Path(tmp)),patch.object(recovery,'trusted'):
            root=Path(tmp);contract=self.contract();raw=b'frozen runner'
            contract['runner_sha256']=hashlib.sha256(raw).hexdigest()
            (root/'runner.py').write_bytes(raw);(root/'manifest.json').write_text(json.dumps(contract['helpers']))
            report={'status':'failed-cleanup','failures':[],'checks':['passed']*6,
                'cleanup_errors':['Daemon drain timed out; preserve code/state for worker review'],
                'reset_image':contract['reset_image'],'zero_running_containers':True,
                'original_inventory_preserved':True,'temporary_configuration_removed':False}
            (root/'report.json').write_text(json.dumps(report));recovery.verify_failed_report(contract)
            report['cleanup_errors']=[];(root/'report.json').write_text(json.dumps(report))
            before=(root/'report.json').read_bytes()
            with self.assertRaises(ValueError):recovery.verify_failed_report(contract)
            self.assertEqual((root/'report.json').read_bytes(),before)

    @unittest.skipUnless(sys.platform=='linux','Native Unix socket behavior requires Linux')
    def test_active_socket_is_preserved_and_closed_socket_is_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'control.sock';listener=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            try:
                listener.bind(str(path));listener.listen(1)
                with self.assertRaisesRegex(ValueError,'still accepts'):recovery.require_stale(path)
            finally:listener.close()
            recovery.require_stale(path);self.assertTrue(path.exists())


if __name__=='__main__':unittest.main()
