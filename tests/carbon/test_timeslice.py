"""Run the release unchanged, then repeat with a read-only test outline for byte checks."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import hashlib,subprocess,tempfile
from native import *
from capacity import processing,wrap
from font.layout import BLOCKS
from fontTools.ttLib import TTFont
from font.ttasm import Emitter,Expr,ex
cases=processing()
groups,screen=parts([cmd for cmd,_ in cases])
source=b''.join((cmd[5:-5]+'\n').encode() for cmd,_ in cases[:16])
assert len(source)==1524
def linux(*args):
    return subprocess.check_output(args,input=source)
target=linux('sed','s/V/Z/g')
assert target[-2:]==b'Z\n' and source[-2:]==b'V\n'
assert linux('wc').split()==[b'16',b'16',b'1524'] and linux('grep','-c','V')==b'2\n'
font=here/'Carbon136.ttf'
def exercise(path,probe=None):
    expected=[];trace=[]
    with Session(path) as s:
        for (cmd,out),ids in zip(cases,groups):
            assert run(s,ids[:-EXTRA]),cmd
            counts=[]
            for gid in ids[-EXTRA:]:
                o=outline(s,[gid])
                assert o.points[0].y==1,cmd
                counts.append(o.points[1].y)
            k=counts[-1]
            assert 1<=k<=EXTRA+1 and counts==[0]*max(0,k-2)+[k]*(EXTRA-max(0,k-2)),(cmd,counts)
            trace.append([cmd,k])
            expected[:0]=wrap('$ '+cmd)+out
        assert all(n>1 for cmd,n in trace[-5:-1])
        for again in (False,True):
            if again:
                for ids in reversed(groups):assert run(s,ids)
            assert display(s,screen)==(expected+['']*H)[:H]
            if probe:
                o=outline(s,[probe])
                for i,want in enumerate([source,target]):
                    record=bytes(o.points[i*1536+j].y for j in range(1536))
                    assert int.from_bytes(record[8:12],'little')==len(want)
                    assert record[12:]==want
    return trace
trace=exercise(font)
print('Release font',trace[-5:],flush=True)
with tempfile.TemporaryDirectory() as tmp:
    # Repurpose a continuation from unused slot 100 in the test copy only.
    # Read the first two file records as coordinates of the diagnostic glyph.
    with TTFont(font) as f:
        gid=max(gid for gid,name in enumerate(f.getGlyphOrder()) if f['glyf'][name].isComposite() and getattr(f['glyf'][name],'program',None) and f['glyf'][name].components[0].glyphName==f['glyf'][f.getGlyphName(groups[-1][-1])].components[0].glyphName)
        assert all(gid not in g for g in groups)
        e=Emitter();e.code.append(0)
        e.put(0,'SZP2')
        extra=Emitter();extra.code.extend(f["fpgm"].program.getBytecode())
        from font.ttasm import read
        extra.fdef(199,lambda:(extra.call(152),extra.put(read(65513)),extra.ws(65512,read(65512)+1)))
        f["fpgm"].program=extra.program()
        e.ws(65512,0);e.loop(3072,199)
        e.put(1,'SZP2')
        for j in reversed(range(3072)):e.put(j,'SWAP','SCFS')
        f['glyf'][f.getGlyphName(gid)].program=e.program()
        f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(e.code))
        test=Path(tmp)/'readback.ttf';f.recalcBBoxes=False;f.save(test)
    assert exercise(test,gid)==trace
result=dict(slices=trace,maximum_per_slice=128*BLOCKS,bytes_checked=len(target),
            source_sha256=hashlib.sha256(source).hexdigest(),result_sha256=hashlib.sha256(target).hexdigest())
(output_dir('carbon','native')/'slices.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS source and result bytes before and after replay')
