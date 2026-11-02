"""Probe allowed and denied participant routes from an organizer-owned game namespace."""
import argparse
import json
import subprocess
from pathlib import Path
from operate import project

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
_, _, dc = project(args.project_dir)
code = '''import json,urllib.request,urllib.error
checks={}
for path,expected in [('/',200),('/competition/scoreboard/',200),('/competition/scoreboard.json',200),
('/competition/teams.json',200),('/competition/status.json',200),('/static/admin/css/base.css',200),
('/admin/',403),('/auth/login/',403),('/internal/missing-checks.json',403),('/%61dmin/',403)]:
    try:
        with urllib.request.urlopen('http://10.78.0.20:8080'+path,timeout=5) as response: actual=response.status
    except urllib.error.HTTPError as error: actual=error.code
    checks[path]=actual==expected
try:
    urllib.request.urlopen(urllib.request.Request('http://10.78.0.20:8080/',data=b'x'),timeout=5)
except urllib.error.HTTPError as error: checks['write_method_rejected']=error.code==403
else: checks['write_method_rejected']=False
print(json.dumps({'passed':all(checks.values()),'checks':checks}))
'''
report = json.loads(subprocess.check_output(dc + ['exec', '-T', 'team1', 'python', '-c', code]))
report['scope'] = 'real participant proxy from a game container; public ingress remains closed'
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
if not report['passed']:
    raise SystemExit(1)
