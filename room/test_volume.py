"""Check slot boundaries, file isolation and error paths on the actual font."""
from native import *
from capacity import wrap,volume
def verify(cases):
    groups,screen=parts([cmd for cmd,out in cases])
    with Session(here/'Room118.ttf') as s:
        expected=[]
        for (cmd,out),group in zip(cases,groups):
            for i in range(0,len(group),91):
                assert run(s,group[i:i+91]),(cmd,i)
            expected[:0]=wrap('$ '+cmd)+out
        want=(expected+['']*H)[:H]
        for replay in (False,True):
            if replay:
                for group in reversed(groups):assert run(s,group)
            got=display(s,screen)
            for j,(a,b) in enumerate(zip(got,want,strict=True)):assert a==b,(j,a,b)
    print('PASS',len(cases),'commands,',len(expected),'rows, replay')
verify([('echo '+'A'*(k-5),wrap('A'*(k-5))) for k in [29,30,31,59,60,61,89,90,91,119,120,121,127,128]])
cmds,rows=volume()
verify([(c,[]) for c in cmds]+[('cat f',rows),('echo x >> f',['REDIR FULL']),('cat f',rows)])
verify([('echo '+letter+' > '+letter,[]) for letter in 'abcdefgh']+
       [('echo extra > i',['REDIR ERR']),('ls',['a b c d e f g h'])]+
       [('cat '+letter,[letter]) for letter in 'abcdefgh'])
