"""Read the in-font cache counters and independently check rendered output."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import json, tempfile,base64
from fontTools.ttLib import TTFont
from native import Session,parts,here,run,outline,display
from capacity import cut_file
font=here/'Carbon136.ttf'
catalog=json.loads((here/'banks.json').read_text())
setup,data=cut_file()
joined=b','.join(x.split(b':')[1] for x in data.splitlines())+b'\n'
enc=lambda x:base64.encodebytes(x)
a=('cut -d: -f2 f|paste -sd,|base64',enc(joined))
b=('cut -d: -f2 f|xargs|base64',enc(joined.replace(b',',b' ')))
c=('printf abc|base64|base64',enc(enc(b'abc')))
jobs=[a,a,b,c,a]
groups,screen=parts(setup+[cmd for cmd,_ in jobs])
report=[]
with Session(font) as s:
    current=[[] for _ in range(3)]
    for g in groups[:len(setup)]:assert run(s,g)
    for (cmd,expected),g in zip(jobs,groups[len(setup):],strict=True):
        assert run(s,g),cmd
        pts=outline(s,g[-1:]).points
        slices=pts[1].y
        assert 1<=slices<=27
        counts=[pts[i].y for i in range(7,13)]
        ids=[catalog[p.split()[0]]['id'] for p in cmd.split('|')]
        misses=[i for i in range(3) if ids[i] not in current[i]]
        assert counts==[3,len(misses),sum(len(current[i])==3 for i in misses),*ids],counts
        for cache,key in zip(current,ids):
            if key in cache:cache.remove(key)
            cache.insert(0,key)
            del cache[3:]
        lines=[line[j:j+32] for line in ('$ '+cmd+'\n'+expected.decode()).splitlines() for j in range(0,len(line),32)]
        rows=display(s,screen)
        assert rows[:len(lines)]==lines,(rows[:8],lines)
        report.append(dict(job=cmd,counts=counts,slices=slices,output=lines))
        print(cmd,counts,flush=True)
# Suppress the first loader, keeping the shaping tables and firmware intact.
with tempfile.TemporaryDirectory() as d,TTFont(font,recalcBBoxes=False) as f:
    from pathlib import Path
    g=parts(['printf abc'])[0][0]
    lib=f['glyf'][f.getGlyphName(g[-26])].components[0].glyphName
    f['glyf'][lib].program.fromBytecode(b'')
    tmp=Path(d)/'control.ttf'
    f.save(tmp)
    with Session(tmp) as s:assert not run(s,g)
(output_dir('carbon','native')/'banks.json').write_text(json.dumps(dict(trace=report,missing_loader_rejected=True),indent=2)+'\n')
print('PASS cold, warm, partial replacement and reuse, missing library')
