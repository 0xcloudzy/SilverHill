"""Guard meaningful boundaries of the disposable native game fixture; no cloud access."""
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

INFRA = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_game_test', INFRA / 'pilot/native_game_stack.py')
game = importlib.util.module_from_spec(spec); spec.loader.exec_module(game)
sys.path.insert(0, str(INFRA))
import generate


class NativeGameStack(unittest.TestCase):
    project = 'silverhill-rehearsal-native-012345abcdef'

    def configuration(self):
        lock = dict(schema_version=1, architecture='arm64', images=game.IMAGES)
        return game.configure(generate.compose(2, self.project, game.PORT, lock), self.project, Path('/review/bundle'))

    def test_no_published_ports_internal_bridges_bounded_volumes_no_restarts(self):
        config = self.configuration()
        self.assertEqual(set(config['networks']), {'backend', 'game'})
        self.assertTrue(all(n['internal'] for n in config['networks'].values()))
        published = [p for s in config['services'].values() for p in s.get('ports', [])]
        self.assertEqual(published, [])
        self.assertEqual(set(config['volumes']), set(game.VOLUMES))
        for name, size in game.VOLUMES.items():
            self.assertEqual(config['volumes'][name]['driver_opts'], dict(type='tmpfs', device='tmpfs',
                o=f'size={size}m,mode=1777,nosuid,nodev'))
        self.assertEqual(sum(game.VOLUMES.values()), 896)
        for item in config['services'].values():
            self.assertEqual(item['restart'], 'no')
            self.assertEqual(item['pull_policy'], 'never')
            self.assertEqual(item['platform'], 'linux/arm64')
            self.assertIn('mem_limit', item)
            self.assertIn('cpus', item)
            self.assertIn('pids_limit', item)

    def test_apps_get_only_own_source_data_and_native_isolation(self):
        config = self.configuration()
        for team in (1, 2):
            spec = config['services'][f'team{team}']
            self.assertEqual(spec['image'], game.SERVICE)
            self.assertEqual(spec['runtime'], 'runsc')
            self.assertEqual(spec['user'], '1000:1000')
            self.assertTrue(spec['read_only'])
            self.assertEqual(spec['volumes'], [f't{team}source:/workspace', f't{team}data:/data'])
            self.assertEqual(spec['cap_drop'], ['ALL'])
            self.assertIn('no-new-privileges:true', spec['security_opt'])
            self.assertIn(game.SUPERVISOR, spec['command'])

    def test_checker_and_submit_use_exact_private_fixture_identity(self):
        services = self.configuration()['services']
        command = services['submission']['command']
        expression = command[command.index('--teamregex') + 1]
        self.assertEqual(expression, r'^10\.186\.(1|2)\.254$')
        self.assertIn('--service secretbin', services['checker']['command'][-1])
        self.assertIn('/review/bundle/challenge/checker.py:/challenge/checker.py:ro', services['checker']['volumes'])

    def test_cleanup_refuses_foreign_label_name_and_role(self):
        base = dict(Id='owned-id', Name='/' + self.project + '-web-1', Config={'Labels': {
            game.LABEL: self.project, 'com.docker.compose.project': self.project,
            'com.docker.compose.service': 'web'}})
        self.assertEqual(game.owned(base, 'container', self.project), 'owned-id')
        for key, value in [('Name', '/ctfd-db'), ('Config', {'Labels': {game.LABEL: 'other'}})]:
            bad = dict(base); bad[key] = value
            with self.assertRaises(ValueError): game.owned(bad, 'container', self.project)
        for kind in ('network', 'volume'):
            with self.assertRaises(ValueError):
                game.owned(dict(Name='old-database', Labels={game.LABEL: self.project}), kind, self.project)

    def test_cleanup_does_not_remove_object_with_unexpected_ownership(self):
        calls = []
        def fake(words, **kwargs):
            calls.append(words)
            if words[:2] == ['ps', '-aq']: return Mock(stdout='foreign-id\n')
            if words[:2] == ['container', 'inspect']:
                return Mock(stdout=json.dumps([dict(Id='foreign-id', Name='/old-db', Config={'Labels': {}})]))
            return Mock(stdout='')
        with patch.object(game, 'docker', side_effect=fake), patch.object(game, 'inventory', return_value=['old stopped']):
            errors = game.cleanup(self.project, ['old stopped'])
        self.assertEqual(len(errors), 1)
        self.assertFalse(any(words[0] == 'rm' for words in calls))

    def test_route_overlap_refused_but_default_and_nonoverlap_allowed(self):
        game.overlaps(['0.0.0.0/0', '172.17.0.0/16', '::/0'])
        for network in ('10.186.1.0/24', '10.185.0.1/32', '10.0.0.0/8'):
            with self.subTest(network=network), self.assertRaises(ValueError): game.overlaps([network])

    def test_bundle_hash_changed_file_and_links_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            names = {'helper.py'}
            raw = b'reviewed bytes'
            (root / 'helper.py').write_bytes(raw)
            manifest = json.dumps({'schema': 1, 'files': {'helper.py': hashlib.sha256(raw).hexdigest()}}).encode()
            (root / 'manifest.json').write_bytes(manifest)
            checksum = hashlib.sha256(manifest).hexdigest()
            with patch.object(game, 'FILES', names):
                self.assertEqual(game.bundle(root, checksum), {'helper.py': raw})
                (root / 'helper.py').write_bytes(b'changed')
                with self.assertRaises(ValueError): game.bundle(root, checksum)
                with self.assertRaises(ValueError): game.bundle(root, 'a' * 64)

    def test_wrong_host_refuses_before_payload_or_docker(self):
        with patch.object(game.sys, 'platform', 'linux'), patch.object(game.os, 'geteuid', return_value=0, create=True), \
                patch.object(game.platform, 'machine', return_value='aarch64'), \
                patch.object(game.socket, 'gethostname', return_value='other'), patch.object(game, 'docker') as docker:
            with self.assertRaises(ValueError): game.host_required('hack0n2025-vm')
        docker.assert_not_called()

    def test_compose_binary_requires_frozen_hash_and_native_elf_architecture(self):
        raw = bytearray(128); raw[:6] = b'\x7fELF\x02\x01'; raw[18:20] = b'\xb7\x00'
        with patch.object(game, 'COMPOSE_SHA', hashlib.sha256(raw).hexdigest()):
            game.verify_compose(raw)
            raw[-1] ^= 1
            with self.assertRaises(ValueError): game.verify_compose(raw)
        raw[18:20] = b'\x3e\x00'
        with patch.object(game, 'COMPOSE_SHA', hashlib.sha256(raw).hexdigest()):
            with self.assertRaises(ValueError): game.verify_compose(raw)

    def test_emergency_refuses_mismatched_project_before_signalling_or_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); stage = root/'rehearsal-012345abcdef'; stage.mkdir()
            (stage/'fixture-state.json').write_text(json.dumps(dict(project='another-project',
                originals=['old stopped']*46, pid=4321, start_ticks='1')))
            with patch.object(game, 'IMPORT', root), patch.object(game, 'trusted'), \
                    patch.object(game, 'stop_owner') as stop, patch.object(game, 'cleanup') as cleanup:
                with self.assertRaises(ValueError): game.emergency(stage)
            stop.assert_not_called(); cleanup.assert_not_called()

    def test_deadline_refuses_new_compose_action_and_web_has_explicit_config_path(self):
        pilot = game.Pilot(Path('/review'), self.project, self.configuration())
        pilot.deadline = 0
        with patch.object(game, 'call') as call:
            with self.assertRaises(TimeoutError): pilot.compose('up', '-d')
        call.assert_not_called()
        pilot.compose = Mock(return_value='ok')
        pilot.web('print(1)')
        self.assertIn("sys.path.insert(0,'/demo')", pilot.compose.call_args.args[-1])

    def test_http_probe_is_private_real_endpoint_and_refuses_arbitrary_path(self):
        pilot = game.Pilot(Path('/review'), self.project, self.configuration())
        pilot.web = Mock(return_value='{"teams":[1,2]}')
        self.assertEqual(pilot.participant_json('teams'), {'teams': [1, 2]})
        self.assertIn('http://participant-web:8080/competition/teams.json', pilot.web.call_args.args[0])
        with self.assertRaises(ValueError): pilot.participant_json('../../admin')

    def test_non_python_services_have_explicit_term_kill_lifetimes(self):
        services = self.configuration()['services']
        for name in ('db', 'participant-web'):
            self.assertEqual(services[name]['entrypoint'][:7], ['/usr/bin/timeout', '-s', 'TERM', '-k', '15', '540',
                'docker-entrypoint.sh' if name == 'db' else 'nginx'])

    @unittest.skipUnless(sys.platform == 'linux' and hasattr(os, 'pidfd_open'), 'Linux pidfd process ownership')
    def test_watchdog_signals_only_recorded_process_start_identity(self):
        child = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(20)'])
        try:
            start = Path(f'/proc/{child.pid}/stat').read_text().rsplit(')', 1)[1].split()[19]
            self.assertFalse(game.stop_owner({'pid': child.pid, 'start_ticks': start + '0'}))
            self.assertIsNone(child.poll())
            self.assertTrue(game.stop_owner({'pid': child.pid, 'start_ticks': start}))
            self.assertEqual(child.wait(timeout=4), -signal.SIGTERM)
        finally:
            if child.poll() is None: child.kill(); child.wait()


if __name__ == '__main__': unittest.main()
