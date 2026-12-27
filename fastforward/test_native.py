from native import *
from cases import cases
from layout import N
def verify(batch,save=False):
    groups,screen=parts([c for c,_ in batch])
    font=here/'FastForward115.ttf'
    with Session(font) as s:
        print('FreeType',s.version,flush=True)
        assert not run(s,groups[1])
        transcript=[]
        for (cmd,want),group in zip(batch,groups):
            assert run(s,group),cmd
            transcript[:0]=[('$ '+cmd).rstrip(),*want.splitlines()]
        expected=(transcript+['']*H)[:H]
        for i,gid in enumerate(screen):
            actual=row(s,gid)
            assert actual==expected[i],(i,actual,expected[i])
        for g in reversed(groups):
            assert run(s,g[-1:]) and run(s,g)
        assert [row(s,g) for g in screen]==expected
        if save:
            (here/'evidence/glyphs.json').write_text(json.dumps([groups,screen],separators=(',',':'))+'\n')
            (here/'evidence/cases.json').write_text(json.dumps(batch,indent=1)+'\n')
        print('PASS',len(batch),'commands and',len(transcript),'rows, replay and scrollback',flush=True)
verify(cases,True)
# Fill beyond the ring and the visible window. All 100 ordinals remain distinct.
verify([('echo x > f','')]+[('echo y >> f','')]*3+[('cat f','x\ny\ny\ny')]*(N-4))
g,_=parts(['echo hi'])
other,_=parts(['echo no'])
with Session(here/'FastForward115.ttf') as s:
    assert not run(s,g[0][1:])
    assert run(s,g[0])
    assert not run(s,other[0])
    print('PASS incomplete input, retry and conflict')
from cases import filename_cases
verify(filename_cases)
verify([('echo '+letters,letters) for letters in ('abcdefghijklm','nopqrstuvwxyz','ABCDEFGHIJKLM','NOPQRSTUVWXYZ')])
