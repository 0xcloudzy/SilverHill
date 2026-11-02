"""Freeze a fresh protected-reboot/DNS fixture; refuses existing archives."""
import hashlib
import io
import json
import tarfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREFIX='silverhill-guarded-reboot-20261102-1'


def build():
    files={name:(HERE.parent/name).read_text(encoding='utf-8-sig').replace('\r\n','\n').encode()
           for name in ['startup.py','storage.py','team_access.py','network_guard.py']}
    files.update({name:(HERE/name).read_text(encoding='utf-8-sig').replace('\r\n','\n').encode()
                  for name in ['run_reboot_pilot.py','run_storage_pilot.py','run_network_pilot.py',
                               'run_guarded_reboot.py','dns_probe.py','dns_containment.py']})
    files.update({name:(HERE/'prepared'/name).read_text(encoding='utf-8-sig').replace('\r\n','\n').encode()
                  for name in ['compose.yaml','access-policy.json']})
    files['manifest.json']=(json.dumps({name:hashlib.sha256(data).hexdigest() for name,data in files.items()},indent=2)+'\n').encode()
    output=HERE/(PREFIX+'.tar.gz')
    with output.open('xb') as destination:
        with tarfile.open(fileobj=destination,mode='w:gz',format=tarfile.USTAR_FORMAT) as archive:
            for name,data in files.items():
                member=tarfile.TarInfo(PREFIX+'/'+name);member.size=len(data);member.mode=0o644
                archive.addfile(member,io.BytesIO(data))
    print(json.dumps({'bundle':str(output),'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'files':len(files),'started':False}))


if __name__=='__main__':build()
