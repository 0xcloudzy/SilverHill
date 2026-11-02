"""Offline checks for the manual pilot's scope and effective SSH access boundary."""
import copy
import importlib.util
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import redirect_stdout
import io
from pathlib import Path

INFRA = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_access_pilot', INFRA/'pilot/run_access_pilot.py')
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class ManualPilotPreparation(unittest.TestCase):
    def test_disk_policy_requires_exact_storage_state_and_prevents_automatic_restart(self):
        policy = json.loads((INFRA/'pilot/prepared/access-policy.json').read_text())
        compose = json.loads((INFRA/'pilot/prepared/compose.yaml').read_text())
        updated, configuration = pilot.disk_policy(policy, compose)
        self.assertTrue(updated['storage_required'])
        self.assertEqual(updated['storage_state'], str(pilot.DISK_ROOT/'state.json'))
        self.assertEqual({service['restart'] for service in configuration['services'].values()}, {'no'})
        self.assertEqual(set(updated['teams']), {'1', '2', '3'})

    def test_ssh_options_pin_loopback_host_identity_and_only_force_tty_when_requested(self):
        normal = pilot.ssh_options(2)
        terminal = pilot.ssh_options(2, tty=True)
        self.assertIn('-T', normal); self.assertNotIn('-tt', normal)
        self.assertIn('-tt', terminal); self.assertNotIn('-T', terminal)
        self.assertIn('StrictHostKeyChecking=yes', normal)
        self.assertIn('IdentitiesOnly=yes', normal)
        self.assertEqual(normal[normal.index('-p')+1], '22222')

    def test_expected_refusal_requires_the_actual_reason_not_a_broken_ssh_connection(self):
        report = {'operation_errors': []}
        pilot.must_refuse(report, 'forward', SimpleNamespace(returncode=255, stdout='',
                            stderr='channel 0: open failed: administratively prohibited'), 'administratively prohibited')
        self.assertEqual(report['operation_errors'], [])
        for code, error in [(0, 'administratively prohibited'), (255, 'connection timed out')]:
            with self.assertRaises(RuntimeError):
                pilot.must_refuse(report, 'forward', SimpleNamespace(returncode=code, stdout='', stderr=error),
                                 'administratively prohibited')
        self.assertEqual(len(report['operation_errors']), 2)

    def test_reset_timeout_interrupt_exits_instead_of_trying_more_teams(self):
        calls = []
        def interrupted(team, request, payload=None):
            calls.append(team)
            raise InterruptedError('synthetic outer timeout')
        report = {}
        with self.assertRaises(InterruptedError):
            pilot.reset_diagnostic(report, interrupted, lambda team,path: 'starter', 'starter',
                                   lambda label: None, lambda team: {})
        self.assertEqual(calls, [1])
        self.assertEqual(report['reset_attempts'], [{'team': 1, 'cycle': 1, 'status': 'interrupted'}])

    def reset_fixture(self, failure_team=None):
        markers = {team: True for team in (1, 2, 3)}
        calls = []
        def ssh(team, request, payload=None):
            calls.append((team, request, payload))
            if request == 'reset-source probe':
                if team == failure_team:
                    raise RuntimeError('synthetic reset failure')
                markers[team] = False
            elif payload and payload.startswith('printf patch'):
                markers[team] = True
            elif payload and payload.startswith('cat marker.txt'):
                return f'patch{1 if sum(t == team and r == "reset-source probe" for t,r,p in calls) == 0 else 2}data{team}'
            elif payload and payload.startswith('test ! -e marker.txt'):
                return f'data{team}' if not markers[team] else ''
            return ''
        return ssh, calls

    def test_reset_diagnostic_preserves_failure_and_still_checks_other_teams(self):
        report = {}
        ssh, calls = self.reset_fixture(failure_team=2)
        with redirect_stdout(io.StringIO()), patch.object(pilot.time, 'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError, 'cycle 1'):
                pilot.reset_diagnostic(report, ssh, lambda team,path: 'starter', 'starter',
                                       lambda label: None, lambda team: {'fixture': True})
        self.assertEqual([x['status'] for x in report['reset_attempts']], ['passed', 'failed', 'passed'])
        self.assertEqual(report['reset_attempts'][1]['diagnostics'], {'fixture': True})
        self.assertEqual(sum(request == 'reset-source probe' for team,request,payload in calls), 3)
        sleep.assert_not_called()  # No second cycle or automatic retry after a failure.

    def test_successful_reset_diagnostic_requires_two_cycles_for_every_team(self):
        report = {}
        ssh, calls = self.reset_fixture()
        with patch.object(pilot.time, 'sleep') as sleep:
            pilot.reset_diagnostic(report, ssh, lambda team,path: 'starter', 'starter',
                                   lambda label: None, lambda team: {})
        self.assertEqual([(x['cycle'], x['team'], x['status']) for x in report['reset_attempts']],
                         [(cycle, team, 'passed') for cycle in (1,2) for team in (1,2,3)])
        sleep.assert_called_once_with(16)

    def test_reset_failure_keeps_the_cause_before_a_long_command_tail(self):
        cause = "python: cannot open file '/reset_source.py': example diagnostic only\n"
        result = SimpleNamespace(returncode=1, stdout='', stderr=cause+'command argument '*200)
        report = {}
        with self.assertRaisesRegex(RuntimeError, 'operation_errors'):
            pilot.check_ssh_result(report, 2, 'reset-source probe', result, True)
        detail = report['operation_errors'][0]
        self.assertEqual(detail['stderr'], result.stderr)
        self.assertEqual((detail['team'], detail['request'], detail['exit_code']), (2, 'reset-source probe', 1))
        oversized = cause+'middle '*10000+'END OF COMMAND'
        captured = pilot.diagnostic_text(oversized)
        self.assertTrue(captured.startswith(cause))
        self.assertTrue(captured.endswith('END OF COMMAND'))
        self.assertLess(len(captured), 16500)

    def test_only_disposable_three_team_fixture_can_be_enabled(self):
        policy = json.loads((INFRA/'pilot/prepared/access-policy.json').read_text())
        compose = json.loads((INFRA/'pilot/prepared/compose.yaml').read_text())
        original = copy.deepcopy(policy)
        updated, composition = pilot.pilot_policy(policy, compose)
        self.assertTrue(updated['participant_access_enabled'])
        for team in ('1', '2', '3'):
            selected = updated['teams'][team]['probe']
            self.assertEqual(selected['game_address'], f'10.180.{team}.2')
            self.assertEqual(composition['services'][selected['container']]['networks']['game']['ipv4_address'],
                             selected['game_address'])
        for mutation in ['extra_team', 'other_network', 'other_service']:
            bad = copy.deepcopy(original)
            if mutation == 'extra_team':
                bad['teams']['4'] = copy.deepcopy(bad['teams']['1'])
            elif mutation == 'other_network':
                bad['network'] = 'silverhill-production-game'
            else:
                bad['teams']['1']['notes'] = bad['teams']['1'].pop('probe')
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                pilot.pilot_policy(bad, copy.deepcopy(compose))

    def test_effective_sshd_must_enforce_every_access_restriction(self):
        restrictions = {'forcecommand': '/opt/silverhill/ssh_gate.py',
                        'passwordauthentication': 'no', 'kbdinteractiveauthentication': 'no',
                        'disableforwarding': 'yes', 'permituserrc': 'no',
                        'permituserenvironment': 'no', 'authenticationmethods': 'publickey',
                        'authorizedkeysfile': '/etc/ssh/silverhill/%u'}
        render = lambda values: '\n'.join(f'{key} {value}' for key, value in values.items())
        pilot.effective_ssh(render(restrictions))
        for key in restrictions:
            bad = dict(restrictions)
            del bad[key]
            with self.subTest(missing=key), self.assertRaises(RuntimeError):
                pilot.effective_ssh(render(bad))


if __name__ == '__main__':
    unittest.main()
