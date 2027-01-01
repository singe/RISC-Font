"""Match the three-task release against GNU tr and inspect all stacks at glyph boundaries."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from native import *
from capacity import round_robin,wrap
from fontTools.ttLib import TTFont
from font.ttasm import Emitter,Expr,ex
import tempfile
font=here/'Carbon136.ttf'
results=[]
def test(writes,source):
    lower=subprocess.check_output(['tr','A-Z','a-z'],input=source,env={'LC_ALL':'C'})
    assert lower==source.lower()
    result=[f'{len(source)} {sum(lower)}']
    cases=[(cmd,[]) for cmd in writes]+[
        ('pump f | lower | tally',result),('status',['0']),
        ('pump f | tally',[f'{len(source)} {sum(source)}']),
        ('pump f|lower|tally',result),('status',['0']),
        ('pump ghost|lower|tally',['ERR']),('status',['1'])]
    groups,screen=parts([cmd for cmd,_ in cases])
    want=[]
    with Session(font) as s:
        for (cmd,out),ids in zip(cases,groups,strict=True):
            assert run(s,ids),cmd
            o=outline(s,ids[-1:])
            slices=o.points[1].y
            waits=[o.points[i].y for i in range(3,7)]
            if cmd.startswith('pump f') and 'lower' in cmd:
                a,b=[max(1,(len(source)+k-1)//k) for k in (128,64)]
                assert waits==[a-1,a,b-1,b],(cmd,len(source),waits)
                assert 0<slices<=EXTRA+1
                results.append(dict(command=cmd,size=len(source),before=sum(source),after=sum(lower),waits=waits,slices=slices))
            want[:0]=wrap('$ '+cmd)+out
        for replay in (False,True):
            if replay:
                for ids in reversed(groups):assert run(s,ids)
            for i,(got,expected) in enumerate(zip(display(s,screen),(want+['']*H)[:H],strict=True)):
                assert got==expected,(len(source),i,got,expected)
    print('PASS',len(source),result,flush=True)
    return groups
writes=[c for c,_ in round_robin()[:16]]
groups=test(writes,b''.join((cmd[5:-5]+'\n').encode() for cmd in writes))
# Read the saved VM state after each non-final execution glyph. Use a
# diagnostic copy so all functional tests above use the release unchanged.
with tempfile.TemporaryDirectory() as tmp, TTFont(font) as f:
    base=f['glyf'][f.getGlyphName(groups[-1][-1])].components[0].glyphName
    gid=max(i for i,name in enumerate(f.getGlyphOrder()) if f['glyf'][name].isComposite() and getattr(f['glyf'][name],'program',None) and f['glyf'][name].components[0].glyphName==base)
    assert all(gid not in ids for ids in groups)
    e=Emitter();e.code.append(0);e.put(0,'SZP2')
    # Pending flag, live PC and SP, then RAM 0x4640..0x4a97.
    indices=[38144,32432+64,32432+2]+[32432+128+a-0x44c0 for a in range(0x4640,0x4a98)]
    for i in indices:e.put(Expr(ex(i).code+[0x46]))
    e.put(1,'SZP2')
    for j in reversed(range(len(indices))):e.put(j,'SWAP','SCFS')
    f['glyf'][f.getGlyphName(gid)].program=e.program()
    f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(e.code))
    path=Path(tmp)/'probe.ttf';f.save(path)
    trace=[]
    with Session(path) as s:
        for ids in groups[:16]:assert run(s,ids)
        for ids in groups[16:17]:
            assert run(s,ids[:-EXTRA])
            for g in ids[-EXTRA:]:
                o=outline(s,[gid])
                if o.points[0].y:
                    pc,sp=o.points[1].y,o.points[2].y
                    mem=bytes(o.points[i].y for i in range(3,len(indices)))
                    def word(off):return int.from_bytes(mem[off:off+4],'little')
                    saved=[word(i) for i in (4,8,12)]
                    assert all(lo<=v<lo+256 for lo,v in zip((0x4700,0x4800,0x4900),saved)),saved
                    assert 0x4700<=sp<=0x4a00
                    trace.append(dict(pc=pc,sp=sp,stacks=saved,waits=[word(j) for j in (36,40,996,1000)],
                                      states=[word(j) for j in (1096,1100,1104)]))
                assert run(s,[g])
    assert len(trace)==results[0]['slices']-1
    print('PASS stack snapshots',len(trace),flush=True)
test(["write f"],b"")
test(["write f "+"d"*100],b"d"*100)
test(["write f "+"X"*97],b"X"*97)
for n in [1,31,32,33,63,64,65,95,96,127,128,129,191,192,193,255,256,257]:
    # Several short lines, a mixture of mapped characters and punctuation.
    lines=[('AzZ0!B'+str(i)+'xY')*10 for i in range((n+58)//59)]
    lines=[v[:min(59,n-59*i)-1] for i,v in enumerate(lines)]
    test(['echo '+x+' >> f' if x else 'echo >> f' for x in lines],''.join(x+'\n' for x in lines).encode())
(output_dir('carbon','native')/'robin.json').write_text(json.dumps(dict(results=results,checkpoints=trace),indent=2)+'\n')
