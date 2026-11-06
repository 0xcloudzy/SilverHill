"""Transport fixture boundaries and real local socket parsing; no Docker/cloud."""
import ast
import contextlib
import importlib.util
import io
import json
import os
import socket
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

INFRA=Path(__file__).resolve().parents[1]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


transport=load('transport_fixture_tests',INFRA/'pilot/native_control_transport.py')
control=load('transport_production_parser_tests',INFRA/'workspace_control.py')
shell=load('transport_workspace_shell_tests',INFRA/'workspace_shell.py')


class NativeControlTransport(unittest.TestCase):
    def fixture(self):
        return {'Name':'/fixture','Image':transport.IMAGE,
            'Config':{'User':'1000:1000','Labels':{'silverhill.native-transport':'token'}},
            'HostConfig':{'Runtime':'runsc-workspace','NetworkMode':'none','ReadonlyRootfs':True,
                'Memory':128*1024**2,'NanoCpus':250000000,'PidsLimit':64,'RestartPolicy':{'Name':'no'},
                'CapDrop':['ALL'],'SecurityOpt':['no-new-privileges:true']},
            'Mounts':[{'Type':'bind','Source':'/run/probe/team001','Destination':'/run/silverhill-control','RW':False}]}

    def test_container_has_only_assigned_readonly_socket_and_no_network(self):
        args=transport.create_args('fixture','token',1,'runsc-workspace',Path('/run/probe'))
        self.assertIn('type=bind,src=/run/probe/team001,dst=/run/silverhill-control,readonly',args)
        self.assertIn('none',args);self.assertIn('1000:1000',args);self.assertIn('240',args[-1])
        self.assertNotIn('--publish',args);self.assertFalse(any('type=volume' in arg for arg in args))
        transport.validate(self.fixture(),'fixture','token',1,'runsc-workspace','/run/probe')

    def test_invalid_team_or_runtime_refused(self):
        for team,runtime in [(3,'runsc-workspace'),(1,'runc'),(2,'unknown')]:
            with self.assertRaises(ValueError):transport.create_args('fixture','token',team,runtime,Path('/run/probe'))

    def test_configuration_drift_or_foreign_mount_refused(self):
        for key,value in [('Runtime','runc'),('Privileged',True),('Memory',0),('NetworkMode','host'),
                          ('CapAdd',['SYS_ADMIN']),('RestartPolicy',{'Name':'always'})]:
            info=self.fixture();info['HostConfig'][key]=value
            with self.assertRaises(ValueError):transport.validate(info,'fixture','token',1,'runsc-workspace','/run/probe')
        for change in ('source','write','volume'):
            info=self.fixture()
            if change=='source':info['Mounts'][0]['Source']='/run/probe/team002'
            elif change=='write':info['Mounts'][0]['RW']=True
            else:info['Mounts'].append({'Type':'volume','Destination':'/data','Name':'foreign'})
            with self.assertRaises(ValueError):transport.validate(info,'fixture','token',1,'runsc-workspace','/run/probe')

    def test_foreign_ownership_cannot_be_removed(self):
        for field,value in [('Name','/foreign'),('Image','other-image')]:
            info=self.fixture();info[field]=value
            with self.assertRaises(ValueError):transport.ownership(info,'fixture','token')
        with self.assertRaises(ValueError):transport.ownership(self.fixture(),'fixture','foreign-token')

    def test_unstarted_endpoint_does_not_remove_existing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'foreign';root.mkdir();(root/'team001').mkdir()
            endpoint=transport.Endpoint(control,root)
            with self.assertRaises(FileExistsError):endpoint.start()
            endpoint.close()
            self.assertTrue((root/'team001').is_dir())

    def test_embedded_client_compiles_and_synthetic_worker_never_runs_service_actions(self):
        compile(ast.parse(transport.CLIENT),'<transport-client>','exec')
        self.assertEqual(transport.Endpoint.worker('2',['status','secretbin']),(True,'transport-team2'))
        for action in ('start','stop','reset-source','restart','logs'):
            self.assertFalse(transport.Endpoint.worker('1',[action,'secretbin'])[0])

    def run_embedded_client(self,foreign,connect_error=None):
        class ProbePath:
            def __init__(self,value):self.value=value
            def __truediv__(self,part):return ProbePath(self.value+'/'+part)
            def __str__(self):return self.value
            def stat(self):return Mock(st_mode=0o711,st_uid=1000,st_gid=1000)
            def exists(self):
                if '/team002/' in self.value:
                    if isinstance(foreign,Exception):raise foreign
                    return foreign
                return False
        with patch('pathlib.Path',ProbePath),patch('os.getuid',return_value=1000,create=True), \
                patch.object(socket,'AF_UNIX',getattr(socket,'AF_UNIX',1),create=True), \
                patch.object(socket,'socket') as factory,patch.object(sys,'stdin',io.StringIO(
                    json.dumps({'hex':b'status secretbin\n'.hex()}))),contextlib.redirect_stdout(io.StringIO()) as output, \
                contextlib.redirect_stderr(io.StringIO()):
            client=factory.return_value.__enter__.return_value
            client.connect.side_effect=connect_error
            client.recv.side_effect=[b'{"ok":true,"output":"transport-team1"}',b'']
            exec(compile(transport.CLIENT,'<embedded-client-regression>','exec'),{})
            client.connect.assert_called_once_with('/run/silverhill-control/control.sock')
            client.sendall.assert_called_once_with(b'status secretbin\n')
            return json.loads(output.getvalue())

    def test_denied_foreign_lookup_still_reaches_assigned_socket(self):
        for foreign in (False,PermissionError(13,'Permission denied')):
            self.assertEqual(self.run_embedded_client(foreign),{'ok':True,'output':'transport-team1'})
        with self.assertRaises(AssertionError):self.run_embedded_client(True)

    def test_assigned_socket_permission_error_is_not_masked(self):
        with self.assertRaisesRegex(PermissionError,'own connect denied'):
            self.run_embedded_client(PermissionError(13,'foreign path denied'),PermissionError(13,'own connect denied'))

    @unittest.skipUnless(sys.platform=='linux','POSIX umask and Unix socket modes require Linux')
    def test_fixture_directory_search_permission_survives_private_umask(self):
        with tempfile.TemporaryDirectory() as tmp:
            endpoint=transport.Endpoint(control,Path(tmp)/'sockets');previous=os.umask(0o077)
            try:
                endpoint.start()
                self.assertEqual(stat.S_IMODE(endpoint.root.stat().st_mode),0o700)
                for team in (1,2):
                    directory=endpoint.root/f'team{team:03}'
                    self.assertEqual(stat.S_IMODE(directory.stat().st_mode),0o711)
                    self.assertEqual(stat.S_IMODE((directory/'control.sock').stat().st_mode),0o600)
            finally:
                os.umask(previous);endpoint.close()

    @unittest.skipUnless(sys.platform=='linux','POSIX umask and Unix socket modes require Linux')
    def test_production_listener_modes_and_shell_guard_under_private_umask(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'control';broker=Mock();selector=MagicMock()
            selector.__enter__.return_value=selector
            def inspect_and_stop(timeout):
                directory=root/'team001'
                self.assertEqual(stat.S_IMODE(root.stat().st_mode),0o700)
                self.assertEqual(stat.S_IMODE(directory.stat().st_mode),0o711)
                with patch.object(shell,'selection',return_value={'control_directory':str(directory)}):
                    shell.verify_socket({},'1',Mock())
                    directory.chmod(0o700)
                    with self.assertRaisesRegex(ValueError,'directory permissions'):shell.verify_socket({},'1',Mock())
                    directory.chmod(0o711)
                raise InterruptedError('inspection complete')
            selector.select.side_effect=inspect_and_stop
            previous=os.umask(0o077)
            try:
                with patch.object(control,'ROOT',root),patch.object(control.selectors,'DefaultSelector',return_value=selector):
                    with self.assertRaisesRegex(InterruptedError,'inspection complete'):
                        control.serve({'workspaces':{'1':{}}},broker)
            finally:os.umask(previous)
            self.assertFalse(root.exists())

    @unittest.skipUnless(sys.platform=='linux','Native Unix socket behavior requires Linux')
    def test_real_local_endpoints_parse_halfclosed_requests_and_assign_team(self):
        with tempfile.TemporaryDirectory() as tmp:
            endpoint=transport.Endpoint(control,Path(tmp)/'sockets')
            try:
                with patch.object(transport.os,'chown'):endpoint.start()
                for team in (1,2):
                    for raw,ok in [(b'status secretbin\n',True),(b'status secretbin 2\n',False),
                                   (b'status other\n',False),(b'status secretbin;id\n',False),
                                   (b'status secretbin\nstatus secretbin\n',False),(b'x'*129,False),
                                   (b'status secretbin\n',True)]:
                        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
                            client.settimeout(4);client.connect(str(endpoint.root/f'team{team:03}'/'control.sock'))
                            client.sendall(raw);client.shutdown(socket.SHUT_WR)
                            data=bytearray()
                            while True:
                                chunk=client.recv(4096)
                                if not chunk:break
                                data.extend(chunk)
                            result=json.loads(data);self.assertEqual(result['ok'],ok)
                            if ok:self.assertEqual(result['output'],'transport-team'+str(team))
                self.assertEqual(endpoint.errors,[])
            finally:endpoint.close()
            self.assertFalse(endpoint.root.exists())


if __name__=='__main__':unittest.main()
