import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rehearsal_score_report as report


class RehearsalScoreReport(unittest.TestCase):
    def source(self, stage, writers_running=False):
        roles = ['db', 'web', 'controller', 'submission', 'checker-alpha']
        events = []
        def query(stage, target, code):
            if not code.startswith('FINAL='):return '{"check_rows":[],"captures":0}'
            events.append('export')
            final = code.startswith('FINAL=True')
            return json.dumps({'start': 100., 'end': 200., 'final': final,
                'finalized': final, 'captures_closed': final,
                'html': '<html><head></head><body><table><tr id="team-template-row"></tr></table></body></html>',
                'scoreboard': {'tick': 4, 'teams': [], 'status-descriptions': {'0': 'OK'}}})
        def stop(stage, target, *args):
            events.extend(n for n in args if n in roles)
        rows = [{'State': {'Running': writers_running},
                 'Config': {'Labels': {'com.docker.compose.service': role}}} for role in roles]
        runtime = SimpleNamespace(owned=lambda: rows)
        fake = SimpleNamespace(current=lambda s: ({'start_unix': 100, 'end_unix': 200}, stage/'event'),
            multi=SimpleNamespace(identity=lambda s: {'compose': '/compose'},
                                  read=lambda p: {'services': {n: {} for n in roles}},
                                  write=lambda p, v: p.write_text(json.dumps(v))),
            platform=stop, query=query,
            load_event_runtime=lambda p: SimpleNamespace(Runtime=lambda *a: runtime))
        return fake, events

    def test_live_export_survives_finalization_and_final_is_immutable(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory); fake, events = self.source(stage)
            with patch.dict(sys.modules, {'friends_rehearsal': fake}), patch.object(report.time, 'time', return_value=150):
                self.assertEqual(report.record(stage)['status'], 'live-results-published')
            self.assertEqual(events, ['export'])
            events.clear()
            with patch.dict(sys.modules, {'friends_rehearsal': fake}), patch.object(report.time, 'time', return_value=200):
                self.assertEqual(report.record(stage, True)['status'], 'final-results-frozen')
                self.assertEqual(events, ['submission', 'controller', 'checker-alpha', 'export'])
                before = (stage/'scoreboard-report/final.json').read_bytes()
                self.assertEqual(report.record(stage, True)['status'], 'already-frozen')
                self.assertEqual((stage/'scoreboard-report/final.json').read_bytes(), before)
            self.assertEqual(len((stage/'scoreboard-history.jsonl').read_text().splitlines()), 2)

    def test_final_refused_while_scoring_writer_still_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory); fake, events = self.source(stage, True)
            with patch.dict(sys.modules, {'friends_rehearsal': fake}), patch.object(report.time, 'time', return_value=200):
                with self.assertRaisesRegex(ValueError, 'writers still running'):
                    report.record(stage, True)
            self.assertNotIn('export', events)
            self.assertFalse((stage/'scoreboard-report/final.json').exists())

    def test_prestart_waits_without_exporting_or_stopping_anything(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory); fake, events = self.source(stage)
            with patch.dict(sys.modules, {'friends_rehearsal': fake}), patch.object(report.time, 'time', return_value=99):
                self.assertEqual(report.record(stage)['status'], 'waiting-for-scoring-start')
            self.assertEqual(events, [])


if __name__ == '__main__':
    unittest.main()
