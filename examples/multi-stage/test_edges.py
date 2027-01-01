"""Separate command paths and workspace markers exercise the three slots."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
def paste(text):
    q.app.clipboard().setText(text)
    q.w.paste()
    q.app.processEvents()

paste((here/'mark.txt').read_text()+'rm pkg.b64;echo abc > f;truncate f 512;')
q.command('./mark A < f | ./mark B | ./mark C > out')
q.command('status',['0'])
q.command('cmp f out',['SAME'])
q.command('fsck',['OK'])
print('PASS private first and last workspace bytes across 512-byte transfer')
paste((root/'examples/pipeline-stage/tag.txt').read_text()+(root/'examples/pipeline-stage/lower.txt').read_text()+
      (here/'grep.txt').read_text()+'rm pkg.b64;echo HelloHELLO > g;')
q.command('./tag AbC | ./lower | ./grep abc',['abc 143'])
q.command('./lower < g | ./grep el | ./grep hello',['hellohello'])
q.command('cat g | ./lower | ./grep Z')
q.command('status',['1'])
q.command('truncate g 10')
q.command('cat g | ./lower | ./grep hello',['hellohello'])
q.command('chmod -x grep')
q.command('cat g | ./lower | ./grep hello > x',['Permission denied'])
q.command('stat x',['ERR'])
q.command('fsck',['OK'])
print('PASS three different binaries, repeated grep, status, EOF and permission preflight')
