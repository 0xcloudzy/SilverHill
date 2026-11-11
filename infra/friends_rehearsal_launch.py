"""Install and supervise one explicit ten-team rehearsal; no host resize or downloads."""
import argparse
import importlib
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import time


def launch(bundle):
    sys.path.insert(0, str(bundle))
    multi = importlib.import_module('native_multi_service')
    friends = importlib.import_module('friends_rehearsal')
    compose = Path('/opt/silverhill-pilots/arm-game-20261108/rehearsal-940fabe22fea/bundle/tools/cli-plugins/docker-compose')
    plan, before = multi.preflight(bundle, 'hack0n2025-vm', compose)
    contract = friends.contract(bundle)
    allocation=60*(contract['source_mib']+contract['data_mib'])
    if plan['teams'] != list(range(1, 11)) or len(plan['services']) != 6 or plan['storage_allocation_mib'] != allocation:
        raise ValueError('Only the reviewed ten-team six-service storage plan is accepted')
    free = shutil.disk_usage('/var/lib')
    reserve = max(2*1024**3, free.total//10)
    if free.free-(allocation+576)*1024**2 < reserve:
        raise ValueError('Need '+str(allocation+576)+' MiB for team/session platform stores plus the host reserve')
    remaining = int(contract['hard_deadline_unix']-time.time())
    if not 3600 < remaining <= 3*24*3600:
        raise ValueError('The fixed friends access window is expired or outside the reviewed bound')
    for row in (1,):
        project = 'silverhill-event-friends-'+bundle.name.rsplit('-', 1)[1]+f'-s{row:02}'
        for path in (Path('/opt/silverhill-events')/project, Path('/var/lib/silverhill-event-platform')/project):
            if path.exists() or path.is_symlink():
                raise ValueError('Prior session files/storage exist; preserve and inspect')
    stage = multi.BASE/bundle.name
    if stage.exists() or stage.is_symlink():
        raise ValueError('Existing rehearsal preserved; use status instead of setup')
    multi.BASE.mkdir(mode=0o700, exist_ok=True)
    shutil.copytree(bundle, stage)
    multi.install_modes(stage, plan)
    multi.verify_bundle(stage)
    modules = multi.modules(stage)
    host = modules['rehearsal_host'].snapshot()
    token = stage.name.rsplit('-', 1)[1]
    state = dict(project=stage.name, unit='sh-multi-'+token, compose=str(compose), plan=plan,
        originals=before, images=multi.images(), host=host,
        module_plan=modules['rehearsal_host'].wireguard_plan(), expires_unix=contract['hard_deadline_unix'],
        seconds=remaining, phase='armed', owned_files={}, owned_dirs={}, namespaces={}, networks={}, accounts=[],
        keys={}, storage_retained=True, public_ports_opened=False)
    multi.write(stage/'state.json', state)
    cleanup = f'/usr/bin/python3 -I -B {stage}/friends_rehearsal.py cleanup --stage {stage}'
    multi.call(['systemd-run', '--unit', state['unit']+'-deadline', '--on-active='+str(remaining+180)+'s',
                '/usr/bin/systemctl', 'stop', state['unit']])
    try:
        multi.call(['systemd-run', '--unit', state['unit'], '--service-type=exec',
            '--property=RuntimeMaxSec='+str(remaining), '--property=TimeoutStopSec=600',
            '--property=KillMode=control-group', '--property=MemoryMax=1G', '--property=TasksMax=256',
            '--property=LimitFSIZE=infinity', '--property=ExecStopPost='+cleanup,
            '/usr/bin/python3', '-I', '-B', stage/'friends_rehearsal.py', 'worker', '--stage', stage])
    except BaseException:
        state['phase'] = 'launch-failed'
        multi.write(stage/'state.json', state)
        raise
    return {'status': 'setup-launched', 'stage': str(stage), 'unit': state['unit'], 'teams': 10,
        'devices_per_team': 2, 'team_storage_mib': allocation, 'future_platform_storage_mib': 576,
        'hard_expiry_ist': '2026-11-13 02:00 IST', 'scoring_started': False,
        'next': 'check status until ready-for-participants; download packs; start --minutes 60'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(launch(args.bundle.resolve()), indent=2))
