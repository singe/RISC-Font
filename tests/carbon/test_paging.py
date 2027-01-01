"""Check both execution pages, the returned PC and an absent continuation."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from native import Session,parts,here,run,outline,display,shape,PREFIX,STOP,markers
from capacity import cut_file,wrap
from fontTools.ttLib import TTFont
from font.ttasm import read
from kernel.paging_plan import plan,STRIDE
import json, tempfile, subprocess
from pathlib import Path
font=here/'Carbon136.ttf'
image=(here.parent/'userland/tasks/fields.bin').read_bytes()
catalog=json.loads((here/'banks.json').read_text())
app=catalog['fields']
assert len(image)==app['bytes']>800 and app['pages']==2
assert 0<len(image)-app['bounds'][1]<=800 and 0<app['bounds'][1]<=800
assert plan(image)==app['bounds']
try:plan(bytes(STRIDE+4))
except ValueError:pass
else:raise AssertionError("oversize image accepted")
setup,data=cut_file()
def cut(arg,src=data):
    return subprocess.check_output(['cut','-d:', '-f'+arg],input=src).decode().splitlines()
both=cut('1,2')
colors=cut('2')
jobs=[('fields 1-2 f',both,2),('fields 1-2 f',both,2),
      ('cat f|fields -o, 1,2|wc',['16 16 144'],2),
      ('cat f|lower|fields 2',[s.lower() for s in colors],2),
      ('fields 1-2 f|fields 2|wc',['16 16 96'],4)]
groups,screen=parts(setup+[job[0] for job in jobs])
results=[]
with Session(font) as s:
    for ids in groups[:len(setup)]:assert run(s,ids)
    for (cmd,rows,n),ids in zip(jobs,groups[len(setup):],strict=True):
        print(cmd,flush=True)
        assert run(s,ids),cmd
        pts=outline(s,ids[-1:]).points
        faults,slices=pts[13].y,pts[1].y
        assert n==faults and 1<=slices<=27,(cmd,faults,slices)
        hits,evictions=pts[14].y,pts[15].y
        expected=wrap('$ '+cmd)+rows
        assert display(s,screen)[:len(expected)]==expected
        results.append(dict(cmd=cmd,slices=slices,faults=faults,hits=hits,evictions=evictions,rows=rows))
        print(cmd,slices,faults,flush=True)
    before=display(s,screen)
    for g in reversed(groups):assert run(s,g)
    assert before==display(s,screen)
# A draft keeps the same display IDs and drops the five completed writer trains.
prefix=PREFIX+''.join(c+';' for c in setup)
done,draft=shape(prefix+STOP+markers,prefix+'cat f'+STOP+markers)
assert done[-len(screen):]==draft[-len(screen):]
assert len(done)-len(draft)>500
# Disable only the page-one tag. A page-zero command in that same component
# must still work, but a transfer into the fields parser cannot complete.
control_cmd=next(n for n,v in catalog.items() if n in ('printf','basename','dirname','expr'))
args={'printf':'abc','basename':'/a/b','dirname':'/a/b','expr':'length abc'}
pair,_=parts([control_cmd+' '+args[control_cmd],'fields 2 f'])
small,_=parts(['echo a:b > f','fields 2 f'])
with tempfile.TemporaryDirectory() as d,TTFont(font,recalcBBoxes=False) as f:
    lib=f['glyf'][f.getGlyphName(small[-1][-26])].components[0].glyphName
    program=f['glyf'][lib].program
    original=program.getBytecode()
    pattern=bytes(read(65431).eq(1+app['id']).code)
    assert original.count(pattern)==1
    program.fromBytecode(original.replace(pattern,bytes(read(65431).eq(255).code)))
    tmp=Path(d)/'without-second.ttf'
    f.save(tmp)
    with Session(tmp) as s:assert run(s,pair[0])
    with Session(tmp) as s:assert run(s,small[0]) and not run(s,small[1])
    with Session(font) as s:assert all(run(s,g) for g in small)
(output_dir('carbon','native')/'paging.json').write_text(json.dumps(dict(program=app,results=results,
        missing_second_page_rejected=True,draft_glyphs=len(draft),submitted_glyphs=len(done)),indent=2)+'\n')
print('PASS page refill in each stage, repeat, replay, draft, second-page control')
