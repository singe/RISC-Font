"""Assemble a private SDK tree so added tasks never change release banks."""
from pathlib import Path
import shutil
from repo_paths import ROOT


def workspace(directory):
    root = Path(directory)
    for folder in ('carbon', 'kernel', 'font', 'cpu', 'userland'):
        source = ROOT / folder
        if not source.is_dir():
            continue
        target = root / folder
        target.mkdir()
        for pattern in ('*.py', '*.S', '*.ld', '*/*.rfx'):
            for path in source.glob(pattern):
                dest = target / path.relative_to(source)
                dest.parent.mkdir(exist_ok=True)
                if path.is_symlink():
                    dest.symlink_to(path.readlink())
                else:
                    shutil.copy(path, dest)
    shutil.copy(ROOT / 'repo_paths.py', root)
    (root / 'terminal').mkdir()
    for name in ('rom.bin', 'rom-manifest.json'):
        shutil.copy(ROOT / 'terminal' / name, root / 'terminal')
    shutil.copytree(ROOT / 'userland/tasks', root / 'userland/tasks')
    return root / 'userland'
