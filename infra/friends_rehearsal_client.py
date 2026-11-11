"""Download only this rehearsal's ten private team packs over verified SSH."""
import argparse
import getpass
import io
import json
from pathlib import Path
import re
import shlex
import tarfile
import paramiko


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    package = args.package.resolve()
    preparation = json.loads((package/'preparation-result.json').read_text())
    project = preparation['project']
    if not re.fullmatch('silverhill-rehearsal-multi-[0-9a-f]{12}', project):
        raise ValueError('Unexpected rehearsal identity')
    target = Path.home()/'SilverHill-Rehearsal-Packs'/project
    if target.exists():
        raise ValueError('Existing downloaded packs preserved: '+str(target))
    password = getpass.getpass('VM SSH/sudo password (not saved): ')
    ssh = paramiko.SSHClient()
    ssh.load_host_keys(str(Path.home()/'.ssh/known_hosts'))
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        ssh.connect('4.187.169.60', username='hackon0013', password=password,
                    look_for_keys=False, allow_agent=False, timeout=20)
        stage = '/opt/silverhill-pilots/'+project
        # One fixed read-only download. No shell interpolation of paths or credentials.
        code = "import json,sys;from pathlib import Path;p=Path("+repr(stage)+");r=json.loads((p/'worker-report.json').read_text());assert r['status']=='ready-for-participants';sys.stdout.buffer.write((p/'participant-packs.tar.gz').read_bytes())"
        words = ['sudo', '-S', '-p', '', '/usr/bin/python3', '-I', '-B', '-c', code]
        channel = ssh.get_transport().open_session(timeout=20)
        channel.settimeout(90)
        channel.exec_command(shlex.join(words))
        channel.sendall((password+'\n').encode())
        channel.shutdown_write()
        raw = channel.makefile('rb').read(4*1024**2+1)
        errors = channel.makefile_stderr('rb').read().decode(errors='replace')
        if channel.recv_exit_status() or len(raw)>4*1024**2:
            raise RuntimeError('Pack download failed: '+errors[-1200:])
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as source:
            members = source.getmembers()
            expected = {f'Team{n:02}.zip' for n in range(1, 11)}
            if len(members) != 10 or {r.name for r in members} != expected \
                    or any(not r.isfile() or r.size>1024**2 for r in members):
                raise ValueError('Unexpected private pack archive contents')
            target.mkdir(parents=True, exist_ok=False)
            for row in members:
                (target/row.name).write_bytes(source.extractfile(row).read())
        print(json.dumps({'status': 'downloaded-ten-private-team-packs', 'folder': str(target),
            'team_01': 'organizer', 'share': 'only the matching numbered ZIP with each team', 'credentials_printed': False}, indent=2))
    finally:
        password = None
        ssh.close()


if __name__ == '__main__':
    main()
