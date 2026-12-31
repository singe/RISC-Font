"""Compare given restart runs, or the two recorded passes by default."""
import json, math, os, statistics, sys
from pathlib import Path

base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]/'carbon'))
from run_results import selected

runs=[Path(x).resolve() for x in sys.argv[1:]]
if not runs:
    runs=[selected('file-api')] if 'RISC_RESULTS' in os.environ else [base/'serial',base/'evidence']

def folder(run,program,engine):
    if run in (base/'serial',base/'evidence'):
        return run/program
    return run/program/engine

for run in runs:
    for engine in ('qt','chromium'):
        samples=[]
        for program in ('relay','stamp','probe'):
            directory=folder(run,program,engine)
            sheet=(directory/(engine+'.txt')).read_bytes()
            assert sheet==(base/'evidence'/program/'qt.txt').read_bytes()
            for stage in ('write','read'):
                report=directory/(engine+'-'+stage+'.json')
                samples+=json.loads(report.read_text())['keys_ms']
        samples.sort()
        print(run,engine,len(samples),statistics.median(samples),
              samples[math.ceil(.95*len(samples))-1],samples[-1],sum(t>=20 for t in samples))
