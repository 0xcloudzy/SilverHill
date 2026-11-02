"""Bounded probes run only as the application user inside the disposable disk fixture."""
import errno
import json
import os
import sys
from pathlib import Path

STARTER = 'SilverHill bounded-storage fixture\n'


def markers(team, reset=False):
    assert Path('/workspace/index.html').read_text() == STARTER
    assert Path('/data/keep.txt').read_text() == f'data{team}'
    if reset:
        assert not Path('/workspace/edit.txt').exists()
    else:
        assert Path('/workspace/edit.txt').read_text() == f'edit{team}'
    return {'markers_retained': True}


def main(action, team):
    if not 1 <= team <= 3 or os.getuid() != 1000:
        raise ValueError('Expected fixture team and application UID 1000')
    if action == 'seed':
        Path('/workspace/index.html').write_text(STARTER)
        Path('/workspace/edit.txt').write_text(f'edit{team}')
        Path('/data/keep.txt').write_text(f'data{team}')
        return markers(team)
    if action in ('markers', 'reset-markers'):
        return markers(team, reset=action == 'reset-markers')
    if action == 'write-source':
        path = Path('/workspace/source-check.txt')
        with path.open('x') as output:
            output.write(f'source{team}')
        path.unlink()
        return {'source_writes': True}
    if action == 'write-neighbor':
        for folder in ('/workspace', '/data'):
            with (Path(folder) / 'neighbor-check.txt').open('x') as output:
                output.write(f'neighbor{team}')
            (Path(folder) / 'neighbor-check.txt').unlink()
        return {'neighbor_writes': True}
    if action == 'fill-blocks':
        failure = None
        written = 0
        with Path('/data/fill.bin').open('xb', buffering=0) as output:
            try:
                # The fixture filesystem is exactly 64 MiB. This loop cannot grow forever.
                while written < 80 * 1024 * 1024:
                    written += output.write(b'x' * (1024 * 1024))
                os.fsync(output.fileno())
            except OSError as error:
                failure = error.errno
        assert failure == errno.ENOSPC, f'Expected ENOSPC before bound; got {failure}'
        return {'enospc': True, 'written_bytes': written}
    if action == 'clean-blocks':
        Path('/data/fill.bin').unlink()
        return markers(team)
    if action == 'fill-inodes':
        folder = Path('/data/fill-inodes'); folder.mkdir()
        failure = None
        created = 0
        try:
            # The fixture has at most 512 inodes; ordinary empty files consume them.
            for number in range(1024):
                with (folder / str(number)).open('xb'):
                    pass
                created += 1
        except OSError as error:
            failure = error.errno
        usage = os.statvfs('/data')
        assert failure == errno.ENOSPC and usage.f_favail == 0
        assert usage.f_bavail * usage.f_frsize > 1024 * 1024, 'Block exhaustion is not an inode-limit test'
        return {'inode_enospc': True, 'files_created': created, 'available_inodes': usage.f_favail}
    if action == 'clean-inodes':
        folder = Path('/data/fill-inodes')
        for entry in folder.iterdir():
            entry.unlink()
        folder.rmdir()
        return markers(team)
    raise ValueError('Unknown fixture probe')


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1], int(sys.argv[2]))))
