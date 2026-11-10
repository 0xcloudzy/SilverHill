import copy
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('legacy_cleanup', Path(__file__).parents[1] / 'legacy_cleanup_remote.py')
cleanup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class CleanupPlanTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(Id=str(i), Name='/old-' + str(i), State=dict(Running=False),
                          Config=dict(Image='previous-event', Labels={}), Mounts=[]) for i in range(46)]
        self.state = dict(containers=copy.deepcopy(self.rows))

    def command(self, *words):
        import json
        if words[:2] == ('ps', '-aq'):
            return '\n'.join(r['Id'] for r in self.rows)
        if words[0] == 'inspect':
            return json.dumps(self.rows)
        if words[:2] == ('image', 'ls'):
            return 'legacy-image\nsilverhill-image'
        if words[:2] == ('volume', 'ls'):
            return 'silverhill-data\nold-data'
        if words[:2] == ('network', 'ls'):
            return 'silverhill-net\nold-net'
        raise AssertionError('Unexpected mutation: ' + repr(words))

    def test_plan_preserves_all_noncontainer_resources(self):
        with patch.object(cleanup, 'run', self.command):
            plan = cleanup.plan(self.state)
        self.assertEqual(len(plan['remove_containers']), 46)
        self.assertEqual(plan['filesystem_deletions'], [])
        self.assertEqual(plan['image_deletions'], [])
        self.assertEqual(plan['volume_deletions'], [])
        self.assertIn('silverhill-image', plan['preserve_image_ids'])

    def test_running_old_container_refuses_entire_plan(self):
        self.rows[4]['State']['Running'] = True
        with patch.object(cleanup, 'run', self.command), self.assertRaises(ValueError):
            cleanup.plan(self.state)

    def test_changed_old_configuration_refuses(self):
        self.rows[2]['Config']['Labels']['new'] = 'changed'
        with patch.object(cleanup, 'run', self.command), self.assertRaises(ValueError):
            cleanup.plan(self.state)

    def test_silverhill_mount_refuses_even_if_frozen(self):
        self.rows[2]['Mounts'] = [dict(Source='/opt/silverhill/team001')]
        self.state['containers'] = copy.deepcopy(self.rows)
        with patch.object(cleanup, 'run', self.command), self.assertRaises(ValueError):
            cleanup.plan(self.state)

    def test_new_silverhill_container_is_preserved(self):
        self.rows.append(dict(Id='current', Name='/silverhill-live', State=dict(Running=True),
                              Config=dict(Image='silverhill-image', Labels={}), Mounts=[]))
        with patch.object(cleanup, 'run', self.command):
            plan = cleanup.plan(self.state)
        self.assertEqual(plan['preserve_containers'][0]['Id'], 'current')
        self.assertNotIn('current', plan['remove_containers'])

    def test_missing_original_refuses(self):
        self.rows.pop()
        with patch.object(cleanup, 'run', self.command), self.assertRaises(ValueError):
            cleanup.plan(self.state)

    def test_canonical_hash_ignores_json_pretty_printing(self):
        import json
        self.assertEqual(cleanup.signature(self.state), cleanup.signature(json.loads(json.dumps(self.state, indent=2))))


if __name__ == '__main__':
    unittest.main()
