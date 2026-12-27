"""Validate the paired keystrokes and publish native Qt event latencies."""
from pathlib import Path
from statistics import median,mean
from math import ceil
from cases import cases
import csv,json,sys
root=Path(__file__).resolve().parent/'evidence'
labels=sys.argv[1:] or ['baseline','redirect100']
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
(root/'timings.json').write_text(json.dumps(report,indent=2)+'\n')
with (root/'comparison.csv').open('w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['command_number','character_position','character','kind','v1.26_ms','v1.27_ms'])
    col=0
    for (n,key,old),(_,_,new) in zip(a,b,strict=True):
        col+=1
        out.writerow([n,col,key,'commit' if key==';' else 'typing',old,new])
        if key==';':col=0
stress={}
for label in ('capacity','long','processing','pipeline','pressure','context','robin','jobs','common'):
    with (root/(label+'-keys.csv')).open() as f:
        events=list(csv.DictReader(f))
    def group(commit):
        return [int(e['ns'])/1e6 for e in events if (e['key']==';')==commit]
    stress[label]=dict(typing=stats(group(False)),commit=stats(group(True)))
    print(label,stress[label])
(root/'stress.json').write_text(json.dumps(stress,indent=2)+'\n')
