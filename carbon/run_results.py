"""Shared run directory for launchers, independent editor processes and reports."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / 'results'


def component(name):
    if not name or name in ('.', '..') or Path(name).name != name:
        raise ValueError(f'Invalid results path component {name!r}')
    return name


def new_run(suite):
    parent = RUNS / component(suite)
    parent.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(dir=parent))
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                         stderr=subprocess.DEVNULL).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    metadata = dict(suite=suite, commit=commit, platform=platform.platform(),
                    timing_units={'keys': 'ms', '*_ms': 'ms', 'ns': 'ns',
                                  '*_seconds': 's', '*_s': 's'})
    (path / 'run.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(f'Fresh results in {path}', file=sys.stderr)
    return path


def selected(suite):
    if not os.environ.get('RISC_RESULTS'):
        raise ValueError(f'Set RISC_RESULTS to the absolute path of a {suite} run')
    path = Path(os.environ['RISC_RESULTS'])
    if (not path.is_absolute() or path.resolve().parent != RUNS / component(suite)
            or json.loads((path / 'run.json').read_text())['suite'] != suite):
        raise ValueError(f'Expected a run created by run_results.py for {suite}')
    return path


@lru_cache(maxsize=None)
def standalone(suite):
    return new_run(suite)


def output_dir(suite, engine, *, font=None):
    path = selected(suite) if 'RISC_RESULTS' in os.environ else standalone(suite)
    if font is None:
        font = (Path(os.environ.get('COMMON_FONT', ROOT / 'carbon/Carbon136.ttf'))
                if suite == 'carbon' else ROOT / 'copy/RISCFont-v1.48.1.ttf')
    renderer = {'qt': 'Qt', 'native': 'FreeType', 'unix': 'Unix tools', 'node': 'FreeType WASM'}.get(engine, 'Playwright')
    metadata = dict(engine=component(engine), renderer=renderer, font=font.name,
                    font_sha256=hashlib.sha256(font.read_bytes()).hexdigest())
    (path / f'{engine}-{font.stem}.json').write_text(json.dumps(metadata, indent=2) + '\n')
    return path


def reports(suite, stored):
    if 'RISC_RESULTS' in os.environ:
        return selected(suite)
    print(f'Using recorded data from {stored}', file=sys.stderr)
    return stored


def saved_sheet(directory, engine, name):
    """Only the recorded Qt run has its canonical sheet in fixtures."""
    if ('RISC_RESULTS' not in os.environ and directory.name == 'evidence'
            and engine == 'qt' and name in ('Relay.txt', 'Pipeline.txt', 'Compiler.txt')):
        return directory.parent / 'fixtures' / name
    return directory / engine / name


if __name__ == '__main__':
    print(new_run(sys.argv[1]))
