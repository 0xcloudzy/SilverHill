"""Verify refusal paths preserve an existing rehearsal's clock/configuration."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from operate import project

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
path, manifest, dc = project(args.project_dir)
def clock():
    code = ('import django,json; django.setup(); '
        'from ctf_gameserver.web.scoring.models import GameControl; '
        'c=GameControl.get_instance(); print(json.dumps([c.current_tick,str(c.start),str(c.end)]))')
    return json.loads(subprocess.check_output(dc + ['exec', '-T', 'web', 'python', '-c', code]))
def hashes():
    return [hashlib.sha256((path/name).read_bytes()).digest() for name in ['.env', 'compose.yaml']]
initial_clock, initial_hashes = clock(), hashes()
odd = subprocess.run(dc + ['exec', '-T', 'web', 'python', '/demo/start_game.py', '--minutes', '15'], capture_output=True, text=True)
reset = subprocess.run(dc + ['exec', '-T', 'web', 'python', '/demo/start_game.py', '--minutes', '12'], capture_output=True, text=True)
reuse = subprocess.run([sys.executable, str(Path(__file__).parent/'generate.py'), '--teams', str(manifest['teams']),
                        '--out', str(path)], capture_output=True, text=True)
checks = dict(partial_final_round_rejected=odd.returncode!=0 and 'partial final tick' in odd.stderr,
    existing_clock_reset_rejected=reset.returncode!=0 and 'Refusing to reset' in reset.stderr,
    output_directory_reuse_rejected=reuse.returncode!=0 and 'FileExistsError' in reuse.stderr,
    clock_unchanged=clock()[1:]==initial_clock[1:], configuration_and_secrets_unchanged=hashes()==initial_hashes)
report = dict(passed=all(checks.values()), checks=checks)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
if not report['passed']:
    raise SystemExit(1)
