"""Compare rendered status and virtual file bytes with flat-name controls."""
from pathlib import Path
import sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests.journal import test_restart as q

def paste(line):
    q.app.clipboard().setText(line+';')
    q.w.paste()
    q.app.processEvents()
def check(line,*want):
    paste(line)
    q.verify(['$',*want])
    print('PASS',line,flush=True)
def fresh():
    q.load(q.here/'Prompts.txt')
    paste('mkdir in;mkdir out;echo Aa:Hello/blue > src;echo Bb:World >> src;cp src /in/f;echo decoy > f')
def pair(cmd):
    local=cmd+' src > ref'
    remote=cmd+' /in/f > /out/res'
    paste(local+';status;'+remote+';status;cmp ref /out/res;status')
    rows=q.screen(0,10)+q.screen(10,2)
    q.w.verticalScrollBar().setValue(0);q.app.processEvents()
    ok=rows[:4]==['$','$ status','0','$ cmp ref /out/res'] and rows[4:7]==['SAME','$ status','0']
    if not ok or rows[7+len(q.wrap('$ '+remote)):9+len(q.wrap('$ '+remote))]!=['$ status','0']:
        print('FAIL',cmd,rows,flush=True)
        return False
    print('PASS',cmd,flush=True)
    return True
cases='cat|wc|grep Hello/|head -n 1|tail -n 1|rev|tac|tr / _|sed s/Hello/Hi/g|sort|uniq|pump|lower|upper|tally|cut -d: -f2|fields -d: 2|table -n -l 2|paste -sd,|nl -ba -w1 -s:|xargs|fold -w3|strings -2|look Aa|colrm 1 2|expand|unexpand|unix2dos|dos2unix|base32|base64|xxd -p|od -An -tx1 -v|run wc'.split('|')
if len(sys.argv)==1:
    for i in range(0,len(cases),9):
        subprocess.run([sys.executable,str(Path(__file__).resolve()),str(i)],check=True)
else:
    fresh()
    i=int(sys.argv[1])
    failed=[cmd for cmd in cases[i:i+9] if not pair(cmd)]
    assert not failed,failed
    sys.exit()
fresh()
check('cd in;cat ../in/f | lower > ../out/f;cat ../out/f','$ cat ../out/f','aa:hello/blue','bb:world')
check('pwd','$ pwd','/in')
check('echo a/b > /out/f;echo c/d >> /out/f;cat /out/f','$ cat /out/f','a/b','c/d')
check('cat /absent/f > /out/f;cat /out/f','$ cat /out/f','a/b','c/d')
check('cat < /in/f > /out/f;cmp /in/f /out/f;status','$ status','0')
check('write /out/go echo a/b;source /out/go','$ source /out/go','a/b')
check('run cp /in/f /out/file;cmp /in/f /out/file;status','$ status','0')
check('fsck','$ fsck','OK')
