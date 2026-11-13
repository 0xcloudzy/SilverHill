import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import event_prepare as event
import test_rehearsal_prepare as fixtures


class EventPreparation(unittest.TestCase):
    def test_namespaced_storage_and_private_participant_routes_are_frozen(self):
        import network_guard
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root,2);out=root/'candidate'
            event.prepare(*args,out,volume_namespace='e261114')
            policy=event.read(out/'access-policy.json');plan=event.read(out/'storage-plan.json')
            self.assertEqual(policy['volume_namespace'],'e261114')
            self.assertTrue(all('-e261114-' in row['name'] for row in plan['volumes']))
            network=dict(Id='a'*64,Options={},Name=policy['network'],Driver='bridge',Internal=True,
                         EnableIPv6=False,Labels={'silverhill.kind':'guarded-game'},
                         IPAM={'Config':[{'Subnet':'10.78.0.0/16','Gateway':'10.78.0.1'}]})
            guard=network_guard.configuration(policy,network,[])
            self.assertEqual(set(map(tuple,guard['participant_endpoints'])),
                             {('10.78.0.10',6666),('10.78.0.20',8080)})
            self.assertFalse(policy['participant_access_enabled'])
            self.assertTrue((out/'team_transfer.py').is_file())
            self.assertTrue((out/'transfer_gate.py').is_file())
            self.assertEqual(event.verify(out)['team_count'],2)

    def inputs(self,root,teams=104):
        args=fixtures.Preparation().inputs(root)
        Path(args[0]).write_text(json.dumps({'teams':[{'team':n,'devices':1} for n in range(1,teams+1)]}))
        settings=root/'settings.json'
        settings.write_text(json.dumps(dict(host='event-candidate',start='2026-11-14T12:00:00+05:30',
            end='2026-11-14T17:00:00+05:30',tick_seconds=120,shutdown_grace_seconds=1800,storage_budget_mib=39936)))
        return (*args,settings)

    def test_both_roster_sizes_generate_exact_mapping_with_access_disabled(self):
        for teams in (50,104):
            with self.subTest(teams=teams),tempfile.TemporaryDirectory() as d:
                root=Path(d);out=root/'candidate';args=self.inputs(root,teams)
                value=event.prepare(*args,out)
                self.assertEqual(value['application_containers'],teams*2)
                self.assertEqual(value['workspace_containers'],teams)
                self.assertEqual(value['storage_allocation_mib'],teams*2*6)
                self.assertEqual(value['storage_profile']['schema_version'],2)
                self.assertEqual(event.read(out/'storage-plan.json')['schema_version'],2)
                self.assertEqual(value['schedule']['scoring_rounds'],150)
                self.assertEqual(value['schedule']['start_utc'],'2026-11-14T06:30:00+00:00')
                self.assertFalse(value['deployment_enabled']);self.assertFalse(value['credentials_generated'])
                policy=event.read(out/'access-policy.json')
                self.assertFalse(policy['participant_access_enabled']);self.assertFalse(policy['workspace_access_enabled'])
                for row in value['checker_plan']:self.assertEqual(row['teams'],list(range(1,teams+1)))
                self.assertEqual(event.verify(out),value)
                shells=event.read(out/'workspace-compose.yaml')['services']
                self.assertTrue(all(str(value['schedule']['stop_deadline_unix']) in s['command'][-1] for s in shells.values()))

    def test_bad_window_offsets_ticks_or_budget_fail_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root);path=args[-1];original=event.read(path)
            mutations=[{'start':'2026-11-14T12:00:00'}, {'end':'2026-11-14T18:00:00+05:30'},
                       {'tick_seconds':119},{'tick_seconds':True},{'shutdown_grace_seconds':0},
                       {'storage_budget_mib':1247},{'storage_budget_mib':160*1024+1}]
            for mutation in mutations:
                value=copy.deepcopy(original);value.update(mutation);path.write_text(json.dumps(value));out=root/'candidate'
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):event.prepare(*args,out)
                self.assertFalse(out.exists())

    def test_full_roster_six_services_preserve_budget_and_target_counts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root)
            specs=event.read(args[1]);inputs=event.read(args[2]);settings=event.read(args[-1])
            for slug in ('gamma','delta','epsilon','zeta'):
                spec=copy.deepcopy(specs['services'][0]);spec['slug']=slug;specs['services'].append(spec)
                row=copy.deepcopy(inputs['challenges'][0]);row['slug']=slug;inputs['challenges'].append(row)
            settings['storage_budget_mib']=119808
            for path,value in ((args[1],specs),(args[2],inputs),(args[-1],settings)):Path(path).write_text(json.dumps(value))
            value=event.prepare(*args,root/'candidate')
            self.assertEqual(value['application_containers'],624)
            self.assertEqual(value['storage_allocation_mib'],3744)
            self.assertEqual(len(event.read(root/'candidate/storage-plan.json')['volumes']),1248)
            self.assertEqual(len(value['checker_plan']),6)

    def test_missing_checker_and_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root);out=root/'candidate';event.prepare(*args,out)
            before=(out/'event-lock.json').read_bytes()
            with self.assertRaises(ValueError):event.prepare(*args,out)
            self.assertEqual(before,(out/'event-lock.json').read_bytes())
            (root/'beta-checker.py').unlink()
            with self.assertRaises(ValueError):event.prepare(*args,root/'new')
            self.assertFalse((root/'new').exists())

    def test_tamper_and_nested_unlisted_lock_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root);out=root/'candidate';event.prepare(*args,out)
            extra=out/'nested/event-lock.json';extra.parent.mkdir();extra.write_text('{}')
            with self.assertRaises(ValueError):event.verify(out)
            extra.unlink();(out/'challenges/alpha/checker/checker.py').write_text('tampered')
            with self.assertRaises(ValueError):event.verify(out)

    def test_roster_above_confirmed_event_cap_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root,105)
            with self.assertRaisesRegex(ValueError,'104'):event.prepare(*args,root/'candidate')
            self.assertFalse((root/'candidate').exists())

    def test_native_checker_executable_modes(self):
        if sys.platform=='win32':self.skipTest('Native POSIX executable modes')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=self.inputs(root);out=root/'candidate';event.prepare(*args,out)
            self.assertEqual((out/'challenges/alpha/checker/checker.py').stat().st_mode&0o777,0o755)


if __name__=='__main__':unittest.main()
