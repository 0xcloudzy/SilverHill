"""Actual local Linux mounts through production provisioning; Docker metadata is mocked."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
import uuid
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import storage


def main():
    if sys.platform != 'linux' or os.geteuid() != 0:
        raise ValueError('Use an isolated local Linux/root mount namespace')
    parent = Path('/var/lib')/('silverhill-format-smoke-'+uuid.uuid4().hex[:12])
    real_command, real_which = storage.command, shutil.which
    registry, results, mounts = {}, [], []

    def execute(args, **kwargs):
        words = [str(x) for x in args]
        if words[:len(storage.DOCKER)] != storage.DOCKER:
            return real_command(args, **kwargs)
        rest = words[len(storage.DOCKER):]
        if rest[:2] == ['volume', 'inspect']:
            return SimpleNamespace(returncode=0 if rest[-1] in registry else 1,
                                   stdout=json.dumps([registry[rest[-1]]]) if rest[-1] in registry else '')
        if rest[:2] == ['volume', 'create']:
            options = dict(rest[i+1].split('=', 1) for i, word in enumerate(rest) if word == '--opt')
            label, value = rest[rest.index('--label')+1].split('=', 1)
            registry[rest[-1]] = dict(Name=rest[-1], Driver='local', Options=options, Labels={label:value})
            return SimpleNamespace(returncode=0, stdout=rest[-1])
        if rest[0] in ('info', 'ps'):
            return SimpleNamespace(returncode=0, stdout='local-fixture' if rest[0]=='info' else '')
        raise AssertionError('Unexpected mocked Docker operation: '+repr(rest))

    try:
        with patch.object(storage, 'BASE', storage.PurePosixPath(parent.as_posix())), \
             patch.object(storage, 'command', side_effect=execute), \
             patch.object(storage.shutil, 'which', side_effect=lambda name: '/usr/bin/docker' if name=='docker' else real_which(name)):
            for profile in (1, 2):
                policy = {'teams': {'1': {'fixture': dict(
                    source_volume=f'silverhill-team001-rsmoke{profile}-fixture-source',
                    data_volume=f'silverhill-team001-rsmoke{profile}-fixture-data')}},
                    'volume_namespace':f'rsmoke{profile}'}
                sizes = (8,8) if profile==1 else (2,4)
                plan = storage.make_plan(policy, f'profile{profile}', *sizes, inodes=1024,
                                         filesystem_profile=profile)
                # Track every intended mount before provisioning, including a
                # partial failure after only the first filesystem was mounted.
                mounts.extend(Path(plan['root'])/'mounts'/row['name'] for row in plan['volumes'])
                store = storage.provision(plan, sum(sizes))
                observations = store.verify()
                source = next(row for row in plan['volumes'] if row['name'].endswith('-source'))
                _, source_path = store.paths(source)
                # Enter as root before dropping UID: private host parent directories
                # are deliberately inaccessible to players; container bind mounts
                # expose the filesystem root without those organizer-only parents.
                child = 'from pathlib import Path;import os;p=Path(".");b=b"# source\\n"*2048;(p/"server.py").write_bytes(b);(p/"upload.tmp").write_bytes(b+b"# patch\\n");os.replace(p/"upload.tmp",p/"server.py")'
                subprocess.run([sys.executable,'-I','-B','-c',child],cwd=source_path,
                    preexec_fn=lambda:os.setuid(1000),check=True,timeout=10)
                before = (source_path/'server.py').read_bytes()
                store.detach()
                loaded = storage.Store.load(store.root/'state.json')
                loaded.attach()
                assert (source_path/'server.py').read_bytes()==before
                loaded.detach()
                if profile==2:
                    image, _ = store.paths(source)
                    real_command(['/usr/sbin/tune2fs','-O','^has_journal',image])
                    with patch.object(storage,'format_image') as format_again:
                        try:
                            loaded.attach()
                        except ValueError as error:
                            assert 'journal' in str(error)
                        else:
                            raise AssertionError('Missing journal was accepted')
                        format_again.assert_not_called()
                results.append(dict(profile=profile, provision_and_reload_attach_passed=True,
                    uid1000_edit_retained=True, observed=observations,
                    missing_journal_refused_without_reformat=profile==2))
    finally:
        for mount in reversed(mounts):
            found = subprocess.run(['/usr/bin/findmnt','-n','--mountpoint',str(mount)],capture_output=True)
            if found.returncode==0:
                real_command(['/usr/bin/umount',mount])
            else:
                assert found.returncode==1
        if parent.exists():
            assert parent.parent==Path('/var/lib') and parent.name.startswith('silverhill-format-smoke-')
            shutil.rmtree(parent)
    print(json.dumps(dict(status='passed-production-storage-local-mount-smoke',
        cases=results, docker_metadata_mocked=True, cloud_accessed=False,
        private_mounts_and_files_removed=True),indent=2))


if __name__=='__main__':
    main()
