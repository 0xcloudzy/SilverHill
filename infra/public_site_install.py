"""Install the independent public site as an unprivileged persistent host service.

No Docker resources, VPN changes, cloud rules or host power operations. A later
explicit link binds the organizer-only publisher to the real official event.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path('/opt/silverhill-public-site')
DATA = Path('/var/lib/silverhill-public-site')
UNIT = Path('/etc/systemd/system/silverhill-public-site.service')


def run(*words):
    return subprocess.run([str(x) for x in words],check=True,capture_output=True,text=True,timeout=60)


def unit_text(root=ROOT,data=DATA):
    root,data=Path(root).as_posix(),Path(data).as_posix()
    return f'''[Unit]
Description=SilverHill persistent public website
After=network.target
[Service]
Type=simple
DynamicUser=yes
User=silverhill-web
Group=silverhill-web
WorkingDirectory={root}
ExecStart=/usr/bin/python3 -I -B {root}/public_site.py serve --assets {root}/assets --data {data} --bind 0.0.0.0 --port 8080
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadOnlyPaths={root} {data}
MemoryMax=128M
TasksMax=64
CPUQuota=25%
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
[Install]
WantedBy=multi-user.target
'''


def verify(bundle):
    if bundle.is_symlink():raise ValueError('Linked bundle refused')
    lock=json.loads((bundle/'manifest.json').read_text())
    files={p.relative_to(bundle).as_posix() for p in bundle.rglob('*') if p.is_file() and p!=bundle/'manifest.json'}
    if files!=set(lock) or len(files)>40:raise ValueError('Missing/unlisted public site files')
    for rel,digest in lock.items():
        path=bundle/rel
        if Path(rel).is_absolute() or '..' in Path(rel).parts or path.is_symlink() \
                or path.stat().st_size>2*1024**2 or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Public site bundle checksum/path differs')
    if any(p.is_symlink() for p in bundle.rglob('*')):raise ValueError('Linked member refused')


def install(bundle):
    if sys.platform!='linux' or os.geteuid()!=0 or socket.gethostname()!='hack0n2025-vm':
        raise ValueError('Use organizer root on hack0n2025-vm')
    bundle=Path(bundle);verify(bundle)
    for path in (ROOT,DATA,UNIT):
        if path.exists() or path.is_symlink():raise ValueError('Existing installation preserved: '+str(path))
        if path.parent.is_symlink() or path.parent.stat().st_uid!=0 or path.parent.stat().st_mode&0o022:
            raise ValueError('Untrusted install parent')
    with socket.socket() as probe:probe.bind(('0.0.0.0',8080))
    shutil.copytree(bundle,ROOT)
    for path in (ROOT,*ROOT.rglob('*')):path.chmod(0o755 if path.is_dir() else 0o644)
    DATA.mkdir(mode=0o755);DATA.chmod(0o755)
    sys.path.insert(0,str(ROOT));import public_site
    public_site.configure(DATA,'2026-11-14T12:00:00+05:30','2026-11-14T17:00:00+05:30')
    UNIT.write_text(unit_text(),encoding='utf-8');UNIT.chmod(0o644)
    run('systemd-analyze','verify',UNIT)
    run('systemctl','daemon-reload');run('systemctl','enable','--now',UNIT.name)
    deadline=time.monotonic()+20
    while True:
        try:
            with urlopen('http://127.0.0.1:8080/',timeout=2) as response:
                if response.status==200:break
        except OSError:
            if time.monotonic()>deadline:raise ValueError('Website failed local readiness; inspect its journal, do not reinstall')
            time.sleep(.3)
    result={'status':'public-site-running-on-host','url':'http://4.187.169.60:8080/',
            'automatic_shutdown':False,'gameplay_started':False,'cloud_ingress_configured':False,
            'next':'Allow inbound TCP 8080 in Azure if not already allowed; verify from a laptop without VPN',
            'manual_stop':'sudo systemctl disable --now silverhill-public-site.service'}
    (ROOT/'install-result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def link(stage):
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Organizer root required')
    sys.path.insert(0,str(ROOT));import public_site_bridge as bridge
    stage=Path(stage)
    if stage.parent!=bridge.BASE or not re.fullmatch(r'silverhill-event-[a-z0-9-]{1,40}',stage.name):
        raise ValueError('Expected an explicit official event stage')
    bridge.trusted(stage);bridge.trusted(stage/'config/event-plan.json')
    schedule=json.loads((DATA/'schedule.json').read_text());clock=json.loads((stage/'config/event-plan.json').read_text())['schedule']
    if clock['start_unix']!=schedule['start'] or clock['end_unix']!=schedule['end']:
        raise ValueError('Official schedule does not match; rehearsal link refused')
    unit=UNIT.with_name('silverhill-score-publisher.service')
    if unit.exists():raise ValueError('Existing publisher preserved; inspect its current source first')
    unit.write_text(f'''[Unit]
Description=Publish official SilverHill results and freeze final scores
After=docker.service silverhill-public-site.service
[Service]
Type=simple
ExecStart=/usr/bin/python3 -I -B {ROOT}/public_site_bridge.py --data {DATA} --event-stage {stage} --watch
Restart=on-failure
RestartSec=5
MemoryMax=128M
TasksMax=64
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
''',encoding='utf-8')
    unit.chmod(0o644);run('systemd-analyze','verify',unit);run('systemctl','daemon-reload');run('systemctl','enable','--now',unit.name)
    return {'status':'official-event-linked','source':str(stage),'website_stops_automatically':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    setup=sub.add_parser('install');setup.add_argument('--bundle',type=Path,required=True)
    attach=sub.add_parser('link');attach.add_argument('--event-stage',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(install(args.bundle) if args.action=='install' else link(args.event_stage),indent=2))
