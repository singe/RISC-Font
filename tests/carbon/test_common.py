"""Compare actual mixed-job outlines, status and replay with independent byte streams."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from itertools import product
from functools import lru_cache
import subprocess,os,json
from native import Session,here,parts,display,run,outline,H,EXTRA
from capacity import common_file,wrap

classic=('cat','grep h','wc')
compiled=('lower','upper','pump','tally')
@lru_cache(None)
def reference(op,data):
    if op=='tally':return f'{len(data)} {sum(data)}\n'.encode(),0
    args={'lower':['tr','A-Z','a-z'],'upper':['tr','a-z','A-Z'],'pump':['cat']}.get(op,op.split())
    if args[0]=='grep':args=['grep','-F','--',args[1]]
    r=subprocess.run(args,input=data,stdout=subprocess.PIPE,env=dict(os.environ,LC_ALL='C'))
    assert r.returncode==0 or (args[0]=='grep' and r.returncode==1)
    return (b' '.join(r.stdout.split())+b'\n' if op=='wc' else r.stdout),r.returncode

def expected(stages,src):
    for op in stages:src,status=reference(op,src)
    rows=[]
    for line in src.splitlines(keepends=True):
        body=line.rstrip(b'\n').decode()
        rows.extend(wrap(body))
        if line.endswith(b'\n') and len(body)%32==0:rows.append('')
    while rows and not rows[-1]:rows.pop()
    return rows,status,len(src)
results=[]
def check(setup,data,sequences):
    cases=[(cmd,[],None) for cmd in setup]
    for ops in sequences:
        rows,status,n=expected(ops,data)
        cmd=' | '.join([ops[0]+' f',*ops[1:]])
        cases.extend([(cmd,rows,dict(command=cmd,input=len(data),output=n,status=status)),('status',[str(status)],None)])
    groups,screen=parts([cmd for cmd,_,_ in cases])
    history=[]
    with Session(here/'Carbon136.ttf') as s:
        for (cmd,rows,info),ids in zip(cases,groups,strict=True):
            assert run(s,ids),cmd
            history[:0]=wrap('$ '+cmd)+rows
            if info:
                o=outline(s,ids[-1:])
                info.update(slices=o.points[1].y,waits=[o.points[i].y for i in range(3,7)])
                assert 1<=info['slices']<=EXTRA+1 and info['waits'][1],info
                if len(cmd.split(' | '))==3:assert info['waits'][3],info
                results.append(info)
        assert len(history)<=H,len(history)
        for replay in (False,True):
            if replay:
                for ids in reversed(groups):assert run(s,ids)
            for i,(got,want) in enumerate(zip(display(s,screen),(history+['']*H)[:H],strict=True)):
                assert got==want,(got,want,history[max(0,i-2):i+3])
    print('PASS',len(sequences),len(data),sequences[-1],flush=True)
setup,src=common_file()
target=[('cat','lower','grep hello'),('pump','grep V','tally'),('cat','upper','wc'),
        ('lower','grep hello','wc'),('grep HELLO','lower','wc'),('cat','lower','grep absent'),
        ('lower','grep absent','wc'),('wc','upper','cat'),('pump','wc','tally'),
        ('cat','upper','grep HELLO'),('grep V','pump','grep V'),('pump','grep V','grep 47')]
check(setup,src,target[:6])
check(setup,src,target[6:])
check(['echo aaaaab > f','echo hello >> f','echo hi >> f'],b'aaaaab\nhello\nhi\n',
      [('cat','lower','grep aaab'),('upper','grep H','cat'),('pump','grep h','wc'),('pump','grep h','grep hi')])
check(['write f HellO'],b'HellO',[('cat','lower','grep hello'),('lower','grep hello','wc')])
check(['write f'],b'',[('cat','lower','grep hello'),('pump','grep x','wc')])
matrix=[ops for n in (2,3) for ops in product(classic+compiled,repeat=n)
        if any(op in classic for op in ops) and any(op in compiled for op in ops)]
assert len(matrix)==276
for i in range(0,len(matrix),24):
    check(['echo hEllO abc > f','echo hi >> f'],b'hEllO abc\nhi\n',matrix[i:i+24])
(output_dir('carbon','native')/'common.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS',len(results),'comparisons')
