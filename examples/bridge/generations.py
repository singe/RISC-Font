"""Fresh OS process on each side of every boundary, with immutable predecessors."""
import json, os, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from rollover import GENERATIONS, REPEATS
from chart import plot
from carbon.run_results import selected
out=selected('bridge')
engines=sys.argv[1:] or ['qt','chromium']
last=GENERATIONS+REPEATS

def run(i,phase):
    paths=[]
    for engine in engines:
        prefix=['copy/with-font',os.getenv('QT_PYTHON','/usr/bin/python3')] if engine=='qt' else [sys.executable]
        subprocess.run(prefix+['examples/bridge/restart.py',engine,f'g{i}',phase],check=True)
        path=out/engine/f'g{i}-{phase}.txt'
        paths.append(path)
        report=json.loads(path.with_suffix('.json').read_text())
        print('SIZE',engine,i,phase,report['bytes'],report['open_seconds'],
              report['sha256'],report['maximum'],report['at_least_20'],len(report['keys_ms']),flush=True)
        assert report['median']<20,report
    assert len({p.read_bytes() for p in paths})==1,paths

for i in range(1,last+1):
    run(i,'fill')
    run(i,'roll')
run(last+1,'verify')

for engine in engines:
    plot(out/engine, last)
