"""Exercise the real three-page binary, its cache and LRU replacements."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from native import Session,parts,here,run,outline,display
from capacity import cut_file,wrap
from fontTools.ttLib import TTFont
from font.ttasm import read
from pathlib import Path
import json,tempfile
from kernel.paging_plan import plan,STRIDE,FRAME
font=here/'Carbon136.ttf'
meta=json.loads((here/'banks.json').read_text())
app=meta['table']
assert app['bytes']==(here.parent/'userland/tasks/table.bin').stat().st_size>1600
assert len(app['bounds'])==4
for n in [4,796,800,804,1600,1604,2400,2404,3204,4004,4804,STRIDE]:
    cuts=plan(bytes(n))
    assert cuts[0]==0 and cuts[-1]==n and all(0<b-a<=FRAME and not b%4 for a,b in zip(cuts,cuts[1:]))
def check(setup,jobs):
    groups,screen=parts(setup+[c for c,_ in jobs])
    trace=[]
    with Session(font) as s:
        for ids in groups[:len(setup)]:assert run(s,ids)
        for (c,expected),ids in zip(jobs,groups[len(setup):],strict=True):
            assert run(s,ids),c
            pts=outline(s,ids[-1:]).points
            row=dict(command=c,slices=pts[1].y,entry_misses=pts[8].y,
                     crossings=pts[13].y,hits=pts[14].y,evictions=pts[15].y)
            trace.append(row)
            want=wrap('$ '+c)+expected
            got=display(s,screen)
            assert got[:len(want)]==want,(want,got[:len(want)])
            print(row,flush=True)
        before=display(s,screen)
        for ids in reversed(groups):assert run(s,ids)
        assert display(s,screen)==before
    return trace
setup,data=cut_file()
numbered=[str(i)+':'+line.split(':')[1].lower() for i,line in enumerate(data.decode().splitlines(),1)]
job=('table -n -l 2 f',numbered)
trace=check(setup,[job,job,('cat f|table -n -l 2|wc',['16 16 135']),('table 2 f|lower|wc',['16 16 96'])])
assert trace[0]['crossings']-trace[0]['hits']==2 and trace[0]['entry_misses']==1
assert trace[1]['crossings']==trace[1]['hits']>0 and trace[1]['entry_misses']==0
assert trace[0]['evictions']==trace[1]['evictions']==0
# A B C A D C B distinguishes LRU from FIFO and from always replacing the last way.
a,b,c,d=('printf a',['a']),('basename /x/b',['b']),('dirname c/z',['c']),('expr length abc',['3'])
lru=check([], [a,b,c,a,d,c,b,a])
assert [r['entry_misses'] for r in lru]==[1,1,1,0,1,0,1,1]
assert [r['evictions'] for r in lru]==[0,0,0,0,1,0,1,1]
# The third page must be necessary even when the first two remain intact.
small,_=parts(['echo red:blue > f','table -u 2 f'])
with tempfile.TemporaryDirectory() as d,TTFont(font,recalcBBoxes=False) as f:
    lib=f['glyf'][f.getGlyphName(small[-1][-26])].components[0].glyphName
    program=f['glyf'][lib].program
    raw=program.getBytecode()
    key=bytes(read(65431).eq(app['id']+2).code)
    assert raw.count(key)==1
    program.fromBytecode(raw.replace(key,bytes(read(65431).eq(255).code)))
    tmp=Path(d)/'no-format.ttf';f.save(tmp)
    with Session(tmp) as s:assert run(s,small[0]) and not run(s,small[1])
    with Session(font) as s:assert all(run(s,g) for g in small)
(output_dir('carbon','native')/'vm.json').write_text(json.dumps(dict(program=app,full=trace,lru=lru,missing_third_rejected=True),indent=2)+'\n')
print('PASS third-page control, full file, hot and cold execution, LRU and replay')
