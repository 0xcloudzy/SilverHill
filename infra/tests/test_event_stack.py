import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import event_stack
import event_prepare
import test_event_prepare as fixtures


class Platform(unittest.TestCase):
    def test_persistent_guarded_candidate_has_fixed_clock_and_declared_checkers(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=fixtures.EventPreparation().inputs(root,2);inputs=root/'inputs'
            event_prepare.prepare(*args,inputs);out=root/'silverhill-event-test'
            result=event_stack.build(inputs,out);cfg=event_prepare.read(out/'compose.yaml')
            self.assertFalse(result['deployment_enabled'])
            self.assertEqual(cfg['volumes']['pgdata'],{'external':True,'name':'silverhill-event-test-pgdata'})
            self.assertEqual(cfg['services']['db']['environment']['PGDATA'],'/var/lib/postgresql/data/pgdata')
            for role in cfg['services'].values():
                for mount in role.get('volumes',[]):
                    if isinstance(mount,dict) and mount.get('source') in ('pgdata','staticfiles'):
                        self.assertEqual(mount['volume'],{'nocopy':True})
            self.assertTrue(all(not s.get('ports') and s.get('restart')=='no' for s in cfg['services'].values()))
            self.assertNotIn('checker',cfg['services']);self.assertNotIn('proxy',cfg['services'])
            self.assertNotIn('team1',cfg['services'])
            self.assertIn('checker-alpha',cfg['services']);self.assertIn('checker-beta',cfg['services'])
            self.assertEqual(cfg['services']['submission']['command'][4],r'^10\.78\.(1|2)\.254$')
            self.assertIn("'start_utc'",event_stack.INITIALIZE)
            self.assertIn('Existing game state',event_stack.INITIALIZE)
            compile((out/'config/initialize.py').read_text(),'initialize.py','exec')
            self.assertTrue((out/'config/participant-ui/guide.html').exists())
            self.assertFalse((out/'config/participant-ui/scoreboard.html').exists())
            self.assertEqual(event_prepare.read(out/'platform-lock.json'),event_prepare.read(inputs/'platform-lock.json'))
            for rel,digest in event_prepare.read(out/'bundle-lock.json').items():
                import hashlib
                self.assertEqual(hashlib.sha256((out/rel).read_bytes()).hexdigest(),digest)
            with self.assertRaises(ValueError):event_stack.build(inputs,out)

    def test_tampered_input_refuses_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=fixtures.EventPreparation().inputs(root,2);inputs=root/'inputs'
            event_prepare.prepare(*args,inputs);(inputs/'roster.json').write_text('{}');out=root/'silverhill-event-test'
            with self.assertRaises(ValueError):event_stack.build(inputs,out)
            self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
