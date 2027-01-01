"""Validate the paired keystrokes and publish native Qt event latencies."""
from repo_paths import CARBON, TESTS
from pathlib import Path
from statistics import median,mean
from math import ceil
from cases import cases
import csv,json,sys
from carbon.run_results import reports
stored=CARBON/'evidence'
root=reports('carbon',stored)
labels=sys.argv[1:] or ['baseline','vm100']
assert len(labels)==2
def read(label):
    def data(kind):
        with (root/f'{label}-{kind}.csv').open(newline='') as f:
            return list(csv.DictReader(f))
    commands=data('commands')
    assert [(r['command'],r['expected_output']) for r in commands]==cases
    assert all(int(r['verified_caret_x'])==52 for r in commands)
    events=data('keys')
    expected=[(i,j,key) for i,(c,_) in enumerate(cases,1) for j,key in enumerate(c+';',1)]
    assert [(int(r['command']),int(r['column']),r['key']) for r in events]==expected
    assert len(events)==1120
    return [(int(r['command']),r['key'],int(r['ns'])/1e6) for r in events]
def stats(arr):
    return dict(keys=len(arr),median=round(median(arr),3),mean=round(mean(arr),3),
                p95=round(sorted(arr)[ceil(.95*len(arr))-1],3),total_ms=round(sum(arr),3))
a,b=map(read,labels)
report={}
for mode in ('typing','commit','all'):
    def select(src,lo=1,hi=100):
        return [ms for n,key,ms in src if lo<=n<=hi and (mode=='all' or (key==';')==(mode=='commit'))]
    report[mode]=dict(stats=[stats(select(x)) for x in (a,b)],
                      bins=[[round(median(select(x,i,i+9)),3) for x in (a,b)] for i in range(1,101,10)])
    print(mode,report[mode])
if root!=stored:
    (root/'timings.json').write_text(json.dumps(report,indent=2)+'\n')
    with (root/'comparison.csv').open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(['command_number','character_position','character','kind','v1.35_ms','v1.36_ms'])
        col=0
        for (n,key,old),(_,_,new) in zip(a,b,strict=True):
            col+=1
            out.writerow([n,col,key,'commit' if key==';' else 'typing',old,new])
            if key==';':col=0
from fixture import fixture,pipeline
rows=[]
for suffix in ('','-2','-3'):
    with (root/f'division{suffix}-keys.csv').open() as f: events=list(csv.DictReader(f))
    job=len(fixture()[0])+2
    assert ''.join(r['key'] for r in events if int(r['command'])==job)==pipeline+';'
    keys=[int(r['ns'])/1e6 for r in events if r['key']!=';']
    pipe=[int(r['ns'])/1e6 for r in events if r['key']!=';' and int(r['command'])==job]
    commits={int(r['command']):int(r['ns'])/1e6 for r in events if r['key']==';'}
    rows.append(dict(typing=stats(keys),over20=sum(x>=20 for x in keys),pipeline_typing=stats(pipe),job_ms=commits[job],submission=stats(list(commits.values()))))
if root!=stored:
    (root/'long-times.json').write_text(json.dumps(rows,indent=2)+'\n')
print(rows)
