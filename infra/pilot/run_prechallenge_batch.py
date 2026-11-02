"""Two new private protocol checks within one independently timed host session."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/silverhill-prechallenge-batch-20261102-1')


def main():
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Existing Linux host root session required')
    from run_storage_pilot import shutdown_window
    shutdown_window(Path('/run/systemd/shutdown/scheduled').read_text(),time.time())
    if STATE.exists():raise ValueError('Preserve previous batch; no automatic rerun')
    manifest=json.loads((HERE/'manifest.json').read_text())
    for name,digest in manifest.items():
        if Path(name).name!=name or hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Bundle checksum mismatch')
    STATE.mkdir(mode=0o700)
    report=dict(status='running',checks=[],cleanup_errors=[],stages={},started_unix=time.time())
    stages=[('access','run_access_pilot.py',['--edge-access'],Path('/var/lib/silverhill-access-edges-20261102-1/report.json')),
            ('submission','run_submission_probe.py',[],Path('/var/lib/silverhill-submission-probe-20261102-1/report.json'))]
    try:
        for label,script,args,output in stages:
            print('Starting private '+label+' checks.',flush=True)
            with (STATE/(label+'.log')).open('xb') as log:
                result=subprocess.run(['/usr/bin/timeout','--signal=TERM','--kill-after=30s','2m',
                    sys.executable,str(HERE/script),*args],stdout=log,stderr=subprocess.STDOUT,timeout=155)
            if not output.is_file():raise RuntimeError(label+' produced no structured cleanup report')
            observed=json.loads(output.read_text());report['stages'][label]=observed
            report['checks'] += [label+': '+value for value in observed['checks']]
            print(label+': '+observed['status']+'; '+str(len(observed['checks']))+' checks',flush=True)
            if observed.get('cleanup_errors') or not observed.get('original_running_containers_preserved'):
                report['cleanup_errors'] += observed.get('cleanup_errors',[])
                raise RuntimeError(label+' did not verify clean restoration; stopping dependent work')
            if result.returncode!=0 or observed['status']!='passed':
                raise RuntimeError(label+' failed; preserve evidence without repeating')
        report['status']='passed'
    except BaseException as error:
        report['status']='failed';report['failure']=type(error).__name__+': '+str(error)
    finally:
        report['finished_unix']=time.time();payload=json.dumps(report,indent=2)+'\n'
        (STATE/'report.json').write_text(payload)
        print('SILVERHILL_REPORT_BEGIN\n'+payload+'SILVERHILL_REPORT_END\nSILVERHILL_REPORT_SHA256='+hashlib.sha256(payload.encode()).hexdigest(),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
