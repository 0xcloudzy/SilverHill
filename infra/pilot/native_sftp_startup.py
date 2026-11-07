"""Bounded native SFTP startup diagnostic; no SSH accounts, mounts or ports."""
import argparse
import hashlib
import json
import os
import platform
import secrets
import subprocess
from pathlib import Path

DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock']
IMAGE = 'sha256:c5f12e3dd4a73e8954816518f6a5c8b780cc48701d6fe5ec36155a9aa864011d'
LABEL = 'silverhill.sftp-startup-diagnostic'
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}
GUEST = r'''
import json,os,pwd,select,signal,struct,subprocess,time
signal.alarm(20)
assert os.getuid()==1000 and pwd.getpwuid(1000).pw_uid==1000
server='/usr/local/libexec/sftp-server'
query=subprocess.run([server,'-Q','requests'],capture_output=True,timeout=5)
command=[server,'-e','-l','ERROR','-u','077','-d','/tmp',
         '-P','symlink,hardlink,copy-data,users-groups-by-id']
proc=subprocess.Popen(['python','-I','-B','-c',
    'import subprocess,sys;subprocess.run(sys.argv[1:],timeout=5,check=True)',*command],
    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
raw=b''
try:
    proc.stdin.write(struct.pack('>IBI',5,1,3));proc.stdin.flush()
    deadline=time.monotonic()+4
    while len(raw)<4 or len(raw)<struct.unpack('>I',raw[:4])[0]+4:
        remaining=deadline-time.monotonic()
        if remaining<=0 or not select.select([proc.stdout],[],[],remaining)[0]:
            raise TimeoutError('No SFTP version packet before deadline')
        chunk=os.read(proc.stdout.fileno(),4096)
        if not chunk:break
        raw+=chunk
        if len(raw)>65536:raise ValueError('Oversized SFTP reply')
    proc.stdin.close();proc.stdin=None
    extra,error=proc.communicate(timeout=3);raw+=extra
except (OSError,TimeoutError,ValueError,subprocess.TimeoutExpired) as failure:
    proc.kill();extra,error=proc.communicate(timeout=2);raw+=extra
    error+=('\nDiagnostic: '+str(failure)).encode()
valid=len(raw)>=9 and raw[4]==2 and struct.unpack('>I',raw[5:9])[0]==3 \
    and struct.unpack('>I',raw[:4])[0]==len(raw)-4
print(json.dumps(dict(uid=os.getuid(),query_returncode=query.returncode,
    query_stderr=query.stderr.decode(errors='replace')[:2000],
    protocol_returncode=proc.returncode,version_packet_valid=valid,
    protocol_stdout_hex=raw[:1024].hex(),
    protocol_stderr=error.decode(errors='replace')[:4000])))
'''


def call(args, **kwargs):
    return subprocess.run(DOCKER + args, capture_output=True, text=True, env=ENV,
                          timeout=kwargs.pop('timeout', 15), check=kwargs.pop('check', True), **kwargs)


def inventory():
    return sorted(call(['ps', '-a', '--no-trunc', '--format', '{{.ID}} {{.State}}']).stdout.splitlines())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-host', required=True)
    args = parser.parse_args()
    if os.geteuid() != 0 or platform.node() != args.expected_host or platform.machine() not in ('aarch64', 'arm64'):
        raise ValueError('Expected root on the named native ARM host')
    original = inventory()
    if len(original) != 46 or call(['ps', '-q']).stdout.strip():
        raise ValueError('Expected exactly 46 stopped originals; no diagnostic started')
    image = json.loads(call(['image', 'inspect', IMAGE]).stdout)[0]
    if image['Id'] != IMAGE or image['Architecture'] != 'arm64' or image['Os'] != 'linux' \
            or image['Config'].get('User') != '1000:1000' or image['Config'].get('Volumes'):
        raise ValueError('Candidate image profile differs')
    root = Path('/opt/silverhill-pilots/arm-workspace-20261107/reports')
    for path in (root, *root.parents):
        info = path.lstat()
        if path.is_symlink() or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Untrusted report directory')
    token = secrets.token_hex(8)
    name = 'silverhill-sftp-startup-' + token
    report_path = root / ('sftp-startup-' + token + '.json')
    report = dict(status='failed', scope='native server query and binary INIT only; no SSH or team mounts',
                  checks=[], failures=[], cleanup_errors=[], image=IMAGE,
                  script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    identity = None
    try:
        identity = call(['create', '--name', name, '--label', LABEL + '=' + token,
            '--runtime', 'runsc-workspace', '--network', 'none', '--user', '1000:1000',
            '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
            '--memory', '128m', '--memory-swap', '128m', '--cpus', '0.25', '--pids-limit', '64',
            '--restart', 'no', '--workdir', '/tmp', '--entrypoint', 'python', IMAGE,
            '-I', '-B', '-c', GUEST]).stdout.strip()
        result = call(['start', '--attach', identity], check=False, timeout=35)
        report.update(container_returncode=result.returncode, container_stderr=result.stderr[-4000:])
        try:
            report['startup'] = json.loads(result.stdout)
        except ValueError:
            report['container_stdout'] = result.stdout[-4000:]
            raise ValueError('Diagnostic did not return its startup record')
        if result.returncode or report['startup']['query_returncode'] or report['startup']['protocol_returncode'] \
                or not report['startup']['version_packet_valid']:
            raise ValueError('Native SFTP startup failed; retain exact stderr')
        report['checks'].append('native non-root server answers an actual SFTP v3 INIT under runsc-workspace')
        report['status'] = 'passed-native-sftp-startup-only'
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        report['failures'].append(type(error).__name__ + ': ' + str(error))
        if isinstance(error, subprocess.CalledProcessError): report['operation_stderr'] = error.stderr[-4000:]
    finally:
        try:
            # A create timeout can still have created our uniquely labelled container.
            found = call(['inspect', name], check=False)
            if found.returncode == 0:
                item = json.loads(found.stdout)[0]
                if item['Name'] != '/' + name or (item['Config'].get('Labels') or {}).get(LABEL) != token \
                        or item['Image'] != IMAGE or identity is not None and item['Id'] != identity:
                    raise ValueError('Diagnostic identity differs; preserve it for review')
                call(['rm', '--force', item['Id']])
            elif call(['ps', '-aq', '--filter', 'name=^/' + name + '$']).stdout.strip():
                raise ValueError('Could not inspect diagnostic container for cleanup')
            report['original_inventory_preserved'] = inventory() == original
            report['zero_running_containers'] = not call(['ps', '-q']).stdout.strip()
            if not report['original_inventory_preserved'] or not report['zero_running_containers']:
                raise ValueError('Final container inventory differs')
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            report['cleanup_errors'].append(str(error)); report['status'] = 'failed-cleanup'
        with report_path.open('x', encoding='utf-8') as output:
            os.chmod(report_path, 0o600); output.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2)); print('Report: ' + str(report_path))
    return 0 if report['status'] == 'passed-native-sftp-startup-only' else 1


if __name__ == '__main__':
    os.umask(0o077)
    try: raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print('STOPPED: ' + str(error)); raise SystemExit(1)
