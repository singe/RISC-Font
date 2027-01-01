"""Prove dispatch follows executable bytes, including with a builtin's name."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]),str(here.parent/'executables')]
from encode import encode
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
q.app.clipboard().setText(encode((here/'tag.rfx').read_bytes(),'lower')+'echo HeLLo > f;')
q.w.paste()
q.app.processEvents()
q.command('./lower HEY | lower',['hey 143'])
q.command('cat f | ./lower Hello World | lower',['hello world 143'])
q.command('cat f | ./lower Hi',['Hi 143'])
q.command('cat f | ./lower | ./lower again',['again 143'])
q.command('chmod -x lower')
q.command('cat f | ./lower',['Permission denied'])
q.command('cat f | ./oops',['No such file'])
q.command('chmod +x f')
q.command('cat f | ./f',['Exec format error'])
q.command('chmod +x lower')
q.command('mkdir bin')
q.command('mv lower bin')
q.command('truncate f 8192')
q.command('cat f | /bin/lower EARLY | lower',['early 143'])
q.command('fsck',['OK'])
print('PASS alternate binary, positions, arguments, errors and early exit')
q.app.clipboard().setText((here/'pick.txt').read_text()+'echo abbcccabbbbcBA > g;')
q.w.paste()
q.app.processEvents()
q.command('cat g | ./pick b',['bbbbbb'])
q.command('status',['7'])
q.command('cat g | ./pick b | wc',['1 1 7'])
q.command('./pick b < g | wc',['1 1 7'])
q.command('fsck',['OK'])
print('PASS short reads, one-byte writes, status and redirected input')
