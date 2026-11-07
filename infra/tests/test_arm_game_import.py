"""Import refusal/content/capacity guards; no Docker loads, cloud calls or host changes."""
import copy
import hashlib
import importlib.util
import io
import json
import os
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

INFRA = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('game_import_test', INFRA/'pilot/import_arm_game_images.py')
driver = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver)


class ArmGameImport(unittest.TestCase):
    def fixture(self, directory, extra_tag=False):
        roles, rows, configs = {}, [], {}
        for n, role in enumerate(sorted(driver.ROLES)):
            config = dict(architecture='arm64', os='linux', rootfs={'diff_ids':['sha256:'+'a'*64]},
                          config=dict(User='0:0', Volumes={}, Entrypoint=['python'], Cmd=[role]))
            raw = json.dumps(config).encode(); name=f'{n}.json'
            expected = dict(tag=f'silverhill-{role}:arm64-test', config_digest='sha256:'+driver.digest(raw),
                containerd_image_id='sha256:'+str(n+1)*64, rootfs_diff_ids=config['rootfs']['diff_ids'],
                user='0:0',volumes={},entrypoint=['python'],command=[role])
            roles[role]=expected;configs[name]=raw
            rows.append(dict(Config=name, RepoTags=[expected['tag']], Layers=[]))
        if extra_tag:rows[0]['RepoTags'].append('ctfd-db:old')
        configs['manifest.json']=json.dumps(rows).encode()
        archive=directory/driver.ARCHIVE
        with tarfile.open(archive,'w') as bundle:
            for name,raw in configs.items():
                entry=tarfile.TarInfo(name);entry.size=len(raw);bundle.addfile(entry,io.BytesIO(raw))
        metadata=dict(roles=roles,archive=driver.ARCHIVE,archive_sha256=driver.digest(archive.read_bytes()),
                      archive_bytes=archive.stat().st_size,architecture='arm64',os='linux')
        path=directory/driver.METADATA;path.write_text(json.dumps(metadata),encoding='utf-8')
        return metadata,dict(METADATA_SHA=driver.digest(path.read_bytes()),
            ARCHIVE_SHA=metadata['archive_sha256'],ARCHIVE_BYTES=metadata['archive_bytes'])

    def test_four_exact_configs_pass_and_loaded_store_ids_are_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);metadata,pins=self.fixture(root)
            with patch.multiple(driver,**pins):self.assertEqual(driver.bundle(root),metadata)
        expected=metadata['roles']['app']
        info=dict(Id=expected['config_digest'],Os='linux',Architecture='arm64',
                  RootFS={'Layers':expected['rootfs_diff_ids']},
                  Config=dict(User='0:0',Volumes={},Entrypoint=['python'],Cmd=['app']))
        driver.verify_image(info,expected)
        info['Id']=expected['containerd_image_id'];driver.verify_image(info,expected)

    def test_archive_corruption_is_not_loaded_or_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,pins=self.fixture(root);path=root/driver.ARCHIVE
            raw=bytearray(path.read_bytes());raw[-1]^=1;path.write_bytes(raw)
            with patch.multiple(driver,**pins),patch.object(driver,'command') as command:
                with self.assertRaisesRegex(ValueError,'checksum'):driver.bundle(root)
            command.assert_not_called()

    def test_incomplete_archive_and_changed_metadata_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,pins=self.fixture(root)
            with patch.multiple(driver,**pins):
                (root/driver.ARCHIVE).write_bytes(b'partial')
                with self.assertRaisesRegex(ValueError,'size'):driver.bundle(root)
                (root/driver.METADATA).write_bytes(b'{}')
                with self.assertRaisesRegex(ValueError,'metadata changed'):driver.bundle(root)

    def test_extra_old_tag_is_refused_even_with_reviewed_archive_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,pins=self.fixture(root,extra_tag=True)
            with patch.multiple(driver,**pins):
                with self.assertRaisesRegex(ValueError,'tag'):driver.bundle(root)

    def test_changed_image_platform_layers_id_and_root_profile_are_refused(self):
        expected=dict(config_digest='sha256:'+'a'*64,containerd_image_id='sha256:'+'b'*64,
            rootfs_diff_ids=['sha256:'+'c'*64],user='0:0',volumes={},entrypoint=['python'],command=['probe'])
        original=dict(Id=expected['config_digest'],Os='linux',Architecture='arm64',
            RootFS={'Layers':expected['rootfs_diff_ids']},
            Config=dict(User='0:0',Volumes={},Entrypoint=['python'],Cmd=['probe']))
        for key,value in [('Architecture','amd64'),('Id','sha256:'+'d'*64),('RootFS',{'Layers':[]}),
                ('Config',dict(User='1000:1000',Volumes={},Entrypoint=['python'],Cmd=['probe'])),
                ('Config',dict(User='0:0',Volumes={'/data':{}},Entrypoint=['python'],Cmd=['probe']))]:
            bad=copy.deepcopy(original);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):driver.verify_image(bad,expected)

    def test_capacity_leaves_expansion_temporary_space_and_host_reserve(self):
        total=30*1024**3;expected=2*driver.UNPACKED_BYTES+total//10
        self.assertEqual(driver.require_capacity(expected,total),expected)
        with patch.object(driver,'command') as command:
            with self.assertRaisesRegex(ValueError,'Insufficient'):driver.require_capacity(expected-1,total)
        command.assert_not_called()

    def test_preserve_old_ids_named_tags_and_container_states(self):
        before={'one old-db exited'};old={'ctfd-db:old sha256:a','<none>:<none> sha256:b'}
        # Giving a dangling image a new tag retains its content, not a loss of old state.
        after={'ctfd-db:old sha256:a','silverhill-new:version sha256:b'}
        driver.retained(before,before,old,after)
        for containers,images in [({'one old-db running'},after),(before,{'ctfd-db:old sha256:c'}),
                (before,{'ctfd-db:new sha256:a','silverhill-new:version sha256:b'})]:
            with self.assertRaises(ValueError):driver.retained(before,containers,old,images)

    def test_wrong_host_refuses_before_artifact_or_docker_access(self):
        with patch.object(sys,'argv',['import','--expected-host','hack0n2025-vm','--artifacts','/wrong']), \
                patch.object(driver.sys,'platform','linux'),patch.object(driver.os,'geteuid',return_value=0,create=True), \
                patch.object(driver.platform,'machine',return_value='aarch64'), \
                patch.object(driver.socket,'gethostname',return_value='other-host'), \
                patch.object(driver,'bundle') as bundle,patch.object(driver,'command') as command:
            with self.assertRaisesRegex(ValueError,'reviewed'):driver.main()
        bundle.assert_not_called();command.assert_not_called()

    @unittest.skipUnless(sys.platform=='linux','POSIX link handling')
    def test_symlink_and_hardlink_inputs_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/'file';p.write_bytes(b'public')
            link=root/'link';link.symlink_to(p)
            with self.assertRaises(ValueError):driver.regular(link)
            os.link(p,root/'second')
            with self.assertRaises(ValueError):driver.regular(p)


if __name__=='__main__':unittest.main()
