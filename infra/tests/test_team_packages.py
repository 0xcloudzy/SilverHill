import base64
import csv
import hashlib
import http.client
import io
import json
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import team_packages as bundles
import download_portal

HOST_KEY='ssh-ed25519 '+base64.b64encode(b'\0\0\0\x0bssh-ed25519\0\0\0\x20'+b'x'*32).decode()


class TeamPackageTests(unittest.TestCase):
    def setUp(self):
        self.scratch=tempfile.TemporaryDirectory(prefix='silverhill-packages-')
        self.addCleanup(self.scratch.cleanup);self.root=Path(self.scratch.name)
        self.roster=self.root/'teams.csv';self.roster.write_text('team_id,team_name\nU-27,Team Alpha\nU-91,Team Beta\n',encoding='utf-8')

    def build(self, common_workspace=False, source_transfer=False):
        counter=iter(range(1,100))
        def keys(_):
            n=next(counter);return tuple(base64.b64encode(bytes([v])*32).decode() for v in (n,n+100))
        def ssh(path):
            path.write_text('TEST ONLY NOT A REAL PRIVATE KEY',encoding='utf-8')
            path.with_name(path.name+'.pub').write_text(HOST_KEY+'\n',encoding='utf-8')
            return HOST_KEY
        out=self.root/'private'
        with patch.object(bundles,'wg_keypair',side_effect=keys),patch.object(bundles,'wg_psk',return_value=base64.b64encode(b'p'*32).decode()),patch.object(bundles,'ssh_keypair',side_effect=ssh):
            report=bundles.generate(self.roster,out,'vpn.example.invalid:51820','https://join.example.invalid','10.78.0.254',HOST_KEY,slots=6,common_workspace=common_workspace,source_transfer=source_transfer)
        return out,report

    def test_common_workspace_package_has_correct_entry_and_service_controls(self):
        out,report=self.build(common_workspace=True)
        with zipfile.ZipFile(out/'portal/packages/team001.zip') as archive:
            guide=archive.read('START_HERE.md').decode()
        self.assertIn('ssh -F ssh_config -t silverhill-team\n',guide)
        self.assertIn('/workspace/challenges',guide)
        self.assertIn('silverhill start SERVICE',guide)
        self.assertNotIn('shell SERVICE',guide)
        self.assertEqual(report['ssh_entry'],'common-workspace')

    def test_team_only_input_reserves_profiles_without_claiming_active_enrollment(self):
        out,report=self.build()
        self.assertEqual((report['teams'],report['reserved_slots'],report['actual_assigned_devices']),(2,12,None))
        allocation=json.loads((out/'allocation.json').read_text(encoding='utf-8'))
        self.assertEqual(allocation['allocation_kind'],'reserved-device-slots')
        devices=[d for t in allocation['teams'] for d in t['devices']]
        self.assertEqual(len({d['public_key'] for d in devices}),12)
        self.assertTrue(all(not d['assigned'] for d in devices))
        with zipfile.ZipFile(out/'portal/packages/team001.zip') as archive:
            self.assertEqual(len([n for n in archive.namelist() if n.endswith('.conf')]),6)
            self.assertIn('team-key',archive.namelist());self.assertIn('known_hosts',archive.namelist())
            self.assertEqual((archive.getinfo('team-key').external_attr>>16)&0o777,0o600)
            prepare=archive.read('prepare-key.cmd').decode()
            self.assertNotIn('ExecutionPolicy',prepare);self.assertNotIn('Bypass',prepare)
            self.assertFalse(any(ord(c)<32 and c not in '\r\n\t' for c in prepare))
            self.assertNotIn('server.wg.conf',archive.namelist())
            self.assertNotIn('checkin_cards.csv',archive.namelist())
            self.assertIn('User silverhill-team001',archive.read('ssh_config').decode())
            self.assertNotIn('TEST ONLY NOT A REAL PRIVATE KEY',(out/'portal/downloads.json').read_text())

    def test_opted_in_transfer_zip_documents_local_download_edit_upload_restart(self):
        out,report=self.build(common_workspace=True,source_transfer=True)
        with zipfile.ZipFile(out/'portal/packages/team001.zip') as archive:
            guide=archive.read('START_HERE.md').decode()
        self.assertIn('second terminal on your laptop',guide)
        self.assertIn('scp -F ssh_config silverhill-team:secretbin/server.py ./server.py',guide)
        self.assertIn('scp -F ssh_config ./server.py silverhill-team:secretbin/server.py',guide)
        self.assertIn('ssh -F ssh_config silverhill-team restart secretbin',guide)
        self.assertIn('sftp -F ssh_config silverhill-team',guide)
        self.assertIn('Close file transfers before resetting',guide)
        self.assertNotIn('so edits cannot race',guide)
        self.assertTrue(report['source_transfer_instructions'])

    def test_transfer_instructions_refuse_named_service_entry_before_creating_keys(self):
        out=self.root/'bad'
        with patch.object(bundles,'wg_keypair') as wg,patch.object(bundles,'ssh_keypair') as ssh:
            with self.assertRaisesRegex(ValueError,'common-workspace'):
                bundles.generate(self.roster,out,'vpn.example.invalid:51820','https://join.example.invalid',
                    '10.78.0.254',HOST_KEY,source_transfer=True)
        self.assertFalse(out.exists());wg.assert_not_called();ssh.assert_not_called()

    def test_real_local_download_requires_private_team_link_and_serves_only_its_zip(self):
        out,_=self.build()
        with (out/'checkin_cards.csv').open(encoding='utf-8',newline='') as stream:cards=list(csv.DictReader(stream))
        from urllib.parse import urlsplit
        token_path=urlsplit(cards[0]['private_download_url']).path
        server=download_portal.Server(out/'portal',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            def request(path):
                connection=http.client.HTTPConnection(*server.server_address,timeout=3)
                try:
                    connection.request('GET',path);response=connection.getresponse()
                    return response.status,dict(response.getheaders()),response.read()
                finally:connection.close()
            status,headers,data=request(token_path)
            self.assertEqual(status,200);self.assertEqual(headers['Cache-Control'],'no-store')
            self.assertEqual(headers['Referrer-Policy'],'no-referrer')
            self.assertEqual(data,(out/'portal/packages/team001.zip').read_bytes())
            for path in ('/packages/team002.zip','/download/'+'a'*43,'/download/../../server.wg.conf',token_path+'?redirect=other','/checkin_cards.csv'):
                with self.subTest(path=path):self.assertEqual(request(path)[0],404)
        finally:server.shutdown();server.server_close();thread.join(3)
        self.assertFalse(thread.is_alive())

    def test_changed_archive_or_traversal_index_refused(self):
        out,_=self.build();index=out/'portal/downloads.json'
        data=json.loads(index.read_text());data['downloads'][0]['file']='../server.wg.conf'
        index.write_text(json.dumps(data))
        with self.assertRaises(ValueError):download_portal.load_packages(out/'portal')
        data['downloads'][0]['file']='packages/team001.zip';index.write_text(json.dumps(data))
        (out/'portal/packages/team001.zip').write_bytes(b'changed')
        with self.assertRaises(ValueError):download_portal.load_packages(out/'portal')

    def test_duplicate_team_and_unsafe_inputs_fail_before_generation(self):
        self.roster.write_text('team_id,team_name\nA,One\nA,Two\n',encoding='utf-8')
        with self.assertRaises(ValueError):bundles.teams_from_csv(self.roster)
        self.roster.write_text('team_id,team_name\nA,One\nB,Two\n',encoding='utf-8')
        for slots,origin,subnet in ((7,'https://join.example.invalid','10.78.0.0/16'),(6,'http://join.example.invalid','10.78.0.0/16'),(6,'https://join.example.invalid','10.79.0.0/16')):
            with self.assertRaises(ValueError):bundles.generate(self.roster,self.root/'bad','vpn.example.invalid:51820',origin,'10.78.0.254',HOST_KEY,slots,subnet)
            self.assertFalse((self.root/'bad').exists())

    def test_member_rows_can_repeat_the_same_team_without_extra_collection(self):
        self.roster.write_text('team_id,team_name\nA,One\nA,One\nB,Two\nB,Two\n',encoding='utf-8')
        rows=bundles.teams_from_csv(self.roster)
        self.assertEqual([(r['number'],r['registration_id']) for r in rows],[(1,'A'),(2,'B')])
