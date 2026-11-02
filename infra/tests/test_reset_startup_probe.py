"""Offline regression checks for preserving resource evidence and avoiding false fixes."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('probe_reset_startup',
    Path(__file__).resolve().parents[1]/'pilot/probe_reset_startup.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ResetStartupProbe(unittest.TestCase):
    def test_cgroup_pressure_is_preserved_after_counters_or_usage_drop(self):
        summary = {}
        probe.merge_samples(summary, {'pids.current':'31','pids.events':'max 2',
                                     'memory.events':'oom 1\noom_kill 1'})
        probe.merge_samples(summary, {'pids.current':'0','pids.events':'max 0',
                                     'memory.events':'oom 0\noom_kill 0'})
        self.assertEqual(summary['pids.current'],'31')
        self.assertEqual(summary['pids.events'],'max 2')
        self.assertIn('oom_kill 1',summary['memory.events'])

    def test_only_complete_consistent_comparison_supports_the_hypothesis(self):
        cases = [dict(pids_limit=limit,start_exit=0 if limit==64 else 125,
                      source_restored=limit==64,unmounted_data_preserved=True) for limit in probe.CASES]
        self.assertIn('supports PID-limit hypothesis',probe.summarize(cases))
        self.assertIn('incomplete',probe.summarize(cases[:3]))
        cases[1]['unmounted_data_preserved'] = False
        self.assertIn('no confirmed cause',probe.summarize(cases))
        self.assertRaises(ValueError,probe.read_cgroup,'../../unrelated')


if __name__=='__main__':
    unittest.main()
