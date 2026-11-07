#!/usr/bin/python3 -I
"""Root-owned workspace startup: verify/attach storage before starting team services."""
import argparse
import importlib.util
import json
import os
import platform
import re
import stat
import subprocess
import sys
from pathlib import Path


def trusted(path):
    if not path.is_absolute():
        raise ValueError('Expected an absolute organizer path')
    for part in (path, *path.parents):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Startup code/configuration must be root-owned and not team-writable')


def modules():
    result = []
    for name in ('storage', 'team_access'):
        path = Path(__file__).resolve().with_name(name + '.py'); trusted(path)
        spec = importlib.util.spec_from_file_location('silverhill_startup_' + name, path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        result.append(module)
    return result


def validate_project(policy, compose, plan, storage, broker):
    storage.validate_plan(plan)
    if policy.get('storage_required') is not True or policy.get('storage_state') != plan['root'] + '/state.json':
        raise ValueError('Workspace startup requires this exact bounded-storage state')
    expected = {}
    for team, services in policy['teams'].items():
        if not re.fullmatch(r'[1-9][0-9]{0,2}', team) or not 1 <= int(team) <= 250:
            raise ValueError('Invalid team identity')
        for service in services:
            selected = broker.target(policy, team, service)
            expected[selected['container']] = (team, service, selected)
    names = {selected[key] for _, _, selected in expected.values() for key in ('source_volume', 'data_volume')}
    if not expected or set(compose['services']) != set(expected) or {row['name'] for row in plan['volumes']} != names:
        raise ValueError('Compose/policy/storage identities differ')
    if set(compose['volumes']) != names or compose['networks'] != {'game': {'external': True, 'name': policy['network']}}:
        raise ValueError('Expected only declared external storage and game network')
    for name in names:
        if compose['volumes'][name] != {'name': name, 'external': True}:
            raise ValueError('Implicit or changed volume definition')
    allowed = {'image','pull_policy','container_name','runtime','user','init','read_only','cap_drop',
               'security_opt','working_dir','command','restart','mem_limit','cpus','pids_limit',
               'volumes','tmpfs','environment','labels','networks','logging','dns','platform'}
    for name, (team, service, selected) in expected.items():
        spec = compose['services'][name]
        if 'architecture' in policy and (policy['architecture'] not in ('amd64', 'arm64') \
                or spec.get('platform') != 'linux/'+policy['architecture']):
            raise ValueError('Compose/policy native platform differs')
        if not set(spec) <= allowed or spec.get('container_name') != name or spec.get('image') != selected['image'] \
                or spec.get('runtime') != 'runsc' or spec.get('user') != '1000:1000' \
                or spec.get('restart') != 'no' or spec.get('read_only') is not True \
                or spec.get('pull_policy') != 'never' or spec.get('cap_drop') != ['ALL'] \
                or spec.get('security_opt') != ['no-new-privileges:true']:
            raise ValueError('Unsafe startup configuration or automatic Docker restart policy')
        if spec.get('volumes') != [selected['source_volume']+':/workspace', selected['data_volume']+':/data'] \
                or set(spec.get('networks', {})) != {'game'} \
                or spec.get('labels') != {'silverhill.kind':'team-service','silverhill.team':team,'silverhill.service':service}:
            raise ValueError('Unexpected mounts/network/ownership')
        if policy.get('network_guard_required') is True and spec.get('dns')!=['127.0.0.1']:
            raise ValueError('Guarded services require local-only DNS upstream')
    return expected


class Project:
    def __init__(self, path, storage, broker):
        self.path, self.storage, self.broker = path, storage, broker
        trusted(path)
        values = []
        for name in ('access-policy.json', 'compose.yaml', 'storage-plan.json'):
            target = path / name; trusted(target)
            values.append(json.loads(target.read_text(encoding='utf-8')))
        self.policy, self.compose, self.plan = values
        self.expected = validate_project(*values, storage, broker)
        self.store = storage.Store.load(Path(self.policy['storage_state']))
        if self.store.plan != self.plan:
            raise ValueError('Installed storage plan differs from its provisioning journal')

    def inspect(self):
        result = {}
        for name, (team, service, selected) in self.expected.items():
            found = self.storage.command(self.storage.DOCKER + ['inspect', name], check=False)
            if found.returncode != 0:
                # An unreachable daemon must not be interpreted as every container missing.
                self.storage.command(self.storage.DOCKER + ['info', '--format', '{{.ServerVersion}}'])
                continue
            info = json.loads(found.stdout)[0]
            self.broker.validate_container(info, selected, self.policy, team, service)
            if info['HostConfig']['RestartPolicy']['Name'] != 'no':
                raise ValueError('Refusing containers that can bypass storage-first startup')
            result[name] = info
        return result

    def start(self, start_services=True):
        if self.policy.get('architecture'):
            self.verify_platform()
        existing = self.inspect()
        if not start_services and any(info['State']['Running'] for info in existing.values()):
            raise ValueError('Prepare-only refuses running applications; no service was stopped')
        workspaces = self.inspect_workspaces()
        running = [info for info in existing.values() if info['State']['Running']]
        running.extend(info for info in workspaces.values() if info['State']['Running'])
        guard=None;network_preparation=None
        if self.policy.get('network_guard_required') is True:
            if self.policy.get('network_state')!=str(self.path/'network-state.json'):
                raise ValueError('Unexpected network guard state path')
            guard=self.broker.load_network_guard(Path(self.policy['network_state']))
        if running:
            # Never remove running applications or mount over their storage.
            self.store.verify()
            if guard:guard.verify(self.policy)
        else:
            allowed_ids = {info['Id'] for info in [*existing.values(),*workspaces.values()]}
            for row in self.plan['volumes']:
                refs = set(self.storage.command(self.storage.DOCKER +
                    ['ps', '-aq', '--no-trunc', '--filter', 'volume=' + row['name']]).stdout.split())
                if not refs <= allowed_ids:
                    raise ValueError('Foreign container references this storage; refusing recovery')
            for info in [*existing.values(),*workspaces.values()]:
                self.storage.command(self.storage.DOCKER + ['rm', info['Id']])
            # This attaches existing images; it never formats or allocates new ones.
            self.store.attach()
            if guard:network_preparation=guard.prepare(self.policy)
        if guard:guard.ensure(self.policy)
        command = ['up', '-d', '--wait', '--wait-timeout', '45'] if start_services else ['create']
        self.storage.command(self.storage.DOCKER + ['compose', '-f', self.path/'compose.yaml', *command], timeout=90)
        current = self.inspect()
        if set(current) != set(self.expected) or any(info['State']['Running'] is not start_services for info in current.values()):
            raise ValueError('Team services have an unexpected prepared/running state')
        self.store.verify()
        result={'status':'started' if start_services else 'created-not-started','containers':len(current),
                'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
        if guard:result.update(network_guard_verified=True,network_preparation=network_preparation)
        return result

    def prepare(self):
        return self.start(start_services=False)

    def inspect_workspaces(self):
        result={}
        if not self.policy.get('workspaces'): return result
        shell=self.broker.load_workspace_module()
        for team in self.policy['workspaces']:
            selected=shell.selection(self.policy,team)
            found=self.storage.command(self.storage.DOCKER+['inspect',selected['container']],check=False)
            if found.returncode:
                self.storage.command(self.storage.DOCKER+['info','--format','{{.ServerVersion}}'])
                continue
            info=json.loads(found.stdout)[0]; shell.validate(info,self.policy,team)
            result[selected['container']]=info
        return result

    def verify_platform(self):
        """Check local images natively before storage, network or container mutation."""
        helper = Path(__file__).resolve().with_name('platform_images.py'); trusted(helper)
        spec = importlib.util.spec_from_file_location('silverhill_startup_platform', helper)
        pins = importlib.util.module_from_spec(spec); spec.loader.exec_module(pins)
        arch = self.policy['architecture']
        if pins.architecture(platform.machine()) != arch:
            raise ValueError('Host architecture differs from the prepared project')
        lock_path = self.path/'platform-lock.json'
        if lock_path.exists():
            trusted(lock_path)
            lock = pins.load(lock_path)
            if lock['architecture'] != arch or lock['images']['reset'] != self.policy['reset_image']:
                raise ValueError('Installed platform lock differs from policy')
        elif arch != 'amd64':
            raise ValueError('ARM deployment requires an explicit frozen platform lock')
        expected = {(self.policy['reset_image'], 'reset')}
        expected.update((row['image'], 'service') for services in self.policy['teams'].values() for row in services.values())
        for identity, role in sorted(expected):
            info = json.loads(self.storage.command(self.storage.DOCKER+['image','inspect',identity]).stdout)[0]
            user = info.get('Config', {}).get('User', '')
            if info.get('Id') != identity or info.get('Os') != 'linux' or info.get('Architecture') != arch \
                    or info.get('Config', {}).get('Volumes') \
                    or (role == 'service' and user != '1000:1000') \
                    or (role == 'reset' and user not in ('', '0', '0:0', 'root')):
                raise ValueError('Loaded project image identity/platform/user/volumes differs')

    def stop(self):
        existing = self.inspect()
        running = [info['Id'] for info in existing.values() if info['State']['Running']]
        if running:
            self.storage.command(self.storage.DOCKER + ['stop', '--timeout', '5', *running], timeout=45)
        return {'status':'stopped','containers':len(running)}


def unit_text(script, project, host):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,20}', host):
        raise ValueError('Invalid unit host label')
    for path in (script, project):
        if not path.is_absolute() or '..' in path.parts or not re.fullmatch(r'/[A-Za-z0-9_./-]+', str(path)):
            raise ValueError('Use absolute unit paths without whitespace or specifiers')
    return (f'[Unit]\nDescription=SilverHill storage-first team services on {host}\n'
            'Requires=docker.service\nAfter=docker.service\n'
            f'RequiresMountsFor=/var/lib/silverhill-storage/{host}\n\n'
            '[Service]\nType=oneshot\nRemainAfterExit=yes\n'
            f'ExecStart=/usr/bin/python3 -I {script} start --project {project}\n'
            f'ExecStop=/usr/bin/python3 -I {script} stop --project {project}\n'
            'TimeoutStartSec=120\nTimeoutStopSec=60\n\n[Install]\nWantedBy=multi-user.target\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','start','stop'))
    parser.add_argument('--project', type=Path, required=True)
    args = parser.parse_args()
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Startup requires a reviewed Linux root session')
    trusted(Path(__file__).resolve())
    storage, broker = modules()
    project = Project(args.project, storage, broker)
    import fcntl
    lockdir = Path('/run/silverhill-access'); lockdir.mkdir(mode=0o700, exist_ok=True); trusted(lockdir)
    descriptor = os.open(lockdir/'operations.lock', os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        result = getattr(project, args.action)()
        destination = args.project/'startup-result.json'
        if destination.exists() or destination.is_symlink():
            trusted(destination)
        temporary = args.project/'startup-result.next'
        with temporary.open('x', encoding='utf-8') as output:
            os.chmod(temporary, 0o600); json.dump(result, output); output.write('\n')
            output.flush(); os.fsync(output.fileno())
        temporary.replace(destination)
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        print(f'Startup refused or failed: {error}', file=sys.stderr)
        raise SystemExit(1)
