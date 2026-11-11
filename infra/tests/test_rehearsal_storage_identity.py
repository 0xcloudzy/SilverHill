import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import storage
import team_access
import workspace_shell


class SeparateRehearsalStorage(unittest.TestCase):
    def policy(self, namespace=None):
        p = dict(teams={})
        if namespace is not None:
            p['volume_namespace'] = namespace
        for team in ('1', '2'):
            slug = 'telemetry-hub'
            base = storage.volume_base(p, team, slug)
            p['teams'][team] = {slug: dict(container=f'silverhill-team{int(team):03}-{slug}',
                image='sha256:'+'a'*64, source_volume=base+'-source', data_volume=base+'-data')}
        return p

    def test_same_team_numbers_have_disjoint_fresh_volumes(self):
        old = self.policy()
        new = self.policy('r12abc')
        old_plan = storage.make_plan(old, 'old')
        new_plan = storage.make_plan(new, 'new', source_mib=16, data_mib=32)
        self.assertFalse({r['name'] for r in old_plan['volumes']} & {r['name'] for r in new_plan['volumes']})
        self.assertEqual(storage.total_mib(new_plan), 96)
        for team in ('1', '2'):
            self.assertEqual(team_access.target(new, team, 'telemetry-hub'), new['teams'][team]['telemetry-hub'])
            self.assertEqual(workspace_shell.mounts(new, team),
                {'/workspace/challenges/telemetry-hub': new['teams'][team]['telemetry-hub']['source_volume']})

    def test_old_or_other_team_volume_mapping_is_refused(self):
        p = self.policy('r12abc')
        for wrong in ('silverhill-team001-telemetry-hub-source', 'silverhill-team002-r12abc-telemetry-hub-source'):
            bad = copy.deepcopy(p)
            bad['teams']['1']['telemetry-hub']['source_volume'] = wrong
            for validate in (lambda: storage.make_plan(bad, 'new'),
                             lambda: team_access.target(bad, '1', 'telemetry-hub'),
                             lambda: workspace_shell.mounts(bad, '1')):
                with self.assertRaises(ValueError):
                    validate()

    def test_unsafe_namespace_and_smaller_than_reviewed_floor_refused(self):
        for namespace in ('../x', '', None, 'toolongnamespace'):
            if namespace in ('', None):
                continue
            with self.assertRaises(ValueError):
                self.policy(namespace)
        with self.assertRaises(ValueError):
            storage.make_plan(self.policy('r12abc'), 'new', source_mib=7, data_mib=8)
        accepted=storage.make_plan(self.policy('r12abc'), 'new', source_mib=8, data_mib=8, inodes=1024)
        self.assertEqual(storage.total_mib(accepted),32)


if __name__ == '__main__':
    unittest.main()
