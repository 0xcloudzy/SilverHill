"""Full registration planning, credentials and upper bounds; no cloud/container launch."""
import base64
import contextlib
import copy
import hashlib
import http.client
import io
import json
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import download_portal
import generate
import network_guard
import peers
import roster
import startup
import storage
import team_access
import team_packages
import workspace_shell
import workspaces

HOST_KEY='ssh-ed25519 '+base64.b64encode(b'\0\0\0\x0bssh-ed25519\0\0\0\x20'+b'x'*32).decode()


class NinetyTeamEnrollment(unittest.TestCase):
    def setUp(self):
        self.scratch=tempfile.TemporaryDirectory(prefix='silverhill-roster-')
        self.addCleanup(self.scratch.cleanup);self.root=Path(self.scratch.name)

    def counts(self,number=90):
        # Synthetic distribution with current registration totals; no personal data.
        return roster.normalize([{'team':n,'devices':3 if n<=26 else 2} for n in range(1,number+1)])

    def plan(self,number=90,services=1):
        enrollment=self.root/'roster.json'
        enrollment.write_text(json.dumps({'teams':[{'team':n,'devices':count} for n,count in self.counts(number).items()]}))
        specs=self.root/'services.json'
        specs.write_text(json.dumps({'services':[dict(slug=slug,image='sha256:'+'a'*64,
            command=['python','/workspace/server.py'],port=8080+i,memory_mib=128,cpus=.25)
            for i,slug in enumerate(('notes','store')[:services])]}))
        out=self.root/'plan'
        with contextlib.redirect_stdout(io.StringIO()):
            workspaces.prepare(enrollment,specs,out,'registration',1,number)
        return tuple(json.loads((out/name).read_text()) for name in ('access-policy.json','compose.yaml','storage-plan.json'))

    def test_ninety_team_plan_has_206_devices_and_separate_bounded_workspaces(self):
        self.assertEqual((len(self.counts()),sum(self.counts().values())),(90,206))
        policy,compose,plan=self.plan()
        self.assertEqual(len(startup.validate_project(policy,compose,plan,storage,team_access)),90)
        policy['architecture']='arm64'
        policy,shells=workspace_shell.prepare(policy,'sha256:'+'b'*64)
        self.assertEqual(len(shells['services']),90)
        self.assertEqual(workspace_shell.mounts(policy,'90'),{'/workspace/challenges/notes':'silverhill-team090-notes-source'})
        self.assertEqual(team_access.caller_team(19090,'silverhill-team090'),'90')
        self.assertEqual(workspace_shell.pause_journal('90').name,'team090-workspace-pause.json')
        self.assertEqual(len(network_guard.endpoints(policy)),90)
        for spec in compose['services'].values():
            self.assertEqual(spec['runtime'],'runsc');self.assertEqual(spec['restart'],'no')
        for spec in shells['services'].values():
            self.assertEqual(spec['network_mode'],'none');self.assertNotIn('ports',spec)
        # Even minimum 64+64 MiB storage cannot fit in the measured pilot VM free space.
        minimum=storage.make_plan(policy,'registration',64,64)
        self.assertEqual(storage.total_mib(minimum),11520)
        with self.assertRaisesRegex(ValueError,'Insufficient'):
            storage.require_capacity(minimum,9449226240,30*1024**3)

    def test_ninety_nine_two_service_upper_boundary_and_one_hundred_refusal(self):
        policy,compose,plan=self.plan(99,2)
        self.assertEqual(len(plan['volumes']),396)
        self.assertEqual(len(startup.validate_project(policy,compose,plan,storage,team_access)),198)
        self.assertEqual(len(network_guard.endpoints(policy)),198)
        policy['architecture']='arm64'
        prepared,shells=workspace_shell.prepare(policy,'sha256:'+'b'*64)
        workspace_shell.selection(prepared,'99')
        self.assertEqual(team_access.caller_team(19999,'silverhill-team099'),'99')
        for function,argument in ((roster.team_count,100),(team_access.caller_team,None),
                (workspace_shell.pause_journal,'100')):
            with self.assertRaises(ValueError):
                function(20000,'silverhill-team100') if argument is None else function(argument)
        with self.assertRaises(ValueError):workspace_shell.selection(prepared,'100')
        bad=copy.deepcopy(policy);bad['teams']['100']=bad['teams'].pop('99')
        with self.assertRaises(ValueError):network_guard.endpoints(bad)
        with self.assertRaises(ValueError):startup.validate_project(bad,compose,plan,storage,team_access)
        bad=copy.deepcopy(plan);bad['volumes'][0]['name']='silverhill-team100-notes-source'
        with self.assertRaises(ValueError):storage.validate_plan(bad)

    def test_submission_identity_includes_90_and_99_only_when_enrolled(self):
        for number in (90,99):
            compose=generate.compose(number,'silverhill-rehearsal-registration',19091)
            self.assertEqual(sum(bool(re.fullmatch(r'team\d+',name)) for name in compose['services']),number)
            args=compose['services']['submission']['command'];identity=re.compile(args[args.index('--teamregex')+1])
            self.assertEqual(identity.fullmatch(f'10.78.{number}.254').group(1),str(number))
            self.assertIsNone(identity.fullmatch(f'10.78.{number+1}.254'))
            self.assertIsNone(identity.fullmatch('10.79.90.1'))
        with self.assertRaises(ValueError):generate.compose(100,'silverhill-rehearsal-registration',19091)

    def test_206_actual_device_profiles_have_distinct_addresses_and_no_extra_enrollment(self):
        counter=iter(range(1000))
        def keypair():
            n=next(counter);return f'TEST_PRIVATE_{n}',f'TEST_PUBLIC_{n}'
        out=self.root/'peers'
        with patch.object(peers,'keypair',side_effect=keypair),patch.object(peers.subprocess,'check_output',return_value='TEST_PSK'),contextlib.redirect_stdout(io.StringIO()):
            peers.generate(out,'vpn.example.invalid:51820',counts=self.counts())
        saved=json.loads((out/'roster.json').read_text())
        self.assertEqual(len(saved['peers']),206)
        self.assertEqual(len({row['address'] for row in saved['peers']}),206)
        self.assertTrue((out/'team90/device02.conf').is_file())
        self.assertFalse((out/'team90/device03.conf').exists())
        self.assertIn('AllowedIPs = 10.79.90.2/32',(out/'server.wg.conf').read_text())

    def test_ninety_team_private_downloads_and_common_ssh_packages(self):
        csv=self.root/'teams.csv';csv.write_text('team_id,team_name\n'+''.join(f'R-{n},Team {n}\n' for n in range(1,91)))
        counter=iter(range(2000))
        def pair(_):
            n=next(counter);return tuple(base64.b64encode(hashlib.sha256(f'{n}:{kind}'.encode()).digest()).decode() for kind in ('private','public'))
        def ssh(path):
            path.write_text('TEST ONLY NO REAL PRIVATE KEY');path.with_name(path.name+'.pub').write_text(HOST_KEY+'\n');return HOST_KEY
        out=self.root/'packages'
        with patch.object(team_packages,'wg_keypair',side_effect=pair),patch.object(team_packages,'wg_psk',return_value=base64.b64encode(b'p'*32).decode()),patch.object(team_packages,'ssh_keypair',side_effect=ssh),contextlib.redirect_stdout(io.StringIO()):
            report=team_packages.generate(csv,out,'vpn.example.invalid:51820','https://join.example.invalid','10.78.0.254',HOST_KEY,slots=6,common_workspace=True)
        self.assertEqual(report['teams'],90);self.assertEqual(report['reserved_slots'],540)
        self.assertIsNone(report['actual_assigned_devices'])
        index=out/'portal/downloads.json';data=json.loads(index.read_text())
        packages=download_portal.load_packages(out/'portal');self.assertEqual(len(packages),90)
        # Serve the last real archive through the token-gated local HTTP handler.
        import csv as csv_module
        from urllib.parse import urlsplit
        with (out/'checkin_cards.csv').open(newline='') as stream:cards=list(csv_module.DictReader(stream))
        server=download_portal.Server(out/'portal',0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            connection=http.client.HTTPConnection(*server.server_address,timeout=3)
            connection.request('GET',urlsplit(cards[-1]['private_download_url']).path)
            response=connection.getresponse();body=response.read();connection.close()
            self.assertEqual(response.status,200);self.assertEqual(body,(out/'portal/packages/team090.zip').read_bytes())
        finally:server.shutdown();server.server_close();thread.join(3)
        self.assertFalse(thread.is_alive())
        for team in (100,True):
            bad=copy.deepcopy(data);bad['downloads'][-1]['team']=team;index.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):download_portal.load_packages(out/'portal')


if __name__=='__main__':unittest.main()
