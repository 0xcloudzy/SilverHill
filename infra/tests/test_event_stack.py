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

    def test_explicit_candidate_budget_does_not_change_default_or_accept_invalid_limits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=fixtures.EventPreparation().inputs(root,2);inputs=root/'inputs'
            event_prepare.prepare(*args,inputs)
            selected=root/'silverhill-event-small';event_stack.build(inputs,selected,database_mib=4096,static_mib=256)
            rows=event_prepare.read(selected/'platform-storage.json')['volumes']
            self.assertEqual([r['limit_mib'] for r in rows],[4096,256])
            default=root/'silverhill-event-default';event_stack.build(inputs,default)
            self.assertEqual(event_prepare.read(default/'platform-storage.json')['volumes'][0]['limit_mib'],8192)
            for db,static in ((True,256),(511,256),(16385,256),(4096,True),(4096,63),(4096,1025)):
                out=root/'silverhill-event-invalid'
                with self.subTest(db=db,static=static),self.assertRaises(ValueError):
                    event_stack.build(inputs,out,database_mib=db,static_mib=static)
                self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
