"""Exercise compiled task pairs against independent byte and character references."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from native import *
from capacity import context_pairs,wrap
import tempfile
from fontTools.ttLib import TTFont
from font.ttasm import Emitter,Expr,ex

font=here/'Carbon136.ttf'
results=[]
def test(writes,src):
    checksum=sum(src)
    lower=subprocess.check_output(['tr','A-Z','a-z'],input=src,env={'LC_ALL':'C'})
    assert lower==src.lower()
    expected_lower=[]
    for row in lower.splitlines(keepends=True):
        text=row.rstrip(b'\n').decode()
        expected_lower.extend(wrap(text))
        if row.endswith(b'\n') and len(text)%32==0:expected_lower.append('')
    while expected_lower and not expected_lower[-1]:expected_lower.pop()
    result=[f'{len(src)} {checksum}']
    cases=[(c,[]) for c in writes]+[('pump f | tally',result),('status',['0']),
        ('pump f|lower',expected_lower),('pump f|tally',result),('status',['0']),
        ('pump ghost | tally',['ERR']),('status',['1'])]
    groups,screen=parts([cmd for cmd,_ in cases])
    want=[]
    with Session(font) as s:
        for (cmd,out),ids in zip(cases,groups,strict=True):
            assert run(s,ids),cmd
            o=outline(s,ids[-1:])
            slices,full,empty=[o.points[i].y for i in (1,3,4)]
            if cmd.startswith('pump f'):
                batches=max(1,(len(src)+63)//64)
                assert (full,empty)==(batches-1,batches),(cmd,len(src),full,empty)
                if len(src)==1524:assert slices>1
                results.append(dict(cmd=cmd,n=len(src),sum=checksum,full=full,empty=empty,slices=slices))
            else:assert not full and not empty
            want[:0]=wrap('$ '+cmd)+out
        for replay in (False,True):
            if replay:
                for ids in reversed(groups):assert run(s,ids)
            for i,(got,expected) in enumerate(zip(display(s,screen),(want+['']*H)[:H],strict=True)):
                assert got==expected,(len(src),i,got,expected)
    print('PASS',len(src),checksum,flush=True)
    return groups
writes=[cmd for cmd,_ in context_pairs()[:16]]
src=b''.join((cmd[5:-5]+'\n').encode() for cmd in writes)
groups=test(writes,src)
# Read the saved VM state after each non-final execution glyph. Use a
# diagnostic copy so all functional tests above use the release unchanged.
with tempfile.TemporaryDirectory() as tmp, TTFont(font) as f:
    base=f['glyf'][f.getGlyphName(groups[-1][-1])].components[0].glyphName
    gid=max(i for i,name in enumerate(f.getGlyphOrder()) if f['glyf'][name].isComposite() and getattr(f['glyf'][name],'program',None) and f['glyf'][name].components[0].glyphName==base)
    assert all(gid not in ids for ids in groups)
    e=Emitter();e.code.append(0);e.put(0,'SZP2')
    # Pending flag, live PC and SP, then RAM 0x4640..0x48ff.
    indices=[38144,32432+64,32432+2]+[32432+128+a-0x44c0 for a in range(0x4640,0x4900)]
    for i in indices:e.put(Expr(ex(i).code+[0x46]))
    e.put(1,'SZP2')
    for j in reversed(range(len(indices))):e.put(j,'SWAP','SCFS')
    f['glyf'][f.getGlyphName(gid)].program=e.program()
    f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(e.code))
    path=Path(tmp)/'probe.ttf';f.save(path)
    trace=[]
    with Session(path) as s:
        for ids in groups[:16]:assert run(s,ids)
        for ids in groups[16:19]:
            assert run(s,ids[:-EXTRA])
            for g in ids[-EXTRA:]:
                o=outline(s,[gid])
                if o.points[0].y:
                    pc,sp=o.points[1].y,o.points[2].y
                    mem=bytes(o.points[i].y for i in range(3,len(indices)))
                    def word(off):return int.from_bytes(mem[off:off+4],'little')
                    p,c=word(4),word(8)
                    assert 0x4700<=p<0x4800 and 0x4800<=c<0x4900,(hex(p),hex(c))
                    assert 0x4700<=sp<=0x4900
                    trace.append(dict(pc=pc,sp=sp,producer_sp=p,consumer_sp=c,full=word(36),empty=word(40)))
                assert run(s,[g])
    assert any(t['sp']<0x4800 for t in trace) and any(t['sp']>0x4800 for t in trace)
    print('PASS snapshots on both stacks',len(trace),flush=True)
test(["write f"],b"")
test(["write f "+"d"*100],b"d"*100)
test(["write f "+"X"*97],b"X"*97)
for n in [1,36,37,38,63,64,65,96,97,98,127,128,129,193,257]:
    # Several short lines, a mixture of mapped characters and punctuation.
    lines=[('AzZ0!B'+str(i)+'xY')*10 for i in range((n+58)//59)]
    lines=[v[:min(59,n-59*i)-1] for i,v in enumerate(lines)]
    test(['echo '+x+' >> f' if x else 'echo >> f' for x in lines],''.join(x+'\n' for x in lines).encode())
(output_dir('carbon','native')/'contexts.json').write_text(json.dumps(dict(results=results,checkpoints=trace),indent=2)+'\n')
