"""Copy one checksum-reviewed event bundle into a fresh root-owned native stage.

Installs files only. Never starts services, opens ports or allocates storage.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import stat
import sys
from pathlib import Path

BASE=Path('/opt/silverhill-events')


def verify(source):
    if source.is_symlink():raise ValueError('Linked source refused')
    lock=json.loads((source/'bundle-lock.json').read_text())
    files={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and p!=source/'bundle-lock.json'}
    if set(lock)!=files:raise ValueError('Missing/unlisted install files')
    for rel,digest in lock.items():
        p=source/rel
        if Path(rel).is_absolute() or '..' in Path(rel).parts or p.is_symlink() \
                or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Install checksum/path differs')
    if any(p.is_symlink() for p in source.rglob('*')):raise ValueError('Linked bundle member refused')


def install(source,expected_host):
    source=Path(source)
    if sys.platform!='linux' or os.geteuid()!=0 or socket.gethostname()!=expected_host:
        raise ValueError('Use root on the explicitly reviewed Linux host')
    if not re.fullmatch('silverhill-event-[a-z0-9-]{1,40}',source.name):raise ValueError('Invalid project name')
    verify(source)
    for p in (BASE.parent,*BASE.parent.parents):
        info=p.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise ValueError('Untrusted install parent')
    if not BASE.exists():BASE.mkdir(mode=0o700)
    info=BASE.lstat()
    if BASE.is_symlink() or info.st_uid!=0 or info.st_mode&0o077:raise ValueError('Event root must be private to root')
    target=BASE/source.name
    if target.exists() or target.is_symlink():raise ValueError('Existing installation preserved; no overwrite/retry fallback')
    shutil.copytree(source,target)
    for p in (target,*target.rglob('*')):
        p.chmod(0o755 if p.is_dir() or p.name=='checker.py' else 0o644)
    target.chmod(0o700);(target/'.env').chmod(0o600)
    verify(target)
    return {'status':'installed-files-only','stage':str(target),'containers_started':False,'storage_allocated':False,'access_enabled':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--expected-host',required=True)
    a=p.parse_args();print(json.dumps(install(a.bundle,a.expected_host),indent=2))
