import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import legacy_rebase


class CleanupRebaseTests(unittest.TestCase):
    def setUp(self):
        self.ids = [format(i, '064x') for i in range(46)]
        self.receipt = dict(status='passed-exact-legacy-container-removal', removed=self.ids,
                            filesystem_deletions=[], all_images_preserved=True,
                            all_volumes_preserved=True, silverhill_resources_preserved=True,
                            bind_data_preserved=True)
        self.metadata = dict(session='legacy-20261110T143618Z-2f14698d',
                             containers=[dict(Id=i) for i in self.ids],
                             snapshots=[dict(tag='backup:'+str(i), image='sha256:'+format(i,'064x')) for i in range(46)])

    def namespace(self, proof):
        value = dict(hashlib=hashlib, json=json, re=re, Path=Path)
        exec(legacy_rebase.NATIVE, value)
        value['cleanup_baseline'] = lambda path: proof
        value['read'] = lambda path: {}
        value['images'] = lambda: []
        return value

    def test_actual_scope_and_metadata_are_bound(self):
        contract = legacy_rebase.baseline(self.receipt, self.metadata)
        self.assertEqual(contract['expected_originals'], [])
        changed = copy.deepcopy(self.metadata)
        changed['containers'][0]['Id'] = 'f'*64
        with self.assertRaises(ValueError):
            legacy_rebase.baseline(self.receipt, changed)

    def test_any_preservation_failure_refuses(self):
        for name in ('all_images_preserved','all_volumes_preserved','silverhill_resources_preserved','bind_data_preserved'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                legacy_rebase.baseline(dict(self.receipt, **{name:False}), self.metadata)
        with self.assertRaises(ValueError):
            legacy_rebase.baseline(dict(self.receipt, filesystem_deletions=['/opt/silverhill']), self.metadata)

    def test_new_container_after_empty_baseline_refuses(self):
        ns = self.namespace((self.metadata,self.receipt))
        ns['validate_originals'](Path('.'), [])
        with self.assertRaises(ValueError):
            ns['validate_originals'](Path('.'), [self.ids[0]+' silverhill-current exited'])

    def test_clean_post_cleanup_fixture_can_reuse_unchanged_inventory(self):
        ns=self.namespace((self.metadata,self.receipt))
        ns['images']=lambda:['silverhill-game:accepted sha256:'+'a'*64]
        old=dict(originals=[],images=ns['images']())
        self.assertTrue(ns['prior_inventory_matches'](Path('.'),old,[]))

    def test_without_explicit_proof_legacy_guard_is_retained(self):
        ns = self.namespace(None)
        rows = [i+' old-container-'+str(n)+' exited' for n,i in enumerate(self.ids)]
        ns['validate_originals'](Path('.'), rows)
        with self.assertRaises(ValueError):
            ns['validate_originals'](Path('.'), [])

    def test_only_exact_backup_snapshot_additions_are_allowed(self):
        ns = self.namespace((self.metadata,self.receipt))
        previous = ['silverhill-game:accepted sha256:'+'a'*64]
        old = dict(originals=[i+' old exited' for i in self.ids], images=previous)
        extra = self.metadata['snapshots'][0]
        ns['images'] = lambda: previous + [extra['tag']+' '+extra['image']]
        self.assertTrue(ns['prior_inventory_matches'](Path('.'),old,[]))
        ns['images'] = lambda: previous + ['unreviewed:tag sha256:'+'b'*64]
        self.assertFalse(ns['prior_inventory_matches'](Path('.'),old,[]))

    def test_hidden_dangling_parent_requires_exact_inspection(self):
        from types import SimpleNamespace
        identity='sha256:'+'c'*64
        self.metadata['original_images']=[dict(Id=identity)]
        ns=self.namespace((self.metadata,self.receipt))
        old=dict(originals=[i+' old exited' for i in self.ids],images=['<none>:<none> '+identity])
        ns['images']=lambda: []
        ns['docker']=lambda *args: SimpleNamespace(stdout=json.dumps([dict(Id=identity)]))
        self.assertTrue(ns['prior_inventory_matches'](Path('.'),old,[]))
        ns['docker']=lambda *args: SimpleNamespace(stdout=json.dumps([dict(Id='sha256:'+'d'*64)]))
        self.assertFalse(ns['prior_inventory_matches'](Path('.'),old,[]))

    def test_image_cleanup_receipt_binds_exact_protected_tags(self):
        from types import SimpleNamespace
        identity='sha256:'+'a'*64
        image=dict(Id=identity,tags=['silverhill-game:accepted'],digests=[])
        receipt=dict(status='passed-exact-silverhill-image-retention',metadata_sha256=legacy_rebase.canonical(self.metadata),
                     silverhill_resources_preserved=True,volumes_preserved=True,filesystem_deletions=[],
                     remaining_image_ids=[identity],protected_images=[image])
        result=legacy_rebase.baseline(self.receipt,self.metadata,[receipt])
        self.assertEqual(result['image_cleanup_receipts'][0]['filename'],'silverhill-image-cleanup.json')
        ns=self.namespace((self.metadata,self.receipt))
        ns['read']=lambda path:result
        rows=[dict(Id=identity,RepoTags=image['tags'],RepoDigests=[])]
        ns['docker']=lambda *a:SimpleNamespace(stdout=identity if a[1]=='ls' else json.dumps(rows))
        old=dict(originals=[i+' old exited' for i in self.ids],images=['obsolete:tag sha256:'+'f'*64])
        self.assertTrue(ns['prior_inventory_matches'](Path('.'),old,[]))
        rows[0]['RepoTags']=['changed:tag']
        self.assertFalse(ns['prior_inventory_matches'](Path('.'),old,[]))
        ns['images'] = lambda: []
        self.assertFalse(ns['prior_inventory_matches'](Path('.'),old,[]))


if __name__=='__main__':
    unittest.main()
