"""Compare the actual file records to GNU streams in a diagnostic font copy.
Also exercise the identical commands on the untouched TTF and verify replay.
"""
from repo_paths import ROOT
from carbon.run_results import output_dir
from native import *
from capacity import common_file,wrap
from fontTools.ttLib import TTFont
from font.ttasm import Emitter,Expr,ex
import hashlib,tempfile,os
setup,source=common_file()
font=test_font
probe_read,probe_write=(263,262) if current_editor else (199,198)
matched=b''.join(x for x in source.lower().splitlines(True) if b'hello' in x)
assert len(matched)==276
def ref(data,*ops):
    for op in ops:
        r=subprocess.run(op.split(),input=data,stdout=subprocess.PIPE,env=dict(os.environ,LC_ALL='C'))
        assert r.returncode==0
        data=r.stdout
    return data
checks=[]
def add(cmd,data,rc=0,lines=None):
    checks.append((cmd,data,rc,lines or []))
add('cat f | lower | grep hello > g',matched)
add('wc g',matched,0,['3 3 276'])
add('cat g',matched,0,[r for line in matched.decode().splitlines() for r in wrap(line)])
add('lower < f|grep hello >> g',matched*2)
add('upper f|grep missing > g',b'',1)
add('cat f|grep V|cat > g',ref(source,'grep V'))
add('rev f | rev | cat > g',source)
add('pump f >> g',source,1,['REDIR FULL'])
add('lower f > f',source,1,['REDIR ERR'])
add('cat f|tr A Z|tac > g',ref(source,'tr A Z','tac'))
add('cat f|lower|tail -n 2 > g',ref(source.lower(),'tail -n 2'))
add('tac f|head -n 3|rev > g',ref(source,'tac','head -n 3','rev'))
add('head -n 1 f|upper >> g',checks[-1][1]+ref(source.upper(),'head -n 1'))
add('rev f | grep O | wc > g',b' '.join(ref(source,'rev','grep O','wc').split())+b'\n')
add('upper f | cat | cat > g',source.upper())
add('tail -n 0 f > g',b'')
add('lower < f | head -n 0 > g',b'')
add('tail f > g',ref(source,'tail'))
add('rev f|tr aa b > g',checks[-1][1],1,['ERR'])
add('rev f|tail -n 129 > g',checks[-1][1],1,['ERR'])
add('pump f|lower|tally > g',f'1524 {sum(source.lower())}\n'.encode())
add('rev f|tr A a|rev > g',ref(source,'tr A a'))
add('tail -n 1 f >> g',checks[-1][1],1,['REDIR FULL'])
add('cat f | lower | grep hello > g',matched)
def batch(subset,setup=setup,source=source):
    cases=[(c,None,[]) for c in setup]
    for cmd,want,rc,lines in subset:
        cases.extend([(cmd,want,lines),('status',None,[str(rc)])])
    groups,screen=parts([c for c,_,_ in cases])
    def exercise(path,probe=None):
        expected=[];trace=[]
        with Session(path) as s:
            def verify(data):
                if probe is None:return
                o=outline(s,[probe])
                for i,want in enumerate((source,data)):
                    raw=bytes(o.points[i*1536+j].y for j in range(1536))
                    size=int.from_bytes(raw[8:12],'little')
                    assert size==len(want) and raw[12:12+size]==want,(cmd,i,size,len(want),raw[12:12+size][:45],want[:45])
            for (cmd,want,lines),ids in zip(cases,groups,strict=True):
                assert run(s,ids),cmd
                expected[:0]=wrap('$ '+cmd)+lines
                if want is not None:
                    k=outline(s,ids[-1:]).points[1].y
                    assert 1<=k<=EXTRA+1,(cmd,k)
                    trace.append(dict(command=cmd,slices=k,bytes=len(want),sha256=hashlib.sha256(want).hexdigest()))
                    print(cmd,k,len(want),flush=True)
                    verify(want)
            assert len(expected)<=H
            for replay in (False,True):
                if replay:
                    for ids in reversed(groups):assert run(s,ids)
                for i,(actual,want) in enumerate(zip(display(s,screen),(expected+['']*H)[:H],strict=True)):
                    assert actual==want,(i,actual,want,expected[max(0,i-2):i+4])
                verify(subset[-1][1])
        return trace
    trace=exercise(font)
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
            extra.fdef(probe_read,lambda:(extra.call(152),extra.put(read(65513)),extra.ws(65512,read(65512)+1)))
            f["fpgm"].program=extra.program()
            e.ws(65512,0);e.loop(3072,probe_read)
            e.put(1,'SZP2')
            for j in reversed(range(3072)):e.put(j,'SWAP','SCFS')
            f['glyf'][f.getGlyphName(gid)].program=e.program()
            f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(e.code))
            test=Path(tmp)/'readback.ttf';f.recalcBBoxes=False;f.save(test)
        assert exercise(test,gid)==trace
    return trace
if __name__=="__main__":
    trace=batch(checks[:11])+batch(checks[11:])
    (output_dir('carbon','native')/'redirect.json').write_text(json.dumps(trace,indent=2)+'\n')
    print('PASS',len(trace),'file checkpoints, statuses and replay')
