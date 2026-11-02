"""Export only redacted test reports/monitoring for download; excludes all private backups/keys."""
import argparse
import hashlib
import json
import os
import pwd
import shutil
from pathlib import Path
from operate import project

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
args = parser.parse_args()
path, _, _ = project(args.project_dir)
base = Path(__file__).resolve().parent.parent
destination = base/'exported-evidence'
destination.mkdir(mode=0o700, exist_ok=False)
sources = ['vpn-lab-result.json','vpn-integration-result.json','vpn-200-device-result.json',
    'vpn-revocation-result.json','vpn-restart-result.json','vpn-participant-web-result.json',
    'participant-web-result.json','scoring-benchmark-result.json','fault-test-result.json',
    'final-report.json','50c-final-report.json','guard-check-result.json']
for name in sources:
    source = base/name
    if source.is_file():
        json.loads(source.read_text())
        shutil.copyfile(source,destination/name)
for source in (path/'evidence').glob('monitor-*.jsonl'):
    shutil.copyfile(source,destination/source.name)
recovery = path.parent/'silverhill-rehearsal-recovered50b'/'recovery-result.json'
if recovery.is_file():
    shutil.copyfile(recovery,destination/'recovery-result.json')
hashes=[]
for file in destination.iterdir():
    hashes.append(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+file.name)
(destination/'SHA256SUMS').write_text('\n'.join(sorted(hashes))+'\n')
owner = pwd.getpwnam('ubuntu')
os.chown(destination,owner.pw_uid,owner.pw_gid)
for file in destination.iterdir():
    file.chmod(0o600)
    os.chown(file,owner.pw_uid,owner.pw_gid)
print(json.dumps({'redacted_evidence':str(destination),'files':len(hashes)}))
