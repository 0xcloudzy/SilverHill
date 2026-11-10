import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_native_event_trial as trial


RUNNER = '''def setup(r):
    x=1
    # Hold tmpfs platform volumes across init's exit. Test fixture marker.
    create_ram_keeper()
    names=[v['container'] for v in []]
def launch(bundle,expected_host,compose_path,seconds):
    plan,before=preflight(bundle,expected_host,compose_path)
if __name__=='__main__':
    if a.action=='worker':worker(a.stage)
    elif a.action=='cleanup':cleanup(a.stage)
'''


class NativePreparation(unittest.TestCase):
    def fixture(self, root):
        source = root / 'accepted'
        source.mkdir()
        project = 'silverhill-rehearsal-multi-000000000001'
        plan = dict(teams=[3, 4], services=['secretbin', 'archiveroom'],
                    project=project, storage_reuse={'previous_project': 'unchanged'})
        trial.save(source / 'runtime-plan.json', plan)
        (source / 'native_multi_service.py').write_text(RUNNER)
        policy = dict(teams={'3': {'secretbin': {'container': 'team3-app'}}},
                      workspaces={'3': {'container': 'team3-workspace'}}, network=project + '_game')
        trial.save(source / 'access-policy.json', policy)
        trial.save(source / 'storage-plan.json', {'retained': 'unchanged'})
        trial.save(source / 'platform-lock.json', {'architecture': 'arm64'})
        (source / '.env').write_text('TEST_SECRET=private\n')
        (source / 'config').mkdir()
        (source / 'config/initialize.py').write_text("print('fixture')\n")
        (source / 'core').mkdir()
        for name in ('storage.py', 'platform_images.py', 'team_access.py', 'workspace_shell.py', 'network_guard.py'):
            __import__('shutil').copyfile(Path(trial.__file__).parent / name, source / 'core' / name)
        services = {n: dict(image='sha256:' + 'a' * 64, restart='no', pull_policy='never')
                    for n in ('db', 'init', 'web', 'participant-web', 'controller', 'submission',
                              'checker-secretbin', 'checker-archiveroom', 'team3-app', 'team3-workspace')}
        services['db'].update(environment={}, volumes=['pgdata:/var/lib/postgresql/data'])
        services['web']['volumes'] = ['staticfiles:/srv/static:ro']
        trial.save(source / 'compose.yaml', dict(name=project, services=services,
            networks={'game': {}, 'backend': {}}, volumes={'pgdata': {}, 'staticfiles': {}, 'team-data': {}}))
        trial.seal(source)
        digest = hashlib.sha256((source / 'bundle-lock.json').read_bytes()).hexdigest()
        return source, digest

    def test_generated_contract_keeps_team_disks_and_external_platform_nocopy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, digest = self.fixture(root)
            before = {p.relative_to(source): p.read_bytes() for p in source.rglob('*') if p.is_file()}
            result = trial.build(source, digest, root / 'output', token='111111111111')
            stage = root / 'output' / result['project']
            candidate = stage / 'event-template' / result['event_project']
            platform = trial.read(candidate / 'compose.yaml')
            self.assertEqual(result['new_disk_mib'], 576)
            self.assertNotIn(b'\r', (root / 'output/run-native-event-lifecycle.sh').read_bytes())
            self.assertEqual(trial.read(stage / 'storage-plan.json'), {'retained': 'unchanged'})
            self.assertEqual(trial.read(stage / 'runtime-plan.json')['storage_reuse'], {'previous_project': 'unchanged'})
            self.assertEqual(set(trial.read(stage / 'compose.yaml')['services']), {'team3-app', 'team3-workspace'})
            self.assertTrue(all(v['external'] for v in platform['volumes'].values()))
            for role in ('db', 'web'):
                self.assertEqual(platform['services'][role]['volumes'][0]['volume'], {'nocopy': True})
            self.assertEqual(platform['services']['db']['environment']['PGDATA'], '/var/lib/postgresql/data/pgdata')
            self.assertEqual([v['limit_mib'] for v in trial.read(candidate / 'platform-storage.json')['volumes']], [512, 64])
            trial.verify(stage, hashlib.sha256((stage / 'bundle-lock.json').read_bytes()).hexdigest())
            self.assertEqual(before, {p.relative_to(source): p.read_bytes() for p in source.rglob('*') if p.is_file()})
            self.assertIn('native_event_lifecycle.preflight(bundle)', (stage / 'native_multi_service.py').read_text())

    def test_tampered_or_wrong_source_fails_before_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, digest = self.fixture(root)
            (source / '.env').write_text('changed')
            with self.assertRaises(ValueError):
                trial.build(source, digest, root / 'output')
            self.assertFalse((root / 'output').exists())

    def test_changed_setup_structure_refuses_instead_of_skipping_restrictions(self):
        with self.assertRaises(ValueError):
            trial.adapt_fixture(RUNNER.replace('def setup(r):', 'def changed(r):'))
        adapted = trial.adapt_fixture(RUNNER)
        tree = __import__('ast').parse(adapted)
        setup = next(x for x in tree.body if isinstance(x, __import__('ast').FunctionDef) and x.name == 'setup')
        self.assertEqual(setup.args.args[-1].arg, 'platform_volumes')
        self.assertIsInstance(setup.body[1], __import__('ast').If)

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, digest = self.fixture(root)
            output = root / 'output'
            output.mkdir()
            (output / 'keep').write_text('evidence')
            with self.assertRaises(ValueError):
                trial.build(source, digest, output)
            self.assertEqual((output / 'keep').read_text(), 'evidence')

    def test_helper_version_drift_refuses_before_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, _ = self.fixture(root)
            (source / 'core/storage.py').write_text('# changed\n')
            trial.seal(source)
            digest = hashlib.sha256((source / 'bundle-lock.json').read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'helper versions differ'):
                trial.build(source, digest, root / 'output')
            self.assertFalse((root / 'output').exists())


if __name__ == '__main__':
    unittest.main()
