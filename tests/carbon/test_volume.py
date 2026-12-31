"""Check slot boundaries, file isolation and error paths on the actual font."""
from repo_paths import CARBON, TESTS
from native import *
from capacity import wrap,volume
def verify(cases):
    groups,screen=parts([cmd for cmd,out in cases])
    with Session(here/'Carbon136.ttf') as s:
        expected=[]
        for (cmd,out),group in zip(cases,groups):
            assert run(s,group),cmd
            expected[:0]=wrap('$ '+cmd)+out
        want=(expected+['']*H)[:H]
        for replay in (False,True):
            if replay:
                for group in reversed(groups):assert run(s,group)
            got=display(s,screen)
            for j,(a,b) in enumerate(zip(got,want,strict=True)):assert a==b,(j,a,b)
    print('PASS',len(cases),'commands,',len(expected),'rows, replay')
verify([('echo '+'A'*(k-5),wrap('A'*(k-5))) for k in [28,29,30,57,58,59,86,87,88,115,116,117,127,128]])
cmds,rows=volume()
verify([(c,[]) for c in cmds]+[('cat f',rows),('echo x >> f',['REDIR FULL']),('cat f',rows)])
names='abcdefghijklmnopqrstuvwxyzABCDEF'
verify([('echo '+letter+' > '+letter,[]) for letter in names]+
       [('echo extra > G',['REDIR ERR']),('ls',wrap(' '.join(names)))]+
       [('cat '+letter,[letter]) for letter in names]+
       [('rm p',[]),('cat F | lower > G',[]),('cat G',['f']),('fsck',['OK'])])
