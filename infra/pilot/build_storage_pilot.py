"""Build the source-only bounded-storage pilot. No AWS/Docker/mount calls."""
import hashlib
import io
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = 'silverhill-storage-pilot-20261102-1'


def build():
    output = HERE / (PREFIX + '.tar.gz')
    sources = {'storage.py': HERE.parent / 'storage.py',
               'reset_source.py': HERE.parent / 'reset_source.py',
               'run_storage_pilot.py': HERE / 'run_storage_pilot.py',
               'storage_probe.py': HERE / 'storage_probe.py'}
    files = {}
    for name, path in sources.items():
        if path.is_symlink() or not path.is_file():
            raise ValueError('Unexpected bundle input')
        files[name] = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n').encode('utf-8')
    files['manifest.json'] = (json.dumps({name: hashlib.sha256(data).hexdigest()
        for name, data in files.items()}, indent=2) + '\n').encode('utf-8')
    with output.open('xb') as destination:
        with tarfile.open(fileobj=destination, mode='w:gz', format=tarfile.USTAR_FORMAT) as archive:
            for name, data in files.items():
                info = tarfile.TarInfo(PREFIX + '/' + name); info.size = len(data); info.mode = 0o644
                archive.addfile(info, io.BytesIO(data))
    print(json.dumps(dict(bundle=str(output), sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                          files=len(files), allocation_mib=384, started=False)))


if __name__ == '__main__':
    build()
