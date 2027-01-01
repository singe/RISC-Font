"""Exercise loadable programs and both file decoders via rendered Qt rows."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
def check(command,*expected):
    q.app.clipboard().setText(command+';')
    q.w.paste()
    q.app.processEvents()
    q.verify(['$',*expected])
    print('PASS',command,flush=True)
check('mkdir in;mkdir out;echo abc > in/f;cat /in/f','$ cat /in/f','abc')
for name,cmd,value in [
    ('read','read','abc'), ('rcat','rcat','abc'), ('rwc','rwc','1 1 4'),
    ('rgrep','rgrep a','abc'), ('rtr','rtr a b','bbc'), ('rsort','rsort','abc'),
    ('runiq','runiq','abc'), ('stat','run stat','4'), ('head','run head','abc'),
    ('grep','run grep a','abc'), ('cat','run cat','abc')]:
    line=cmd+' /in/f'
    check('load '+name+';'+line,'$ '+line,value,'$ load '+name,'LOADED')
    check('unload '+name,'$ unload '+name,'UNLOADED')
check('load copy;copy /in/f /out/g;cat /out/g','$ cat /out/g','abc')
check('base64 /in/f > /out/b;base64 -d /out/b > /in/z;cmp /in/z /in/f','$ cmp /in/z /in/f','SAME')
check('xxd -p /in/f > /out/h;xxd -r -p /out/h > /in/y;cmp /in/y /in/f','$ cmp /in/y /in/f','SAME')
check('cat /in/f | lower > /in/f;cat /in/f','$ cat /in/f','abc','$ cat /in/f | lower > /in/f','REDIR ERR')
check('fsck','$ fsck','OK')
