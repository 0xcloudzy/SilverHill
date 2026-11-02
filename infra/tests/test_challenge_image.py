"""OCI store compatibility must still refuse foreign identities/layers/privileges."""
import copy
import sys
import unittest
from pathlib import Path

INFRA=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(INFRA));sys.path.insert(0,str(INFRA/'pilot'))
from image_identity import verify_image


class ImageIdentity(unittest.TestCase):
    def setUp(self):
        self.meta=dict(config_digest='sha256:'+'a'*64,index_digest='sha256:'+'b'*64,rootfs_diff_ids=['sha256:'+'c'*64])
        self.image=dict(Id=self.meta['index_digest'],RootFS={'Layers':self.meta['rootfs_diff_ids']},
                        Architecture='amd64',Config={'User':'1000:1000'})

    def test_classic_and_oci_store_ids_are_both_immutable_and_accepted(self):
        for value in [self.meta['index_digest'],self.meta['config_digest']]:
            self.image['Id']=value;self.assertEqual(verify_image(self.meta,self.image),value)

    def test_another_image_or_mutable_tag_is_refused(self):
        for value in ['example:latest','sha256:'+'d'*64]:
            self.image['Id']=value
            with self.assertRaises(ValueError):verify_image(self.meta,self.image)

    def test_changed_layers_refused_even_with_expected_reported_id(self):
        self.image['RootFS']['Layers']=['sha256:'+'e'*64]
        with self.assertRaises(ValueError):verify_image(self.meta,self.image)

    def test_implicit_volume_root_user_and_wrong_architecture_refused(self):
        for key,value in [('volume',{'/data':{}}),('user','0:0'),('arch','arm64')]:
            item=copy.deepcopy(self.image)
            if key=='volume':item['Config']['Volumes']=value
            elif key=='user':item['Config']['User']=value
            else:item['Architecture']=value
            with self.assertRaises(ValueError):verify_image(self.meta,item)
