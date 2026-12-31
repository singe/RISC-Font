"""Run from the repository root to compare both restart test passes."""
import json, math,statistics
from pathlib import Path
for run in ['serial','evidence']:
 for engine in ('qt','chromium'):
    samples=[]
    for p in ('relay','stamp','probe'):
        d=Path('examples/file-api')/run/p
        assert (d/'qt.txt').read_bytes()==(d/'chromium.txt').read_bytes()==(Path('examples/file-api/evidence')/p/'qt.txt').read_bytes()
        for stage in ['write','read']:
            samples+=json.loads((d/(engine+'-'+stage+'.json')).read_text())['keys_ms']
    samples.sort()
    print(run,engine,len(samples),statistics.median(samples),samples[math.ceil(.95*len(samples))-1],samples[-1],sum(t>=20 for t in samples))
