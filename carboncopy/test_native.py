from native import *
from cases import sheets,positioned
allgroups=[]

for batch in sheets:
    data=list(positioned(batch))
    groups=shape([c for _,c,_ in data],[i for i,_,_ in data],full=True)
    allgroups.append(groups)
    with Session(here/'CarbonCopy113.ttf') as session:
        print('FreeType',session.version)
        assert run(session,groups[1][:2*len(data[1][1])+2])=='!!'
        for (i,c,want),g in zip(data,groups):
            end=2*len(c)+2
            assert run(session,g[:end],c)==want,(i,c,want)
            # Force even unused candidates to be read while still blank.
            for j,gid in enumerate(g[end+2::2]):
                lines=want.splitlines()
                assert row(session,gid)==(lines[j] if j<len(lines) else '')
        for n in reversed(range(len(data))):
            i,c,want=data[n]
            end=2*len(c)+2
            g=groups[n][:end]
            assert run(session,g[-1:],c)==run(session,g,c)==want
            for j,line in enumerate(want.splitlines()):
                assert row(session,groups[n][end+2+j*2])==line
        candidates=[gid for (_,cmd,_),group in zip(data,groups) for gid in group[2*len(cmd)+4::2]]
        assert len(candidates)==len(set(candidates))
        print('PASS',len(batch),'commands, reverse journal, unique candidate IDs and automatic rows')
(here/'evidence/glyphs.json').write_text(json.dumps(allgroups,separators=(',',':'))+'\n')
(here/'evidence/cases.json').write_text(json.dumps(sheets,indent=1)+'\n')
with Session(here/'CarbonCopy113.ttf') as session:
    for g in shape(['true']*99):assert run(session,g,'true')==''
    assert run(session,shape(['echo hi'],[99])[0])=='!!'
    assert run(session,shape(['ls'],[99])[0],'ls')==''
    print('PASS last-line overflow and silent retry')
with Session(here/'CarbonCopy113.ttf') as session:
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
with Session(here/'CarbonCopy113.ttf') as session:
    for (cmd,want),group in zip(extra,shape([cmd for cmd,_ in extra],[i for i,_,_ in positioned(extra)])):
        actual=run(session,group,cmd)
        assert actual==want,(cmd,want,actual)
    print('PASS batch continuation, compiled pipeline, conditionals, quoting and punctuation')
