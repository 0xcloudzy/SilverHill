"""Trusted reset helper: only source is mounted writable; application data is never mounted."""
import os
import shutil
import stat
from pathlib import Path


def restore(seed, workspace):
    if seed.is_symlink() or workspace.is_symlink() or not seed.is_dir() or not workspace.is_dir():
        raise ValueError('Invalid source roots')
    # Validate the frozen release before changing any existing participant source.
    for entry in seed.rglob('*'):
        mode = entry.lstat().st_mode
        if stat.S_ISLNK(mode) or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            raise ValueError('Release source must contain ordinary files/directories only')
    if not any(seed.iterdir()):
        raise ValueError('Frozen release is empty; refusing reset')
    for entry in workspace.iterdir():
        if entry.is_symlink() or not entry.is_dir():
            entry.unlink()
        else:
            shutil.rmtree(entry)
    for entry in seed.iterdir():
        target = workspace/entry.name
        if entry.is_dir():
            shutil.copytree(entry,target)
        else:
            shutil.copyfile(entry,target)
    for entry in [workspace,*workspace.rglob('*')]:
        os.chown(entry,1000,1000,follow_symlinks=False)
        executable = not entry.is_dir() and (seed/entry.relative_to(workspace)).stat().st_mode & 0o111
        entry.chmod(0o755 if entry.is_dir() or executable else 0o644)


if __name__=='__main__':
    restore(Path('/seed'),Path('/workspace'))
