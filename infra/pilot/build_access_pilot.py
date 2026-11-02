"""Build a source-only manual pilot bundle. No networking, keys, Docker or AWS calls."""
import hashlib
import io
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(reset_diagnostic=False, reset_validation=False, disk_access=False, fault_access=False):
    if sum((reset_diagnostic, reset_validation, disk_access, fault_access)) > 1:
        raise ValueError('Choose only one pilot mode')
    sources = {name: HERE/'prepared'/name for name in
               ['compose.yaml', 'access-policy.json', 'team_access.py', 'ssh_gate.py', 'reset_source.py']}
    sources.update({'run_access_pilot.py': HERE/'run_access_pilot.py',
                    'index.html': HERE/'release/index.html',
                    'sshd-team-access.conf': HERE.parent/'templates/sshd-team-access.conf',
                    'sudoers-team-access': HERE.parent/'templates/sudoers-team-access'})
    # Always package current reviewed scripts, not potentially stale prepared copies.
    for name in ['team_access.py', 'ssh_gate.py', 'reset_source.py']:
        sources[name] = HERE.parent/name
    if disk_access or fault_access:
        sources.update({'storage.py': HERE.parent/'storage.py',
                        'run_storage_pilot.py': HERE/'run_storage_pilot.py'})
    if fault_access:
        import re
        from run_access_pilot import FAULT_HOST
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,20}', FAULT_HOST):
            raise ValueError('Invalid fault fixture storage host label')
        sources['access_faults.py'] = HERE/'access_faults.py'
    files = {}
    for name, path in sources.items():
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Invalid bundle input: {name}')
        files[name] = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n').encode()
    manifest = {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}
    files['manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    if fault_access:
        from run_access_pilot import FAULT_PREFIX
    prefix = (FAULT_PREFIX if fault_access else
              'silverhill-disk-access-20261102-1' if disk_access else
              'silverhill-reset-validation-20261102-1' if reset_validation else
              'silverhill-reset-diagnostic-20261102-1' if reset_diagnostic else 'silverhill-access-pilot')
    output = HERE/(prefix+'.tar.gz')
    if (reset_diagnostic or reset_validation or disk_access or fault_access) and output.exists():
        raise FileExistsError('Preserve the prepared diagnostic; use a reviewed fresh run rather than overwriting it')
    with tarfile.open(output, 'w:gz', format=tarfile.USTAR_FORMAT) as archive:
        for name, content in files.items():
            member = tarfile.TarInfo(prefix+'/'+name)
            member.size = len(content)
            member.mode = 0o644
            archive.addfile(member, io.BytesIO(content))
    print(json.dumps({'bundle': str(output), 'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                      'files': len(files), 'started': False}))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--reset-diagnostic', action='store_true')
    mode.add_argument('--reset-validation', action='store_true')
    mode.add_argument('--disk-access', action='store_true')
    mode.add_argument('--fault-access', action='store_true')
    args = parser.parse_args()
    build(reset_diagnostic=args.reset_diagnostic,reset_validation=args.reset_validation,disk_access=args.disk_access,
          fault_access=args.fault_access)
