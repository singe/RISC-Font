"""Run from the repository root to compare both restart test passes."""
import json, math,statistics
from pathlib import Path
import sys
base=Path(__file__).resolve().parent
runs=[Path(x).resolve() for x in sys.argv[1:]] or [base/'serial',base/'evidence']
for run in runs:
 for engine in ('qt','chromium'):
    samples=[]
    for p in ('relay','stamp','probe'):
        d=run/p
        def sheet(engine):
            folder=d/engine if (run/'run.json').exists() else d
            return (folder/(engine+'.txt')).read_bytes()
        assert sheet('qt')==sheet('chromium')==(base/'evidence'/p/'qt.txt').read_bytes()
        for stage in ['write','read']:
            folder=d/engine if (run/'run.json').exists() else d
            samples+=json.loads((folder/(engine+'-'+stage+'.json')).read_text())['keys_ms']
    samples.sort()
    print(run,engine,len(samples),statistics.median(samples),samples[math.ceil(.95*len(samples))-1],samples[-1],sum(t>=20 for t in samples))
