"""Assemble a fresh public site package from the pinned engine's static assets.

Offline only: starts no service and exposes no port. Never include an environment
file, credentials, private checker state or participant flag-ID feed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import public_site
import public_site_install


def build(static_root,out):
    static_root,out=Path(static_root),Path(out)
    if out.exists() or out.is_symlink():raise ValueError('Use a fresh package directory')
    files={}
    root=Path(__file__).resolve().parent
    for name in ('public_site.py','public_site_bridge.py','public_site_install.py'):
        files[name]=(root/name).read_bytes()
    for rel in public_site.ASSETS.values():
        source=static_root/rel.removeprefix('static/') if rel.startswith('static/') else root/'participant_ui'/rel
        if source.is_symlink() or not source.is_file():raise ValueError('Expected real public asset: '+str(source))
        files['assets/'+rel]=source.read_bytes()
    expected=b"service_node.querySelector('a').href += `#team-${team.id}-row`"
    if files['assets/static/scoreboard.js'].count(expected)!=1:
        raise ValueError('Native renderer version changed; review before exposing it')
    out.mkdir(parents=True,mode=0o700)
    for rel,raw in files.items():
        target=out/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    (out/'manifest.json').write_text(json.dumps({rel:hashlib.sha256(raw).hexdigest() for rel,raw in files.items()},indent=2)+'\n')
    public_site_install.verify(out)
    return {'status':'prepared-public-site-not-installed','files':len(files),'total_bytes':sum(map(len,files.values()))}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--static-root',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(build(args.static_root,args.out),indent=2))
