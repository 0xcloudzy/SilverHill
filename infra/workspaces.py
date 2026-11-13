"""Prepare per-team gVisor service containers and an organizer-owned access policy.

Writes files only. Does not build images, create networks/users, or start Docker.
"""
import argparse
import json
import re
import shutil
from pathlib import Path
from roster import load
from generate import APP
from storage import make_plan, volume_base
from startup import unit_text
from platform_images import validate as validate_platform_lock, load as load_platform_lock

SLUG = re.compile(r'[a-z][a-z0-9-]{0,29}')
IMAGE = re.compile(r'sha256:[0-9a-f]{64}')


def service_specs(path):
    document = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if set(document) != {'services'} or not isinstance(document['services'], list):
        raise ValueError('Expected a services list')
    services, used = [], set()
    if not 1 <= len(document['services']) <= 6:
        raise ValueError('Use one to six services')
    for item in document['services']:
        if set(item) != {'slug', 'image', 'command', 'port', 'memory_mib', 'cpus'}:
            raise ValueError('Unexpected service fields')
        slug = item['slug']
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in used:
            raise ValueError('Invalid or duplicate service slug')
        if not isinstance(item['image'], str) or not IMAGE.fullmatch(item['image']):
            raise ValueError('Supply an approved, loaded image ID; placeholder/tag values cannot deploy')
        command = item['command']
        if not isinstance(command, list) or not command or not all(isinstance(x, str) and x and '\0' not in x for x in command):
            raise ValueError('Service command must be an explicit argument list')
        if type(item['port']) is not int or not 1024 <= item['port'] <= 65535:
            raise ValueError('Use a nonprivileged service port')
        if type(item['memory_mib']) is not int or not 32 <= item['memory_mib'] <= 1024:
            raise ValueError('Use 32..1024 MiB; these are limits, not measured requirements')
        if type(item['cpus']) not in (float, int) or not .05 <= item['cpus'] <= 2:
            raise ValueError('Use a CPU ceiling between .05 and 2')
        used.add(slug)
        services.append(item)
    return services


