"""Source-only bounded access/submission bundle; never creates AWS resources."""
import hashlib
import io
import json
import tarfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREFIX='silverhill-prechallenge-batch-20261102-1'


def build():
    sources={name:HERE/'prepared'/name for name in ['compose.yaml','access-policy.json']}
    sources.update({name:HERE.parent/name for name in ['team_access.py','ssh_gate.py','reset_source.py','storage.py']})
    sources.update({name:HERE/name for name in ['run_access_pilot.py','access_edges.py','run_storage_pilot.py',
        'run_submission_probe.py','run_prechallenge_batch.py']})
    sources.update({'index.html':HERE/'release/index.html',
        'sshd-team-access.conf':HERE.parent/'templates/sshd-team-access.conf',
        'sudoers-team-access':HERE.parent/'templates/sudoers-team-access'})
    files={name:path.read_text(encoding='utf-8-sig').replace('\r\n','\n').encode() for name,path in sources.items()}
    files['manifest.json']=(json.dumps({name:hashlib.sha256(data).hexdigest() for name,data in files.items()},indent=2)+'\n').encode()
    output=HERE/(PREFIX+'.tar.gz')
    with output.open('xb') as target:
        with tarfile.open(fileobj=target,mode='w:gz',format=tarfile.USTAR_FORMAT) as archive:
            for name,data in files.items():
                member=tarfile.TarInfo(PREFIX+'/'+name);member.size=len(data);member.mode=0o644
                archive.addfile(member,io.BytesIO(data))
    print(json.dumps(dict(bundle=str(output),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),files=len(files),started=False)))


if __name__=='__main__':build()
