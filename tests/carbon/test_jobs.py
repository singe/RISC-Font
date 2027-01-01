"""Exercise every ordered composition, checking the rendered journal and status."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from itertools import product
from native import Session,run,parts,display,outline,here,H,json
from capacity import volume,wrap
programs=['pump','upper','lower','tally']
def apply(data,stage):
    if stage=='tally':return f'{len(data)} {sum(data)}\n'.encode()
    if stage=='pump':return data
    return getattr(data,stage)()
results=[]
def check(batch):
    groups,screen=parts([cmd for cmd,out in batch])
    history=[]
    with Session(here/'Carbon136.ttf') as s:
        for ids,(cmd,out) in zip(groups,batch,strict=True):
            assert run(s,ids),cmd
            if cmd.split()[0] in programs:
                pts=outline(s,ids[-1:]).points
                results.append(dict(cmd=cmd,slices=pts[1].y,rows=len(out),waits=[pts[i].y for i in range(3,7)]))
            history[:0]=wrap('$ '+cmd)+out
        expected=(history+['']*H)[:H]
        for replay in (False,True):
            if replay:
                for ids in reversed(groups):assert run(s,ids)
            for i,(got,want) in enumerate(zip(display(s,screen),expected,strict=True)):
                assert got==want,(i,got,want,expected[max(0,i-2):i+3])
    print('PASS',len(batch),'commands',batch[-2][0],flush=True)
def cases(source):
    for n in range(1,4):
        for stages in product(programs,repeat=n):
            data=source
            for op in stages:data=apply(data,op)
            cmd=' | '.join([stages[0]+' f',*stages[1:]])
            yield (cmd,[r for line in data.decode().splitlines() for r in wrap(line)])
for full in (False,True):
    setup=volume()[0] if full else ['echo AbC-Zx! > f']
    source=b''.join((c[5:-5]+'\n').encode() for c in setup) if full else b'AbC-Zx!\n'
    assert len(source)==(1524 if full else 8)
    batch=[(cmd,[]) for cmd in setup]
    for item in cases(source):
        if len(batch)>=52 or sum(len(out)+len(wrap('$ '+cmd)) for cmd,out in batch)+len(item[1])+3>H:
            check(batch)
            batch=[(cmd,[]) for cmd in setup]
        batch.extend([item,('status',['0'])])
    check(batch)
assert len(results)==168
check([('echo AbC > f',[]),('lower < f | upper',['ABC']),('tally < f',['4 240']),
       ('pump f | unknown',['ERR']),('status',['1']),('lower f | upper x',['ERR']),
       ('status',['1']),('pump f | tally | tally',['6 244']),('status',['0'])])
(output_dir('carbon','native')/'jobs.json').write_text(json.dumps(results,indent=2)+'\n')
