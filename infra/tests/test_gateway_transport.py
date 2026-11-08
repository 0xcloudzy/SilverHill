"""Explicit private transport placement, unchanged public mode and scoped lifecycle."""
import json
import socket
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import participant_gateway as gateway
REAL_STAT=Path.stat
REAL_LSTAT=Path.lstat


class GatewayTransport(unittest.TestCase):
    def setUp(self):
        self.policy={'teams':{str(t):{'secretbin':dict(game_address=f'10.189.{t}.2',port=8080)} for t in (1,2)}}
        self.config=gateway.layout(self.policy,'10.189.0.0/16','sh-combined-gateway')
        self.guard=SimpleNamespace(state=dict(subnet='10.189.0.0/16',bridge='sh-test-game'),verify=Mock())
        self.calls=[];self.link_index=101

    def command(self,args,**kw):
        self.calls.append(args)
        if args==['ip','netns','list']:text='sh-combined-underlay\n'
        elif args in (['ip','-j','link'],['ip','-n','sh-combined-underlay','-j','link']):text='[]'
        elif args[-3:]==['show','wg0','public-key']:text='test-public-key\n'
        elif args[-2:]==['show',gateway.HOST_LINK]:text=json.dumps([dict(ifindex=self.link_index)])
        elif args[-2:]==['show',gateway.WG_LINK]:text=json.dumps([dict(ifindex=102)])
        else:text=''
        return SimpleNamespace(returncode=0,stdout=text)

    def patches(self):
        def stat_for(path,*args,**kwargs):
            if '/netns/' in path.as_posix():return SimpleNamespace(st_ino=123)
            return REAL_STAT(path,*args,**kwargs)
        def lstat_for(path,*args,**kwargs):
            if '/netns/' in path.as_posix():return SimpleNamespace(st_mode=stat.S_IFREG|0o644,st_uid=0)
            return REAL_LSTAT(path,*args,**kwargs)
        return (patch.object(gateway,'command',side_effect=self.command),
                patch.object(gateway.network_guard,'trusted'),
                patch.object(Path,'lstat',lstat_for),patch.object(Path,'stat',stat_for))

    def test_private_birth_creates_no_host_udp_socket_and_records_exact_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory)
            a,b,c,d=self.patches()
            with a,b,c,d,patch.object(gateway.socket,'socket') as host_socket:
                record=item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
            host_socket.assert_not_called()
            self.assertEqual(record['transport'],dict(namespace='sh-combined-underlay',inode=123))
            self.assertFalse(record['host_udp_transport'])
            self.assertIn(['ip','-n','sh-combined-underlay','link','add',gateway.WG_LINK,'type','wireguard'],self.calls)
            self.assertNotIn(['ip','link','add',gateway.WG_LINK,'type','wireguard'],self.calls)
            self.assertEqual(record['host_link_ifindex'],101)

    def test_default_retains_host_birth_and_public_transport_record(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            with a,b,c,d,patch.object(gateway.socket,'socket') as sockets:
                record=item.start(self.policy,self.guard)
            sockets.return_value.__enter__.return_value.bind.assert_called_once_with(('0.0.0.0',51820))
            self.assertTrue(record['host_udp_transport']);self.assertIsNone(record['transport'])
            self.assertIn(['ip','link','add',gateway.WG_LINK,'type','wireguard'],self.calls)

    def test_unsafe_transport_namespace_refuses_before_any_link_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            for value in ('../host','init','sh-bad;id',self.config['namespace']):
                item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches();self.calls=[]
                with a,b,c,d,self.assertRaisesRegex(ValueError,'transport namespace'):
                    item.start(self.policy,self.guard,transport_namespace=value)
                self.assertFalse(any('add' in args for args in self.calls))

    def test_foreign_transport_owner_refuses_before_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            with a,b,d,patch.object(Path,'lstat',return_value=SimpleNamespace(st_uid=1000,st_mode=stat.S_IFREG|0o644)):
                with self.assertRaisesRegex(ValueError,'Untrusted'):item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
            self.assertFalse(any('add' in args for args in self.calls))

    def test_stop_checks_host_veth_ifindex_before_any_namespace_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            with a,b,c,d:
                item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
                self.calls=[];self.link_index=999
                with self.assertRaisesRegex(ValueError,'veth identity'):item.stop()
            self.assertFalse(any('delete' in args for args in self.calls))
            self.assertTrue((Path(directory)/'gateway-runtime.json').exists())

    def test_stop_removes_only_verified_gateway_namespace(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            with a,b,c,d:
                item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
                self.calls=[];item.stop()
            self.assertEqual([args for args in self.calls if 'delete' in args],
                             [['ip','netns','delete',self.config['namespace']]])
            self.assertFalse((Path(directory)/'gateway-runtime.json').exists())

    def test_start_failure_rolls_back_only_recorded_interfaces_and_preserves_error(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            original=self.command
            def failing(args,**kw):
                if args[-3:]==['set','wg0','up']:raise ValueError('original startup failure')
                return original(args,**kw)
            with b,c,d,patch.object(gateway,'command',side_effect=failing), \
                    patch.object(gateway.subprocess,'run',return_value=SimpleNamespace(returncode=1)):
                with self.assertRaisesRegex(ValueError,'original startup failure'):
                    item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
            self.assertIn(['ip','netns','delete',self.config['namespace']],self.calls)
            self.assertFalse((Path(directory)/'gateway-runtime.json').exists())

    def test_rollback_refuses_reused_interface_and_reports_original_start_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            item=gateway.Gateway(self.config,directory);a,b,c,d=self.patches()
            original=self.command
            def failing(args,**kw):
                if args[-3:]==['set','wg0','up']:raise ValueError('original startup failure')
                return original(args,**kw)
            with b,c,d,patch.object(gateway,'command',side_effect=failing), \
                    patch.object(gateway.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='[{"ifindex":999}]')):
                with self.assertRaisesRegex(RuntimeError,'original startup failure; gateway rollback refused: Interface identity changed'):
                    item.start(self.policy,self.guard,transport_namespace='sh-combined-underlay')
            self.assertFalse(any(args[:3]==['ip','link','delete'] for args in self.calls))


if __name__=='__main__':unittest.main()
