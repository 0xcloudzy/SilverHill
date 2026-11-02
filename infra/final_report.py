"""Save a redacted final diagnostic report; no flags, logs, credentials or checker state."""
import argparse
import json
import subprocess
from pathlib import Path
from operate import project, status

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project-dir', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
_, manifest, dc = project(args.project_dir)
report = status(dc)
code = '''import django,json; django.setup()
from django.db.models import Count
from ctf_gameserver.web.scoring.models import CheckerTask,StatusCheck
print(json.dumps({'per_tick':list(StatusCheck.objects.values('task__tick','status').annotate(count=Count('id')).order_by('task__tick','status')),
'tasks_without_status':CheckerTask.objects.filter(statuscheck__isnull=True).count()}))
'''
report.update(json.loads(subprocess.check_output(dc + ['exec', '-T', 'web', 'python', '-c', code])))
report['checker_restarts'] = int(subprocess.check_output(['docker', 'inspect', '--format', '{{.RestartCount}}',
                                                       manifest['project'] + '-checker-1']))
report['checker_memory_peak_bytes'] = int(subprocess.check_output(dc + ['exec', '-T', 'checker',
    'cat', '/sys/fs/cgroup/memory.peak']))
report['checker_memory_events'] = dict(line.split() for line in subprocess.check_output(
    dc + ['exec', '-T', 'checker', 'cat', '/sys/fs/cgroup/memory.events'], text=True).splitlines())
report['scope'] = 'bounded synthetic-service rehearsal; not final event readiness'
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
