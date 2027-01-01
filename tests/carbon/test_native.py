from repo_paths import ROOT
from carbon.run_results import output_dir, reports
from native import *
from cases import cases
from font.layout import N
def verify(batch,save=False):
    groups,screen=parts([c for c,_ in batch])
    font=test_font
    with Session(font) as s:
        print('FreeType',s.version,flush=True)
        assert not run(s,groups[1])
        transcript=[]
        for (cmd,want),group in zip(batch,groups):
            assert run(s,group),cmd
            if current_editor and cmd=='ls':want=want.replace(' ','\n')
            transcript[:0]=[('$ '+cmd).rstrip(),*want.splitlines()]
        expected=(transcript+['']*H)[:H]
        for i,actual in enumerate(display(s,screen)):
            assert actual==expected[i],(i,actual,expected[i])
        for g in reversed(groups):
            assert run(s,g[-1:]) and run(s,g)
        assert display(s,screen)==expected
        if save:
            dest=output_dir('carbon','native')
            (dest/'glyphs.json').write_text(json.dumps([groups,screen],separators=(',',':'))+'\n')
            (dest/'cases.json').write_text(json.dumps(batch,indent=1)+'\n')
        print('PASS',len(batch),'commands and',len(transcript),'rows, replay and scrollback',flush=True)
verify(cases,True)
# Fill beyond the ring and the visible window. All 100 ordinals remain distinct.
verify([('echo x > f','')]+[('echo y >> f','')]*3+[('cat f','x\ny\ny\ny')]*(100-4))
g,_=parts(['echo hi'])
other,_=parts(['echo no'])
with Session(test_font) as s:
    assert not run(s,g[0][1:])
    assert run(s,g[0])
    assert not run(s,other[0])
    print('PASS incomplete input, retry and conflict')
from cases import filename_cases
verify(filename_cases)
verify([('echo '+letters,letters) for letters in ('abcdefghijklm','nopqrstuvwxyz','ABCDEFGHIJKLM','NOPQRSTUVWXYZ')])
# Make the costliest sample compete with all three RFX4 images, then reuse a slot.
verify([('load args','LOADED'),('load rwc','LOADED'),('load hello','LOADED'),
        ('echo pear > fruit',''),('echo pear >> fruit',''),('echo apple >> fruit',''),('echo pear >> fruit',''),
        ('sort fruit|uniq -c|sort -nr','      3 pear\n      1 apple'),
        ('echo ok | rwc','1 1 3'),('args hi','2:hi'),('hello','HELLO'),('unload args','UNLOADED'),
        ('load rcat','LOADED'),('rcat fruit','pear\npear\napple\npear'),('sort -u fruit > o',''),
        ('cat o','apple\npear'),('sed s/p/b/ o > p',''),('cat p','abple\nbear'),
        ('sort -z','ERR'),('status','2'),('sed s/a','ERR'),('status','2'),('grep -o','ERR'),('status','2')])
verify(json.loads((reports('carbon',here/'evidence')/'unix.json').read_text()))
