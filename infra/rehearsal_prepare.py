"""Prepare a private multi-challenge review bundle. Offline; never calls Docker/clouds.

This is an input/storage/checker plan, not an approved native launch procedure.
Existing single-challenge pilots remain unchanged.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from platform_images import load as load_lock
from workspaces import prepare as prepare_workspaces, service_specs


def timing(play_seconds=3600, setup_seconds=300, cleanup_seconds=180, tick_seconds=120):
    values = (play_seconds, setup_seconds, cleanup_seconds, tick_seconds)
    if any(type(n) is not int for n in values):
        raise ValueError('Timing values must be whole seconds')
    if not 600 <= play_seconds <= 7200 or not 60 <= setup_seconds <= 900 \
            or not 60 <= cleanup_seconds <= 600 or not 30 <= tick_seconds <= 300 \
            or play_seconds % tick_seconds:
        raise ValueError('Use a bounded session containing complete scoring ticks')
    return dict(play_seconds=play_seconds, setup_seconds=setup_seconds,
                cleanup_seconds=cleanup_seconds, tick_seconds=tick_seconds,
                fixture_hard_deadline_seconds=sum(values[:3]),
                scoring_rounds=play_seconds // tick_seconds)


def read_inputs(path, specifications):
    document = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(document, dict) or set(document) != {'challenges'} \
            or not isinstance(document['challenges'], list):
        raise ValueError('Expected exactly a challenges list')
    by_slug, contents = {}, {}
    for row in document['challenges']:
        if not isinstance(row, dict) or set(row) != {'slug', 'release', 'checker'} \
                or row['slug'] in by_slug:
            raise ValueError('Invalid or duplicate challenge input')
        slug = row['slug']
        if not isinstance(slug, str) or not re.fullmatch('[a-z][a-z0-9-]{0,29}', slug):
            raise ValueError('Invalid challenge slug')
        release = Path(row['release']).expanduser()
        checker = Path(row['checker']).expanduser()
        if not release.is_absolute() or not checker.is_absolute() \
                or release.is_symlink() or checker.is_symlink() \
                or not release.is_dir() or not checker.is_file():
            raise ValueError('Supply existing absolute release-directory/checker-file paths')
        files = {}
        for item in sorted(release.rglob('*')):
            if '__pycache__' in item.relative_to(release).parts or item.suffix in ('.pyc', '.pyo'):
                continue
            if item.is_symlink() or (not item.is_dir() and not item.is_file()):
                raise ValueError('Release links or special files are forbidden')
            if item.is_file():
                files[item.relative_to(release).as_posix()] = item.read_bytes()
        checker_bytes = checker.read_bytes()
        if not files or not checker_bytes or sum(map(len, files.values())) > 16 * 1024**2 \
                or len(checker_bytes) > 1024**2:
            raise ValueError('Empty or oversized rehearsal input')
        by_slug[slug] = row
        contents[slug] = (files, checker_bytes)
    if set(by_slug) != {s['slug'] for s in specifications}:
        raise ValueError('Every service needs exactly one release and checker')
    return contents


def prepare(roster, services, inputs, platform_lock, workspace_image, out,
            host='two-service-review', first=3, last=4, **seconds):
    specifications = service_specs(services)
    if not 2 <= len(specifications) <= 6 or last != first + 1 or first < 3:
        raise ValueError('Use two fresh consecutive teams >=3 and two to six services')
    # Teams 1/2 hold accepted pilot data. This preparer deliberately excludes them.
    if len({s['port'] for s in specifications}) != len(specifications):
        raise ValueError('Use distinct declared challenge ports for this rehearsal')
    lock = load_lock(platform_lock)
    limits = timing(**seconds)
    contents = read_inputs(inputs, specifications)
    if out.exists() or out.is_symlink():
        raise ValueError('Output must be a new private directory')
    prepare_workspaces(roster, services, out, host, first, last, lock, workspace_image)
    policy = json.loads((out/'access-policy.json').read_text())
    shells = json.loads((out/'workspace-compose.yaml').read_text())
    for shell in shells['services'].values():
        shell['command'] = ['python', '-I', '-B', '-c',
                            f"import time; time.sleep({limits['fixture_hard_deadline_seconds']})"]
    (out/'workspace-compose.yaml').write_text(json.dumps(shells, indent=2)+'\n')
    hashes, checkers = {}, []
    for index, spec in enumerate(specifications):
        slug = spec['slug']
        files, checker = contents[slug]
        for name, data in {**{'release/'+n: b for n, b in files.items()}, 'checker/checker.py': checker}.items():
            target = out/'challenges'/slug/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            hashes[target.relative_to(out).as_posix()] = hashlib.sha256(data).hexdigest()
        checkers.append(dict(service=slug, script=f'challenges/{slug}/checker/checker.py',
                             address_pattern=f'10.78.%d.{index+2}', port=spec['port'],
                             teams=[first, last], workers=1))
    summary = dict(status='prepared-not-deployed', private_author_bundle=True,
                   native_launch_approved=False, teams=[first, last],
                   services=[s['slug'] for s in specifications], timing=limits,
                   application_containers=2*len(specifications), workspace_containers=2,
                   storage_allocation_mib=sum(v['size_mib'] for v in json.loads(
                       (out/'storage-plan.json').read_text())['volumes']),
                   checker_plan=checkers, input_sha256=hashes,
                   pending=['native image identity verification', 'new bounded storage provisioning',
                            'multi-service native game/gateway adapter and independent cleanup',
                            'native application and checker acceptance',
                            'participant solve, submission, leaderboard and defensive patch'])
    (out/'rehearsal-plan.json').write_text(json.dumps(summary, indent=2)+'\n')
    (out/'REVIEW_FIRST.md').write_text(
        '# Private rehearsal input bundle\n\n'
        'Prepared locally only. Do not run compose up or enable access from this bundle.\n'
        'The native combined runner still accepts one service; its multi-service adapter,\n'
        'storage preflight and independent cleanup require implementation and review.\n\n'
        f'Teams {first}/{last} are separate from the accepted teams 1/2. Each team gets\n'
        'one common shell with every challenge source folder, plus separate applications\n'
        'and bounded source/data volumes. Application data is not mounted in the shell.\n'
        'All participant and service controls remain disabled. No cloud calls, network\n'
        'changes, images, containers or files outside this new output were changed.\n\n'
        'rehearsal-plan.json records one shared time budget and source/checker hashes.\n'
        'These are planned deadlines, not an installed watchdog. The future runner must\n'
        'enforce the same budget for every role; never extend a live test by assumption.\n'
        'Checker files are organizer-only. Distribute only each release/ tree to players.\n')
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('roster', 'services', 'inputs', 'platform-lock', 'out'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--workspace-image', required=True)
    p.add_argument('--play-seconds', type=int, default=3600)
    args = p.parse_args()
    print(json.dumps(prepare(args.roster, args.services, args.inputs, args.platform_lock,
                             args.workspace_image, args.out, play_seconds=args.play_seconds), indent=2))
