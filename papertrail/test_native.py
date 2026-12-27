from native import *
from cases import cases
groups=shape([c for c,_ in cases])
assert len(set(g[-1] for g in groups))==100
(here/'evidence/glyphs.json').write_text(json.dumps(groups,separators=(',',':'))+'\n')
(here/'evidence/cases.json').write_text(json.dumps(cases,indent=1)+'\n')
with Session(here/'PaperTrail111.ttf') as session:
    print('FreeType',session.version)
    def verify(i,g):
        out=run(session,g,cases[i][0])
        assert out==cases[i][1],(i,cases[i],out)
    assert run(session,groups[1])=='!!'
    for i in range(98):verify(i,groups[i])
    for i in reversed(range(98)):
        verify(i,groups[i][-1:])
        verify(i,groups[i])
    verify(98,groups[98]);verify(99,groups[99])
    print('PASS 100 commands, reverse replay with and without writers, then two live reads')
with Session(here/'PaperTrail111.ttf') as session:
    seq=shape(['write a hi','cat a'])
    assert run(session,seq[0][:2]+seq[0][3:])=='!!'
    assert run(session,seq[0])==''
    assert run(session,shape(['write a no'])[0])=='!!'
    assert run(session,seq[1])=='HI'
    print('PASS missing digit, retry and same-length conflict')
extra=[
 ('writeln s echo one',''),('writeln s echo two',''),('batch s','JOB READY'),
 ('resume',''),('resume','ONE'),('resume',''),('resume','TWO'),
 ('cat s','ECHO ONE\nECHO TWO'),('load rgrep','LOADED'),('rgrep one < s','ECHO ONE'),
 ('load rcat','LOADED'),('rcat s | rgrep two','ECHO TWO'),
 ('true && echo yes','YES'),('false || echo yes','YES'),('echo "a b"','A B'),
 ('echo $?','0'),('echo Abc123!?@#%','ABC123!?@#%')]
with Session(here/'PaperTrail111.ttf') as session:
    for (cmd,want),group in zip(extra,shape([cmd for cmd,_ in extra])):
        actual=run(session,group,cmd)
        assert actual==want,(cmd,want,actual)
    print('PASS batch continuation, compiled pipeline, conditionals, quoting and punctuation')
