"""Exercise expansion on both interstage links and verify recovery."""
from repo_paths import CARBON, TESTS
from native import parts,here,Session,run,display
from capacity import cut_file
writes,_=cut_file()
checks=['unix2dos f | wc','cat f | unix2dos | wc']
cmds=writes+[cmd for op in checks for cmd in (op,'status','wc f')]
groups,screen=parts(cmds)
with Session(here/'Carbon136.ttf') as s:
    for i,(cmd,g) in enumerate(zip(cmds,groups,strict=True)):
        assert run(s,g)
        if i<len(writes):continue
        rows=display(s,screen)
        if cmd in checks:assert rows[2]=='ERR'
        elif cmd=='status':assert rows[1]=='1'
        else:assert rows[1]=='16 16 1524'
    print('PASS overflow on both links, nonzero status and full original file')
