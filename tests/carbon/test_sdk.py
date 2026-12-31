"""Rebuild in a disposable sibling so the release never acquires the test app."""
from repo_paths import CARBON, TESTS
import tempfile,shutil,subprocess,sys
from pathlib import Path
from native import Session,parts,run,display,here
with tempfile.TemporaryDirectory(dir=here.parent) as tmp:
    tmp=Path(tmp)
    for name in ('*.S','*.py','*.ld'):
        for p in here.glob(name):shutil.copy(p,tmp)
    shutil.copytree(here/'tasks',tmp/'tasks')
    shutil.copy(here/'examples/mask.c',tmp/'tasks')
    for tool in ('compile_tasks.py','build.py'):
        subprocess.run([sys.executable,tool],cwd=tmp,check=True)
    assert (tmp/'tasks/cut.bin').read_bytes()==(here/'tasks/cut.bin').read_bytes()
    cmds=['echo Test123:Z78 > f','cat f | mask X | lower','cut -d: -f2 f | mask','mask ! f | cut -d: -f1']
    import os
    os.environ["COMMON_FONT"]=str(tmp/"Carbon136.ttf")
    groups,screen=parts(cmds)
    with Session(tmp/'Carbon136.ttf') as s:
        for ids in groups:assert run(s,ids)
        rows=display(s,screen)
        assert rows[:7]==['$ '+cmds[3],'Test!!!','$ '+cmds[2],'Z##','$ '+cmds[1],'testxxx:zxx','$ '+cmds[0]],rows[:7]
        print('PASS added mask as bank 24 without parser, scheduler or renderer edits',rows[:7])
