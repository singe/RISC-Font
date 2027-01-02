"""Pool all keystrokes without excluding cold starts or slow events."""
import json,statistics,sys
from pathlib import Path

folder=Path(sys.argv[1])
summary={}
for engine in ['qt',sys.argv[2]]:
    samples=[]
    stages=[]
    slow=[]
    for n in range(10):
        report=json.loads((folder/engine/f'{n}.json').read_text())
        keys=report['keys_ms']
        assert len(keys)==1000 and report['phase']==str(n)
        timing=iter(report.get('stages',[]))
        i=0
        for cmd in report['commands']:
            for j,char in enumerate(cmd):
                stage=next(timing) if engine=='chromium' else None
                if stage:stages.append(stage)
                if keys[i]>=20:
                    slow.append(dict(phase=n,index=i,command=cmd,offset=j,ms=keys[i],stage=stage))
                i+=1
            if engine=='chromium':next(timing)  # submission, recorded separately
        assert next(timing,None) is None and i==1000
        samples.extend(keys)
    samples.sort()
    assert len(samples)==10000
    stats=dict(keys=len(samples),median=statistics.median(samples),p95=samples[9499],
               p99=samples[9899],maximum=max(samples),at_least_20=len(slow),
               below_20_percent=(len(samples)-len(slow))/100,met_target=len(slow)<=1)
    if stages:
        stats['median_stages_ms']=[round(statistics.median(a),3) for a in list(zip(*stages))[:4]]
    print('HAIR-TRIGGER',engine,json.dumps(stats))
    summary[engine]=dict(**stats,outliers=slow)
(folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for stats in summary.values():assert stats['p99']<20
