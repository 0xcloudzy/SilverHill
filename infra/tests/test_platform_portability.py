"""Offline native-platform, migration and existing-workload refusal tests."""
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generate
import host_preflight
import platform_images as pins
import startup
import storage
import team_access
import workspaces
from image_identity import verify_image


class Portability(unittest.TestCase):
    def fixtures(self, arch='arm64'):
        lock = dict(schema_version=1, architecture=arch,
                    images={role: 'sha256:'+str(n)*64 for n, role in enumerate(sorted(pins.ROLES), 1)})
        images = {role: dict(Id=value, Os='linux', Architecture=arch, Config={})
                  for role, value in lock['images'].items()}
        facts = dict(os='Linux', architecture=arch, docker_os='linux', docker_architecture=arch,
                     runtimes=['runc', 'runsc'], cgroup_version='2', tools={'wg': True},
                     disk_free_bytes=10*1024**3, disk_total_bytes=30*1024**3,
                     running_containers=['preserve-this'], existing_silverhill=False)
        return lock, images, facts

    def test_freeze_both_native_architectures_without_relaxing_identity(self):
        for arch in ('amd64', 'arm64'):
            lock, images, _ = self.fixtures(arch)
            self.assertEqual(pins.freeze(arch, {role: role for role in pins.ROLES}, images.__getitem__), lock)
            for role in pins.ROLES:
                bad = copy.deepcopy(images); bad[role]['Architecture'] = 'other'
                with self.assertRaises(ValueError): pins.verify_loaded(lock, bad, arch)
            with self.assertRaises(ValueError): pins.verify_loaded(lock, images, 'arm64' if arch=='amd64' else 'amd64')

    def test_refuse_mutable_pins_unknown_architecture_missing_role_and_implicit_reset_volume(self):
        lock, images, _ = self.fixtures()
        for mutation in ('tag', 'architecture', 'role', 'version'):
            bad = copy.deepcopy(lock)
            if mutation=='tag': bad['images']['app']='example:latest'
            elif mutation=='architecture': bad['architecture']='aarch64'
            elif mutation=='role': del bad['images']['reset']
            else: bad['schema_version']=True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): pins.validate(bad)
        for config in [{'Volumes': {'/data': {}}}, {'User': '1000:1000'}]:
            images['reset']['Config']=config
            with self.assertRaises(ValueError): pins.verify_loaded(lock, images, 'arm64')

    def test_arm_identity_requires_explicit_platform_and_native_host(self):
        meta = dict(config_digest='sha256:'+'a'*64, index_digest='sha256:'+'b'*64,
                    rootfs_diff_ids=['sha256:'+'c'*64], architecture='arm64', os='linux')
        info = dict(Id=meta['config_digest'], Architecture='arm64', Os='linux',
                    RootFS={'Layers': meta['rootfs_diff_ids']}, Config={'User': '1000:1000'})
        self.assertEqual(verify_image(meta, info, 'arm64'), info['Id'])
        with self.assertRaises(ValueError): verify_image(meta, info, 'amd64')
        del meta['architecture']
        with self.assertRaises(ValueError): verify_image(meta, info)

    def test_every_engine_component_uses_frozen_target_platform_and_no_pull(self):
        lock, _, _ = self.fixtures()
        compose = generate.compose(2, 'silverhill-rehearsal-arm', 19091, lock)
        for spec in compose['services'].values():
            self.assertEqual(spec['platform'], 'linux/arm64')
            self.assertEqual(spec['pull_policy'], 'never')
            self.assertIn(spec['image'], lock['images'].values())
        self.assertEqual(compose['services']['proxy']['ports'], ['127.0.0.1:19091:80'])

    def test_workspace_arm_reset_image_and_startup_policy_are_consistent(self):
        lock, _, _ = self.fixtures()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); roster = root/'roster.json'; specs = root/'services.json'
            roster.write_text(json.dumps({'teams':[{'team':1,'devices':1},{'team':2,'devices':1}]}))
            specs.write_text(json.dumps({'services':[dict(slug='fixture',image='sha256:'+'e'*64,
                command=['python','/workspace/server.py'],port=8080,memory_mib=128,cpus=.25)]}))
            with redirect_stdout(io.StringIO()):
                workspaces.prepare(roster, specs, root/'out', 'arm-host', 1, 2, lock)
            policy=json.loads((root/'out/access-policy.json').read_text())
            compose=json.loads((root/'out/compose.yaml').read_text())
            plan=json.loads((root/'out/storage-plan.json').read_text())
            self.assertFalse(policy['participant_access_enabled'])
            self.assertEqual(policy['reset_image'],lock['images']['reset'])
            startup.validate_project(policy,compose,plan,storage,team_access)
            next(iter(compose['services'].values()))['platform']='linux/amd64'
            with self.assertRaises(ValueError): startup.validate_project(policy,compose,plan,storage,team_access)

    def test_preflight_reports_existing_workloads_without_changing_them(self):
        lock, images, facts = self.fixtures()
        before=copy.deepcopy((lock, images, facts))
        report=host_preflight.assess(facts,lock,images)
        self.assertEqual(report['status'],'prerequisites-present-not-deployed')
        self.assertIn('Existing workloads',report['review'][0])
        self.assertEqual((lock,images,facts),before)

    def test_preflight_refuses_runtime_storage_platform_and_path_reuse(self):
        lock, images, facts = self.fixtures()
        facts.update(runtimes=['runc'],disk_free_bytes=1024,existing_silverhill=True,
                     docker_architecture='amd64',cgroup_version='1')
        report=host_preflight.assess(facts,lock,images,storage_mib=384)
        self.assertEqual(report['status'],'blocked')
        self.assertGreaterEqual(len(report['blockers']),5)

    def test_preflight_rejects_wrong_service_image_user_or_volume(self):
        lock, images, facts=self.fixtures()
        spec=dict(slug='fixture',image='sha256:'+'f'*64)
        item=dict(Id=spec['image'],Os='linux',Architecture='arm64',Config={'User':'1000:1000'})
        self.assertFalse(host_preflight.assess(facts,lock,images,[spec],{spec['image']:item})['blockers'])
        item['Config']['Volumes']={'/unexpected':{}}
        self.assertTrue(host_preflight.assess(facts,lock,images,[spec],{spec['image']:item})['blockers'])

    def test_startup_refuses_foreign_architecture_before_storage_or_network_changes(self):
        project=startup.Project.__new__(startup.Project)
        project.policy={'architecture':'arm64'}; project.storage=Mock(DOCKER=['docker'])
        with patch.object(startup,'trusted'),patch.object(startup.platform,'machine',return_value='x86_64'), \
             patch.object(project,'inspect') as inspect:
            with self.assertRaisesRegex(ValueError,'Host architecture'): project.start()
        project.storage.command.assert_not_called(); inspect.assert_not_called()

    def test_startup_verifies_actual_image_platform_and_reset_identity(self):
        lock, images, _=self.fixtures()
        service='sha256:'+'f'*64
        images['service']=dict(Id=service,Os='linux',Architecture='arm64',Config={'User':'1000:1000'})
        project=startup.Project.__new__(startup.Project); project.path=Path('/reviewed/project')
        project.policy=dict(architecture='arm64',reset_image=lock['images']['reset'],teams={'1':{'fixture':{'image':service}}})
        by_id={info['Id']:info for info in images.values()}
        project.storage=Mock(DOCKER=['docker'])
        project.storage.command.side_effect=lambda args: SimpleNamespace(stdout=json.dumps([by_id[args[-1]]]))
        with patch.object(startup,'trusted'),patch.object(startup.platform,'machine',return_value='aarch64'), \
             patch.object(Path,'exists',return_value=True):
            # The helper is loaded by an isolated module, so supply only its reviewed lock through disk IO.
            with patch.object(Path,'read_text',return_value=json.dumps(lock)):
                project.verify_platform()
                images['service']['Architecture']='amd64'
                with self.assertRaisesRegex(ValueError,'Loaded project image'): project.verify_platform()


if __name__ == '__main__':
    unittest.main()
