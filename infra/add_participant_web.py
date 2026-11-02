"""Add only the read-only participant proxy to an existing generated diagnostic."""
import argparse
import json
import shutil
from pathlib import Path
from generate import compose
from operate import project, run

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
args = parser.parse_args()
path, manifest, dc = project(args.project_dir)
definition = compose(manifest['teams'], manifest['project'], manifest['port'])['services']['participant-web']
config = path / 'compose.yaml'
document = json.loads(config.read_text())
if 'participant-web' in document['services'] and document['services']['participant-web'] != definition:
    raise SystemExit('An existing participant proxy differs; refusing to overwrite it.')
for name in ['participant-nginx.conf', 'public-proxy.inc']:
    target = path / 'config' / name
    if target.exists():
        if target.read_bytes() != (Path(__file__).parent / 'templates' / name).read_bytes():
            raise SystemExit('Existing participant configuration differs; refusing to overwrite it.')
    else:
        shutil.copyfile(Path(__file__).parent / 'templates' / name, target)
        target.chmod(0o644)
document['services']['participant-web'] = definition
config.write_text(json.dumps(document, indent=2) + '\n')
run(dc + ['config', '--quiet'])
run(dc + ['up', '-d', '--wait', 'participant-web'])
print(json.dumps({'participant_proxy': '10.78.0.20:8080', 'host_ports_published': False}))
