import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('image_cleanup',Path(__file__).parents[1]/'legacy_image_cleanup_remote.py')
cleanup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class ImageCleanupTests(unittest.TestCase):
    def setUp(self):
        self.state=dict(original_images=[dict(Id='old',RepoTags=['previous:latest'])],
                        snapshots=[dict(image='snapshot',tag='silverhill-legacy-backup:reviewed')])
        self.images={
            'old':dict(Id='old',RepoTags=['previous:latest'],RepoDigests=[],Config={'Labels':{}}),
            'snapshot':dict(Id='snapshot',RepoTags=['silverhill-legacy-backup:reviewed'],RepoDigests=[],Config={'Labels':{'silverhill.legacy-backup':cleanup.SESSION}}),
            'current':dict(Id='current',RepoTags=['silverhill-game:accepted'],RepoDigests=[],Config={'Labels':{}}),
        }

    def plan(self):
        with patch.object(cleanup,'command',return_value=SimpleNamespace(stdout='')),patch.object(cleanup,'inspect_all',return_value=self.images):
            return cleanup.plan(self.state)

    def test_only_backed_up_ids_are_candidates(self):
        value=self.plan()
        self.assertEqual({r['Id'] for r in value['targets']},{'old','snapshot'})
        self.assertEqual([r['Id'] for r in value['protected']],['current'])
        self.assertFalse(value['force']);self.assertFalse(value['global_prune'])

    def test_silverhill_alias_on_old_id_preserves_entire_image(self):
        self.images['old']['RepoTags'].append('silverhill-required:current')
        self.assertNotIn('old',{r['Id'] for r in self.plan()['targets']})

    def test_unreviewed_alias_is_preserved(self):
        self.images['old']['RepoTags'].append('another-event:current')
        self.assertNotIn('old',{r['Id'] for r in self.plan()['targets']})

    def test_snapshot_label_must_match_exact_backup(self):
        self.images['snapshot']['Config']['Labels']['silverhill.legacy-backup']='another-session'
        self.assertNotIn('snapshot',{r['Id'] for r in self.plan()['targets']})

    def test_any_existing_container_refuses_before_inspection(self):
        with patch.object(cleanup,'command',return_value=SimpleNamespace(stdout='a-live-or-stopped-container')),patch.object(cleanup,'inspect_all') as inspect:
            with self.assertRaises(ValueError):cleanup.plan(self.state)
            inspect.assert_not_called()

    def test_required_image_parent_chain_is_preserved(self):
        images={'app':{'Parent':'base'},'base':{'Parent':'runtime'},'runtime':{'Parent':''},'old':{'Parent':'old-base'},'old-base':{'Parent':''}}
        self.assertEqual(cleanup.image_keep_closure(images,{'app'}),{'app','base','runtime'})
        self.assertGreater(cleanup.depth(images,'old'),cleanup.depth(images,'old-base'))

    def test_silverhill_only_mode_preserves_pinned_untagged_images(self):
        self.images['untagged-required']=dict(Id='untagged-required',RepoTags=[],Config={'Labels':{}},Parent='')
        with patch.object(cleanup,'SILVERHILL_ONLY',True,create=True),patch.object(cleanup,'required_image_ids',return_value={'current','untagged-required'}):
            result=self.plan()
        self.assertEqual({r['Id'] for r in result['protected']},{'current','untagged-required'})
        self.assertEqual({r['Id'] for r in result['targets']},{'old','snapshot'})


if __name__=='__main__':
    unittest.main()
