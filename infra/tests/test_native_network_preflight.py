"""Preflight must not accept an overlapping range or inspect an active fixture."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1]/'pilot/native_network_preflight.py'
spec = importlib.util.spec_from_file_location('native_network_preflight_test', PATH)
preflight = importlib.util.module_from_spec(spec);spec.loader.exec_module(preflight)


class NativeNetworkPreflight(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'linux', 'actual executable symlink dispatch')
    def test_multicall_alias_is_executed_without_replacing_its_command_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);binary=root/'xtables-nft-multi';alias=root/'iptables'
            binary.write_text('#!'+sys.executable+'\nimport os,sys\n'
                'name=os.path.basename(sys.argv[0])\n'
                'print("iptables fixture" if name=="iptables" else "No valid subcommand")\n'
                'sys.exit(0 if name=="iptables" else 1)\n')
            binary.chmod(0o755);alias.symlink_to(binary)
            with patch.object(preflight.shutil, 'which', return_value=str(alias)):
                commands,resolved=preflight.find_tools(['iptables'])
            self.assertEqual(commands['iptables'],str(alias))
            self.assertEqual(resolved['iptables'],str(binary))
            self.assertEqual(preflight.call([commands['iptables'],'--version']).returncode,0)
            self.assertEqual(preflight.call([resolved['iptables'],'--version'],check=False).returncode,1)

    def test_ignore_default_and_ipv6_but_refuse_broad_private_and_exact_collisions(self):
        self.assertEqual(preflight.collisions(['default', '0.0.0.0/0', '::/0', '172.17.0.0/16']), [])
        self.assertEqual(len(preflight.collisions(['10.0.0.0/8'])), 2)
        self.assertTrue(preflight.collisions(['10.189.1.0/24']))
        self.assertTrue(preflight.collisions(['10.190.0.0/24']))
        with self.assertRaises(ValueError):preflight.collisions(['not-an-address'])

    def test_running_or_changed_inventory_refuses_before_any_further_command(self):
        for rows in ([f'{n:064x} exited' for n in range(45)],
                     [f'{n:064x} running' for n in range(46)]):
            with patch.object(preflight, 'inventory', return_value=rows),patch.object(preflight, 'call') as call:
                with self.assertRaisesRegex(ValueError, '46 stopped'):preflight.collect({})
                call.assert_not_called()


if __name__ == '__main__':unittest.main()
