"""Check measured runs and produce the comparison printed in the guide."""
from repo_paths import COPY
import hashlib,json,sys
from pathlib import Path
here=COPY
sys.path.insert(0,str(here.parent/'carbon'))
from run_results import reports
stored=here/'evidence'
out=reports('copy',stored)
if out!=stored:out=out/'qt'
def get(stem):
    r=json.loads((out/(stem+'.json')).read_text())
    assert r['document_sha256']==hashlib.sha256((here/'Pipeline.txt').read_bytes()).hexdigest()
    return r
assert (out/'reopened.png').read_bytes()==(out/'saved.png').read_bytes()
audit=get('audit-1')
for key,ref in [('big','input.bin'),('result','unix-reference.bin')]:
    raw=(here.parent/'carbon'/'evidence'/ref).read_bytes()
    assert audit[key]==dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
report=['| Trial | Stage | Keys | Median ms | p95 ms | ≥20 ms | Median submission ms | Pipeline or reopen s |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
for n in range(1,4):
    for mode in ('write','read'):
        r=get(f'{mode}-{n}')
        t=r['typing']
        sec=r['pipeline_ms']/1000 if mode=='write' else r['open_seconds']
        assert t['n']==(1373 if mode=='write' else 47)
        report.append(f"| {n} | {mode} | {t['n']} | {t['median_ms']:.2f} | {t['p95_ms']:.2f} | {t['at_least_20ms']} | {r['submission']['median_ms']:.2f} | {sec:.2f} |")
        assert t['median_ms']<20,(n,mode,t)
if out!=stored:
    (out/'timings.md').write_text('\n'.join(report)+'\n')
print(*report,sep='\n')
