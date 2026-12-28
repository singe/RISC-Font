"""Validate the paired keystrokes and publish native Qt event latencies."""
from pathlib import Path
from statistics import median,mean
from math import ceil
from cases import cases
import csv,json,sys
root=Path(__file__).resolve().parent/'evidence'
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
(root/'timings.json').write_text(json.dumps(report,indent=2)+'\n')
with (root/'comparison.csv').open('w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['command_number','character_position','character','kind','v1.33_ms','v1.34_ms'])
    col=0
    for (n,key,old),(_,_,new) in zip(a,b,strict=True):
        col+=1
        out.writerow([n,col,key,'commit' if key==';' else 'typing',old,new])
        if key==';':col=0
stress={}
for label in ('cut','cut-2','cut-3','paged'):
    with (root/(label+'-keys.csv')).open() as f:
        events=list(csv.DictReader(f))
    def group(commit):
        return [int(e['ns'])/1e6 for e in events if (e['key']==';')==commit]
    stress[label]=dict(typing=stats(group(False)),commit=stats(group(True)))
    if label=='paged':
        jobs=[e for e in events if 17<=int(e['command'])<=20]
        assert ''.join(r['key'] for r in jobs).startswith('cat f | fields -o, 1,2 | wc;fields 1-2 f | fields 2 | wc;')
        stress['after_fill']=dict(typing=stats([int(r['ns'])/1e6 for r in jobs if r['key']!=';']),
                                   commit=stats([int(r['ns'])/1e6 for r in jobs if r['key']==';']))
        big=[e for e in events if 22<=int(e['command'])<=25]
        assert ''.join(r['key'] for r in big).startswith('table -n -l 2 f;table -n -l 2 f;')
        stress['large']=dict(typing=stats([int(r['ns'])/1e6 for r in big if r['key']!=';']),
                             commit=stats([int(r['ns'])/1e6 for r in big if r['key']==';']))
    print(label,stress[label])
(root/'stress.json').write_text(json.dumps(stress,indent=2)+'\n')
with (root/'cut-keys.csv').open() as f:
    demo=list(csv.DictReader(f))
assert ''.join(e['key'] for e in demo if e['command']=='17')=='cut -d: -f2 f | paste -sd,;'
with (root/'paged-keys.csv').open() as f:
    paged=[(int(e['command']),e['key'],int(e['ns'])/1e6) for e in csv.DictReader(f)]
table=['| Run | Keys | Median ms | p95 ms | Keys ≥20 ms | Median submission ms |','|---|---:|---:|---:|---:|---:|']
for name,events in [('v1.33 standard',a),('v1.34 standard',b),('v1.34 file workload',[(int(e['command']),e['key'],int(e['ns'])/1e6) for e in demo]),('v1.34 paged utility workload',paged),('Four fields commands after filling f',[e for e in paged if 17<=e[0]<=20]),('Four table commands after filling f',[e for e in paged if e[0]>=22]),('Just the cut and paste pipeline',[(17,e['key'],int(e['ns'])/1e6) for e in demo if e['command']=='17'])]:
    times=[t for _,key,t in events if key!=';']
    s=stats(times)
    commit=median(t for _,key,t in events if key==';')
    table.append(f"| {name} | {len(times)} | {s['median']:.2f} | {s['p95']:.2f} | {sum(t>=20 for t in times)} | {commit:.2f} |")
(root/'timings.md').write_text('\n'.join(table)+'\n')
def disk_events(suffix):
    with (root/f'disk{suffix}-keys.csv').open() as f:
        events=[(int(e['command']),e['key'],int(e['ns'])/1e6) for e in csv.DictReader(f)]
    from capacity import cabinet
    assert ''.join(key for _,key,_ in events)==''.join(cmd+';' for cmd,_ in cabinet()[0])
    return [(i,k,t) for i,k,t in events if i>44]
disk=[]
for suffix in ('','-2','-3'):
    events=disk_events(suffix)
    times=[t for _,k,t in events if k!=';']
    keys=stats(times)
    submit=stats([t for _,k,t in events if k==';'])
    disk.append(dict(typing=keys,submission=submit))
    table.append(f"| Completely full volume, run {len(disk)} | {len(times)} | {keys['median']:.2f} | {keys['p95']:.2f} | {sum(t>=20 for t in times)} | {submit['median']:.2f} |")
(root/'timings.md').write_text('\n'.join(table)+'\n')
(root/'disk-latency.json').write_text(json.dumps(disk,indent=2)+'\n')
