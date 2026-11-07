"""Candidate transfer SSH configuration, frozen-helper and native-image import boundaries."""
import hashlib
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

INFRA=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_sftp_tests',INFRA/'pilot/native_workspace_transfer.py')
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)


class NativeWorkspaceTransfer(unittest.TestCase):
    def test_reused_image_must_retain_exact_identity_layers_platform_user_and_no_volumes(self):
        metadata=dict(config_id=native.IMAGE,archive_sha256=native.ARCHIVE_SHA,rootfs_layers=['sha256:'+'1'*64])
        image=dict(Id=native.IMAGE,Architecture='arm64',Os='linux',RootFS=dict(Layers=metadata['rootfs_layers']),
            Config=dict(User='1000:1000'))
        native.verify_image(image,metadata)
        for field,value in [('Id','sha256:'+'0'*64),('Architecture','amd64'),('Os','windows')]:
            bad=copy.deepcopy(image);bad[field]=value
            with self.assertRaises(ValueError):native.verify_image(bad,metadata)
        for field,value in [('User','0:0'),('Volumes',{'/data':{}})]:
            bad=copy.deepcopy(image);bad['Config'][field]=value
            with self.assertRaises(ValueError):native.verify_image(bad,metadata)
        bad=copy.deepcopy(image);bad['RootFS']['Layers']=[]
        with self.assertRaises(ValueError):native.verify_image(bad,metadata)
        for field in ('config_id','archive_sha256'):
            bad=dict(metadata);bad[field]='sha256:'+'0'*64
            with self.assertRaises(ValueError):native.verify_image(image,bad)

    def effective(self):
        return dict(port='22222',listenaddress='127.0.0.1:22222',forcecommand=native.FORCE,
            authenticationmethods='publickey',passwordauthentication='no',kbdinteractiveauthentication='no',
            permitrootlogin='no',permituserenvironment='no',permituserrc='no',permittty='yes',
            disableforwarding='yes',authorizedkeysfile='/etc/ssh/silverhill/%u',strictmodes='yes')

    def test_new_entry_requires_every_existing_effective_auth_and_forwarding_guard(self):
        values=self.effective();render=lambda d:'\n'.join(k+' '+v for k,v in d.items())
        native.verify_effective(render(values))
        for field,value in [('forcecommand','/bin/sh'),('listenaddress','0.0.0.0:22222'),
                ('disableforwarding','no'),('passwordauthentication','yes'),('strictmodes','no')]:
            bad=dict(values);bad[field]=value
            with self.assertRaises(ValueError):native.verify_effective(render(bad))

    def test_old_common_fixture_and_all_its_pinned_dependencies_stay_unchanged(self):
        common=native.load_common(INFRA/'pilot')
        faults=common.load_faults(INFRA/'pilot');faults.load_base(INFRA/'pilot')
        self.assertEqual(hashlib.sha256((INFRA/'ssh_gate.py').read_bytes()).hexdigest(),common.GATE_HASH)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'native_common_ssh.py').write_bytes(b'changed')
            with self.assertRaises(ValueError):native.load_common(root)

    def test_extra_code_manifest_refuses_change_and_unknown_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);files={}
            for name in native.EXTRA:
                raw=(INFRA/name).read_bytes();(root/name).write_bytes(raw);files[name]=hashlib.sha256(raw).hexdigest()
            (root/'transfer-manifest.json').write_text(json.dumps(dict(schema=1,files=files)))
            self.assertEqual(set(native.helpers(root)),native.EXTRA)
            (root/'team_transfer.py').write_bytes(b'changed')
            with self.assertRaises(ValueError):native.helpers(root)
            files['unreviewed.py']='a'*64
            (root/'transfer-manifest.json').write_text(json.dumps(dict(schema=1,files=files)))
            with self.assertRaises(ValueError):native.helpers(root)


if __name__=='__main__':unittest.main()