def prepare(roster, specifications, out, host, first, last, platform_lock=None, workspace_image=None,
            volume_namespace=None):
    counts = load(roster)
    specifications = service_specs(specifications)
    lock = validate_platform_lock(platform_lock) if platform_lock is not None else None
    if workspace_image is not None and any(item['slug']=='workspace' for item in specifications):
        raise ValueError('workspace is reserved for the common team entry point')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,20}', host):
        raise ValueError('Use a simple organizer-assigned host label')
    if not 1 <= first <= last <= len(counts):
        raise ValueError('Invalid team range for this host')
    network = f'silverhill-{host}-game'
    policy = {'participant_access_enabled': False, 'service_control_enabled': False, 'network': network,
              'architecture': lock['architecture'] if lock else 'amd64',
              'reset_image': lock['images']['reset'] if lock else APP,
              'network_guard_required': True, 'network_state': '/opt/silverhill/network-state.json',
              'storage_required': True, 'storage_state': f'/var/lib/silverhill-storage/{host}/state.json',
              'teams': {}}
    definitions, volumes = {}, {}
    if volume_namespace is not None:
        policy['volume_namespace'] = volume_namespace
        volume_base(policy, first, specifications[0]['slug'])
    for team in range(first, last + 1):
        team_services = {}
        for index, spec in enumerate(specifications):
            slug = spec['slug']
            name = f'silverhill-team{team:03}-{slug}'
            scoped = volume_base(policy, team, slug)
            source, data = scoped + '-source', scoped + '-data'
            # Storage must be provisioned and bounded by the organizer first, not silently created unlimited.
            volumes[source] = {'name': source, 'external': True}
            volumes[data] = {'name': data, 'external': True}
            definitions[name] = dict(image=spec['image'], pull_policy='never', container_name=name, runtime='runsc',
                platform='linux/'+policy['architecture'],
                user='1000:1000', init=True, read_only=True, cap_drop=['ALL'],
                security_opt=['no-new-privileges:true'], working_dir='/workspace',
                dns=['127.0.0.1'],
                # Storage must be verified/attached before an organizer starts this project.
                # Do not let Docker restart it into unmounted directories after a host reboot.
                command=spec['command'], restart='no',
                mem_limit=f'{spec["memory_mib"]}m', cpus=spec['cpus'], pids_limit=64,
                volumes=[f'{source}:/workspace', f'{data}:/data'],
                tmpfs=['/tmp:rw,nosuid,noexec,size=16m,uid=1000,gid=1000,mode=0700'],
                environment={'PYTHONDONTWRITEBYTECODE': '1', 'DATA_DIR': '/data',
                             'HOST': '0.0.0.0', 'PORT': str(spec['port'])},
                labels={'silverhill.kind': 'team-service', 'silverhill.team': str(team),
                        'silverhill.service': slug},
                networks={'game': {'ipv4_address': f'10.78.{team}.{index+2}'}},
                logging={'driver': 'json-file', 'options': {'max-size': '5m', 'max-file': '2'}})
            team_services[slug] = dict(container=name, image=spec['image'], source_volume=source,
                data_volume=data, release=f'/opt/silverhill/releases/{slug}',
                game_address=f'10.78.{team}.{index+2}', port=spec['port'])
        policy['teams'][str(team)] = team_services
    shell_compose = None
    if workspace_image is not None:
        from workspace_shell import prepare as prepare_shell
        policy, shell_compose = prepare_shell(policy, workspace_image)
        shell_compose['name'] = f'silverhill-shells-{host}'
    out.mkdir(parents=True, mode=0o700, exist_ok=False)
    if shell_compose is not None:
        (out/'workspace-compose.yaml').write_text(json.dumps(shell_compose,indent=2)+'\n',encoding='utf-8')
    if lock:
        (out/'platform-lock.json').write_text(json.dumps(lock, indent=2)+'\n', encoding='utf-8')
    (out/'compose.yaml').write_text(json.dumps(dict(name=f'silverhill-workspaces-{host}',
        services=definitions, volumes=volumes,
        networks={'game': {'external': True, 'name': network}}), indent=2)+'\n')
    (out/'access-policy.json').write_text(json.dumps(policy, indent=2)+'\n')
    (out/'network-spec.json').write_text(json.dumps({'checker_sources':[], 'prepare_owned_bridge':True},indent=2)+'\n')
    (out/'storage-plan.json').write_text(json.dumps(make_plan(policy, host), indent=2)+'\n')
    (out/'plan.json').write_text(json.dumps(dict(status='prepared-not-deployed', host=host,
        teams=list(range(first,last+1)), actual_devices=sum(counts[n] for n in range(first,last+1)),
        service_containers=len(definitions), runtime='runsc', network_preconfigured=False,
        workspace_containers=len(shell_compose['services']) if shell_compose else 0,
        source_and_data_initialized=False), indent=2)+'\n')
    # Template only: explicitly install/review it on the target Linux host.
    from pathlib import PurePosixPath
    (out/'silverhill-workspaces.service').write_text(unit_text(
        PurePosixPath('/opt/silverhill/startup.py'), PurePosixPath('/opt/silverhill'), host))
    for name in ['team_access.py', 'ssh_gate.py', 'reset_source.py', 'storage.py', 'startup.py','network_guard.py',
                 'platform_images.py','workspace_shell.py','workspace_control.py','workspace_boot.py','workspace_runtime.py',
                 'team_transfer.py','transfer_gate.py']:
        shutil.copyfile(Path(__file__).parent/name, out/name)
    print(json.dumps({'prepared':str(out), 'service_containers':len(definitions), 'started':False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roster', type=Path, required=True)
    parser.add_argument('--services', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--host', required=True)
    parser.add_argument('--first-team', type=int, required=True)
    parser.add_argument('--last-team', type=int, required=True)
    parser.add_argument('--platform-lock', type=Path)
    parser.add_argument('--workspace-image', help='Opt-in pinned common-shell image; access remains disabled')
    args = parser.parse_args()
    prepare(args.roster, args.services, args.out.resolve(), args.host, args.first_team, args.last_team,
            load_platform_lock(args.platform_lock) if args.platform_lock else None, args.workspace_image)
