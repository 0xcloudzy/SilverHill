import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rehearsal_prepare as prep


class Preparation(unittest.TestCase):
    def inputs(self, root):
        def write(name, value):
            path = root/name
            path.write_text(json.dumps(value))
            return path
        roster = write('roster.json', {'teams':[{'team':n, 'devices':1} for n in range(1,5)]})
        specs = [dict(slug=s, image='sha256:'+'a'*64, port=8080+i,
                      command=['python','-I','-B','server.py'], memory_mib=128, cpus=.25)
                 for i,s in enumerate(('alpha','beta'))]
        services = write('services.json', {'services':specs})
        rows = []
        for spec in specs:
            release = root/spec['slug']; release.mkdir()
            (release/'server.py').write_text('print("application")\n')
            checker = root/(spec['slug']+'-checker.py'); checker.write_text('print("checker")\n')
            rows.append(dict(slug=spec['slug'], release=str(release), checker=str(checker)))
        inputs = write('inputs.json', {'challenges':rows})
        lock = write('lock.json', dict(schema_version=1, architecture='arm64',
                     images={r:'sha256:'+'b'*64 for r in ('app','nginx','postgres','reset')}))
        return roster, services, inputs, lock, 'sha256:'+'c'*64

    def test_two_services_separate_storage_and_common_source_only_shell(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); args=self.inputs(root); out=root/'private'
            result=prep.prepare(*args, out)
            self.assertFalse(result['native_launch_approved'])
            self.assertEqual(result['storage_allocation_mib'],768)
            self.assertEqual([c['address_pattern'] for c in result['checker_plan']],
                             ['10.78.%d.2','10.78.%d.3'])
            policy=json.loads((out/'access-policy.json').read_text())
            self.assertEqual(set(policy['teams']), {'3','4'})
            self.assertFalse(policy['participant_access_enabled'])
            self.assertFalse(policy['workspace_access_enabled'])
            compose=json.loads((out/'compose.yaml').read_text())
            self.assertEqual(len(compose['volumes']),8)
            self.assertTrue(all(v['external'] for v in compose['volumes'].values()))
            shells=json.loads((out/'workspace-compose.yaml').read_text())
            for shell in shells['services'].values():
                self.assertEqual(shell['network_mode'],'none')
                mounts=[v['target'] for v in shell['volumes']]
                self.assertIn('/workspace/challenges/alpha',mounts)
                self.assertIn('/workspace/challenges/beta',mounts)
                self.assertNotIn('/data',mounts)
                self.assertIn('4080',shell['command'][-1])
            before=(out/'rehearsal-plan.json').read_bytes()
            with self.assertRaises(ValueError): prep.prepare(*args,out)
            self.assertEqual(before,(out/'rehearsal-plan.json').read_bytes())

    def test_missing_checker_fails_before_creating_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); args=self.inputs(root); (root/'beta-checker.py').unlink()
            with self.assertRaises(ValueError): prep.prepare(*args,root/'private')
            self.assertFalse((root/'private').exists())

    def test_existing_pilot_teams_are_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); args=self.inputs(root)
            with self.assertRaises(ValueError): prep.prepare(*args,root/'private',first=1,last=2)
            self.assertFalse((root/'private').exists())

    def test_timers_require_full_ticks_and_finite_budget(self):
        self.assertEqual(prep.timing()['fixture_hard_deadline_seconds'],4080)
        for value in (True,0,540,3599,7201):
            with self.subTest(value=value), self.assertRaises(ValueError): prep.timing(play_seconds=value)


if __name__ == '__main__': unittest.main()
