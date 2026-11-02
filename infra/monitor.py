"""Record bounded diagnostic evidence without application logs or flag contents."""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from operate import project, status

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
parser.add_argument('--minutes', type=int, default=20)
parser.add_argument('--interval', type=int, default=15)
args = parser.parse_args()
if not 1 <= args.minutes <= 310 or not 5 <= args.interval <= 60:
    parser.error('Use 1..310 minutes and 5..60 seconds')
os.umask(0o077)
path, manifest, dc = project(args.project_dir)
evidence = path / 'evidence'
evidence.mkdir(mode=0o700, exist_ok=True)
output = evidence / ('monitor-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.jsonl')
deadline = time.monotonic() + args.minutes * 60
with output.open('x') as stream:
    while time.monotonic() < deadline:
        try:
            report = status(dc)
            containers = subprocess.check_output(['docker', 'ps', '-aq', '--filter',
                f'label=com.docker.compose.project={manifest["project"]}'], text=True).split()
            report['containers'] = [json.loads(line) for line in subprocess.check_output(
                ['docker', 'stats', '--no-stream', '--format', '{{json .}}'] + containers,
                text=True).splitlines()] if containers else []
            report['container_health'] = [json.loads(line) for line in subprocess.check_output(
                ['docker', 'inspect', '--format',
                 '{"name":{{json .Name}},"restarts":{{.RestartCount}},"oom_killed":{{.State.OOMKilled}},"running":{{.State.Running}}}']
                + containers, text=True).splitlines()] if containers else []
            report['disk_free_bytes'] = shutil.disk_usage(path).free
            report['host_load_average'] = os.getloadavg()
            report['host_memory'] = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines()
                if line.startswith(('MemTotal:', 'MemAvailable:', 'SwapFree:')))
        except Exception as error:
            report = {'observed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      'monitor_error': str(error)}
        stream.write(json.dumps(report) + '\n')
        stream.flush()
        time.sleep(min(args.interval, max(0, deadline-time.monotonic())))
print(json.dumps({'evidence': str(output)}))
