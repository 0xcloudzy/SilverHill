import gzip
import hashlib
import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import legacy_backup_client as client
import legacy_backup_remote as remote


class BackupIntegrity(unittest.TestCase):
    def test_inventory_resume_refuses_any_started_or_different_snapshot_attempt(self):
        state = dict(session='same', phase='inventoried', snapshots=[], streams={})
        client.verify_inventory_resume(state, 'same')
        for changed in ({'session': 'different'}, {'phase': 'snapshotted'},
                        {'snapshots': [{'image': 'already-created'}]},
                        {'streams': {'images': {}}}, {'pending_snapshot': {'tag': 'pending'}}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                client.verify_inventory_resume({**state, **changed}, 'same')

    def channel(self, raw, receipt=b''):
        class Channel:
            def __init__(self): self.raw = raw; self.error = receipt; self.reads = 0
            def settimeout(self, value): pass
            def exec_command(self, value): self.command = value
            def sendall(self, value): pass
            def shutdown_write(self): pass
            def recv_stderr_ready(self): return bool(self.error)
            def recv_stderr(self, count): value, self.error = self.error, b''; return value
            def recv_ready(self): return bool(self.raw) and self.reads != 3
            def recv(self, count):
                value, self.raw = self.raw[:65536], self.raw[65536:]
                self.reads += 1
                return value
            def exit_status_ready(self): return True
            def recv_exit_status(self): return 0
            def close(self): pass
        channel = Channel()
        ssh = SimpleNamespace(get_transport=lambda: SimpleNamespace(open_session=lambda **kw: channel))
        return client.Remote(ssh, 'test-only-password', 'legacy-test', b'pass')

    def test_exit_status_before_final_json_bytes_does_not_truncate_metadata(self):
        expected = {'payload': 'x' * 500000, 'complete': True}
        sender = self.channel(json.dumps(expected).encode())
        self.assertEqual(sender.call('inventory'), expected)

    def test_exit_status_before_final_archive_bytes_still_drains_through_eof(self):
        raw = b'filesystem archive block' * 20000
        receipt = dict(name='images.tar.gz', sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        sender = self.channel(raw, ('SILVERHILL_STREAM ' + json.dumps(receipt) + '\n').encode())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'images.tar.gz'
            self.assertEqual(sender.call('images', path), receipt)
            self.assertEqual(path.read_bytes(), raw)

    def make(self, folder, corrupt=False, compressed=False):
        layer = b'filesystem layer with the stopped container writable changes'
        config = json.dumps({'rootfs': {'type': 'layers', 'diff_ids': ['sha256:' + hashlib.sha256(layer).hexdigest()]},
                             'architecture': 'arm64', 'os': 'linux', 'created': '2026-11-10T00:00:00Z',
                             'config': {'User': '1000:1000'}}).encode()
        identity = hashlib.sha256(config).hexdigest()
        stored = b'changed' if corrupt else layer
        if compressed: stored = gzip.compress(stored)
        layer_name = 'blobs/sha256/' + hashlib.sha256(stored).hexdigest() if compressed else 'layer/layer.tar'
        manifest = json.dumps([{'Config': identity + '.json', 'RepoTags': None, 'Layers': [layer_name]}]).encode()
        path = folder / 'images.tar.gz'
        with tarfile.open(path, 'w:gz') as tar:
            for name, data in [('manifest.json', manifest), (identity + '.json', config),
                               (layer_name, stored)]:
                member = tarfile.TarInfo(name); member.size = len(data); tar.addfile(member, io.BytesIO(data))
        return path, {'sha256:' + identity}

    def test_exact_saved_config_and_every_layer_are_verified(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder))
            result = client.archive_contents(path, expected_configs=identities)
            self.assertTrue(result['config_and_filesystem_layer_hashes_verified'])
            self.assertEqual(result['images'], 1)

    def test_compressed_oci_compatible_docker_layers_verify_plain_diff_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder), compressed=True)
            self.assertEqual(client.archive_contents(path, expected_configs=identities)['images'], 1)
            path, identities = self.make(Path(folder), compressed=True, corrupt=True)
            with self.assertRaisesRegex(ValueError, 'layer checksum'):
                client.archive_contents(path, expected_configs=identities)

    def test_exporter_id_normalization_requires_exact_runtime_and_filesystem(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder))
            with tarfile.open(path, 'r:gz') as archive:
                manifest = json.load(archive.extractfile('manifest.json'))
                config = json.load(archive.extractfile(manifest[0]['Config']))
            source = {'Id': 'sha256:' + 'f' * 64, 'Architecture': config['architecture'], 'Os': config['os'],
                      'Created': config['created'], 'Config': config['config'],
                      'RootFS': {'Type': 'layers', 'Layers': config['rootfs']['diff_ids']}}
            result = client.archive_contents(path, expected_images=[source])
            self.assertEqual(result['source_to_archive_config_id'][source['Id']], next(iter(identities)))
            source['Config']['User'] = '0:0'
            with self.assertRaisesRegex(ValueError, 'runtime configuration'):
                client.archive_contents(path, expected_images=[source])

    def test_inspection_empty_defaults_need_exact_archived_config_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder))
            with tarfile.open(path, 'r:gz') as archive:
                row = json.load(archive.extractfile('manifest.json'))[0]
                config = json.load(archive.extractfile(row['Config']))
            source = dict(Id=next(iter(identities)), Architecture=config['architecture'], Os=config['os'],
                          Created=config['created'], Config={**config['config'], 'Tty': False, 'WorkingDir': ''},
                          RootFS={'Type': 'layers', 'Layers': config['rootfs']['diff_ids']})
            result = client.archive_contents(path, expected_images=[source])
            self.assertEqual(result['empty_inspection_defaults_verified'], [source['Id']])
            source['Id'] = 'sha256:' + 'f' * 64
            with self.assertRaises(ValueError): client.archive_contents(path, expected_images=[source])
            source['Id'] = next(iter(identities))
            for field, value in (('Tty', True), ('WorkingDir', '/changed'), ('User', 'root')):
                changed = {**source, 'Config': {**source['Config'], field: value}}
                with self.subTest(field=field), self.assertRaises(ValueError):
                    client.archive_contents(path, expected_images=[changed])

    def test_changed_layer_or_missing_image_refuses(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder), corrupt=True)
            with self.assertRaisesRegex(ValueError, 'layer checksum'):
                client.archive_contents(path, expected_configs=identities)
            path, identities = self.make(Path(folder))
            with self.assertRaisesRegex(ValueError, 'configuration IDs'):
                client.archive_contents(path, expected_configs={'sha256:' + '0' * 64})

    def test_gzip_crc_is_checked_through_end_of_stream(self):
        with tempfile.TemporaryDirectory() as folder:
            path, identities = self.make(Path(folder))
            raw = bytearray(path.read_bytes()); raw[-8] ^= 1; path.write_bytes(raw)
            with self.assertRaises((gzip.BadGzipFile, EOFError, OSError)):
                client.archive_contents(path, expected_configs=identities)

    def test_data_roots_required_and_parent_path_refused_without_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'data.tar.gz'
            with tarfile.open(path, 'w:gz') as tar:
                member = tarfile.TarInfo('home/old'); member.type = tarfile.DIRTYPE; tar.addfile(member)
            self.assertEqual(client.archive_contents(path, roots=['home/old'])['members'], 1)
            with self.assertRaises(ValueError): client.archive_contents(path, roots=['home/missing'])
            with tarfile.open(path, 'w:gz') as tar:
                member = tarfile.TarInfo('../../escape'); member.size = 1; tar.addfile(member, io.BytesIO(b'x'))
            with self.assertRaisesRegex(ValueError, 'Unsafe'):
                client.archive_contents(path, roots=['home/old'])
            self.assertEqual(set(p.name for p in root.iterdir()), {'data.tar.gz'})

    def test_mount_and_image_set_order_are_normalized_without_changing_layers(self):
        a = [{'Id': 'x', 'Mounts': [{'Source': 'b'}, {'Source': 'a'}]}]
        b = [{'Id': 'x', 'Mounts': [{'Source': 'a'}, {'Source': 'b'}]}]
        self.assertEqual(remote.normalized(a), remote.normalized(b))
        self.assertEqual(a[0]['Mounts'][0]['Source'], 'b')
        first = [{'Id': 'x', 'RepoTags': ['b', 'a'], 'RootFS': {'Layers': ['a', 'b']}}]
        second = [{'Id': 'x', 'RepoTags': ['a', 'b'], 'RootFS': {'Layers': ['a', 'b']}}]
        self.assertEqual(remote.normalized_images(first), remote.normalized_images(second))
        second[0]['RootFS']['Layers'].reverse()
        self.assertNotEqual(remote.normalized_images(first), remote.normalized_images(second))

    def test_busy_container_inventory_refuses_before_snapshots(self):
        rows = [{'Id': str(n), 'Mounts': [], 'State': {'Running': n == 3}} for n in range(46)]
        with patch.object(remote, 'command', side_effect=[' '.join(str(n) for n in range(46)), json.dumps(rows)]):
            with self.assertRaisesRegex(ValueError, 'remain stopped'): remote.inventory()

    def test_unreviewed_mount_refuses_and_overlapping_roots_are_not_duplicated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve(); child = root / 'child'; child.mkdir()
            rows = [{'Mounts': [{'Source': str(root)}, {'Source': str(child)}]}]
            with self.assertRaisesRegex(ValueError, 'Unreviewed'): remote.mount_roots(rows)
            with patch.object(remote, 'ALLOWED', {str(root), str(child)}):
                self.assertEqual(remote.mount_roots(rows), [str(root)])

    @unittest.skipUnless(sys.platform == 'linux', 'Remote journal requires Linux O_NOFOLLOW')
    def test_server_stream_receipt_matches_exact_compressed_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            payload = b'filesystem archive bytes' * 900
            output = io.BytesIO(); errors = io.StringIO()
            child = SimpleNamespace(stdout=io.BytesIO(payload), wait=lambda **kw: 0, poll=lambda: 0)
            state = {'snapshots': [{'image': 'sha256:' + 'a' * 64}] * 46,
                     'original_images': [], 'streams': {}}
            with patch.object(remote, 'unchanged'), patch.object(remote.subprocess, 'Popen', return_value=child), \
                 patch.object(remote.sys, 'stdout', SimpleNamespace(buffer=output)), patch.object(remote.sys, 'stderr', errors):
                remote.stream(Path(folder), state, 'images')
            self.assertEqual(gzip.decompress(output.getvalue()), payload)
            receipt = json.loads(errors.getvalue().removeprefix('SILVERHILL_STREAM '))
            self.assertEqual(receipt['sha256'], hashlib.sha256(output.getvalue()).hexdigest())
            self.assertEqual(receipt['bytes'], len(output.getvalue()))

    def test_client_checksum_mismatch_keeps_partial_file_and_password_off_command(self):
        class Channel:
            def __init__(self): self.raw = b'archive'; self.error = b'SILVERHILL_STREAM {"name":"images.tar.gz","sha256":"wrong","bytes":7}\n'
            def settimeout(self, value): pass
            def exec_command(self, value): self.command = value
            def sendall(self, value): self.input = value
            def shutdown_write(self): pass
            def recv_stderr_ready(self): return bool(self.error)
            def recv_stderr(self, count): value, self.error = self.error, b''; return value
            def recv_ready(self): return bool(self.raw)
            def recv(self, count): value, self.raw = self.raw, b''; return value
            def exit_status_ready(self): return not self.raw
            def recv_exit_status(self): return 0
            def close(self): pass
        with tempfile.TemporaryDirectory() as folder:
            channel = Channel()
            ssh = SimpleNamespace(get_transport=lambda: SimpleNamespace(open_session=lambda **kw: channel))
            sender = client.Remote(ssh, 'local-test-password', 'legacy-test', b'pass')
            path = Path(folder) / 'images.tar.gz'
            with self.assertRaisesRegex(ValueError, 'checksum or byte count'):
                sender.call('images', path)
            self.assertFalse(path.exists())
            self.assertEqual(Path(str(path) + '.part').read_bytes(), b'archive')
            self.assertNotIn('local-test-password', channel.command)


if __name__ == '__main__': unittest.main()
