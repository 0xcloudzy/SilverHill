"""RPC-pipe acceptance preparation guards; target runtime remains a separate gate."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_rpc_pipe_tests',INFRA/'pilot/native_rpc_pipe.py')
rpc=importlib.util.module_from_spec(spec);spec.loader.exec_module(rpc)


class NativeRpcPipe(unittest.TestCase):
    def test_uses_frozen_harness_and_rejects_changes(self):
        faults=rpc.load_faults(INFRA/'pilot')
        self.assertTrue(hasattr(faults,'interrupt_worker'))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'native_reset_faults.py').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'harness differs'):rpc.load_faults(root)

    def test_slow_or_ambiguous_failure_cannot_pass(self):
        expected='Service worker exited with status -9; descendant held response pipe; organizer review required'
        rpc.validate_pipe_result(expected,.3)
        for output,elapsed in [(expected,6),('status -9',.2),('descendant held response pipe',.2),('',.2)]:
            with self.assertRaises(ValueError):rpc.validate_pipe_result(output,elapsed)

    def test_separate_entrypoint_selects_only_rpc_gate(self):
        faults=Mock();faults.main.return_value=0
        with patch.object(rpc,'load_faults',return_value=faults):self.assertEqual(rpc.main(),0)
        options=faults.main.call_args.kwargs
        self.assertEqual(options['report_prefix'],'native-rpc-pipe')
        self.assertEqual(options['success_status'],'passed-native-rpc-pipe-recovery')
        self.assertEqual(options['entry_path'],Path(rpc.__file__).resolve())


if __name__=='__main__':unittest.main()
