"""Fresh GNU references, real Qt shaping and release FreeType outlines."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from native import Session,here,parts,run,outline,display,H,EXTRA
from capacity import pipeline,wrap
from pathlib import Path
import json,subprocess,tempfile,os

cases=pipeline()
src=b''.join((c[5:-5]+'\n').encode() for c,_ in cases[:16])
assert len(src)==1524
extra=['cat f|grep -o V|wc','cat f|grep -n V|wc','cat f|grep 0|wc',
       'cat f|sed s/V/Z/g|wc','cat f|grep -i v|wc','cat f|grep -c V|wc',
       'cat f|head -n 8|wc','echo abc|sed s/b/B/|wc','echo a b|wc',
       'cat f|grep -v xyz|wc','cat f|grep 47VV|wc']
checks={}
with tempfile.TemporaryDirectory() as tmp:
    Path(tmp,'f').write_bytes(src)
    for c in [c for c,_ in cases[16:-1]]+extra:
        data=b''
        sizes=[]
        for stage in c.split('|'):
            proc=subprocess.run(stage.split(),cwd=tmp,input=data,capture_output=True,env=dict(os.environ,LC_ALL='C'))
            assert proc.returncode in (0,1) and not proc.stderr
            data=proc.stdout
            sizes.append(len(data))
        assert proc.returncode==0
        result=' '.join(data.decode().split())
        if c in extra:cases.append((c,[result]))
        else:assert dict(cases)[c]==[result]
        checks[c]=dict(stage_bytes=sizes[:-1],wc=result)
assert checks[cases[16][0]]['stage_bytes']==[1524,180]
cases.extend([('cat f|grep V|wc > h',[]),('cat h',['2 2 180']),
              ('echo one|wc|wc',['1 3 6']),('cat f|grep V|wc',['2 2 180']),
              ('cat f|grep V|sort',['PIPE FULL']),('status',['1']),
              ('wc f',['16 16 1524'])])
groups,screen=parts([cmd for cmd,_ in cases])
expected=[]
with Session(here/'Carbon136.ttf') as s:
    for (cmd,rows),ids in zip(cases,groups,strict=True):
        assert run(s,ids),cmd
        k=outline(s,ids[-1:]).points[1].y
        assert 1<=k<=EXTRA+1
        if cmd in checks:
            assert checks[cmd].setdefault('slices',k)==k
            print(cmd,checks[cmd],flush=True)
        expected[:0]=wrap('$ '+cmd)+rows
    assert len(expected)<=H
    for replay in (False,True):
        if replay:
            for ids in reversed(groups):assert run(s,ids)
        for i,(actual,want) in enumerate(zip(display(s,screen),(expected+['']*H)[:H],strict=True)):
            assert actual==want,(i,actual,want)
(output_dir('carbon','native')/'pipeline.json').write_text(json.dumps(checks,indent=2)+'\n')
print('PASS',len(checks),'GNU comparisons, redirection, fallback, replay')
