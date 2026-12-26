"""Run via twilight/with-font /usr/bin/python3 twilight/check.py."""
from support import *
import random,subprocess
def line(prefix,text,pat):
    return prefix+'echo '+text+' | grep '+pat+';'
def image(s):
    return [rows(ord(c)) for c in s.ljust(32)]
def verify(cases):
    w=editor(QFont.PreferFullHinting)
    for prefix,(s,p) in zip('$#@%',cases):
        cmd=line(prefix,s,p)
        w.clear()
        QTest.keyClicks(w,cmd[:-1])
        before=pixels(w)
        assert before==image(cmd[:-1][:32]),cmd
        QTest.keyClicks(w,';')
        actual=pixels(w)
        assert w.toPlainText()==cmd
        expected=s if p in s else ''
        assert actual==image(expected),(cmd,expected,actual[:3])
        QTest.keyClick(w,Qt.Key_Backspace)
        assert pixels(w)==before and w.toPlainText()==cmd[:-1]
    print('PASS',cases,flush=True)

if len(sys.argv)>1:
    import json
    verify(json.loads(sys.argv[1]))
    sys.exit()

import json
groups=[
 [('banana','an'),('abc def','bc'),('acb def','bc'),('something completely new','completely')],
 [('A','A'),('AbCdef','bc'),('AbCdef','bC'),('a   b   c','b   c')],
 [('abcdefghijklmnopqrstuvwx','mnopqrstuvwx'),('cat nap','nap'),('hot dog','nap'),('x'*24,'x'*12)],
 [('a\\b','\\'),('a"b',"\""),("it's here","'s"),('C++ $5 & >',' $5')],
 [('  lead  trail  ','  lead'),('2+2=4?','2+'),('foo.bar','.*'),('a  b','  ')],
]
rng=random.Random(15)
abc='abcdeFGH12345!?.-+_'
for i in range(0,24,4):
    cases=[]
    for j in range(4):
        n=i+j+1
        s=''.join(rng.choices(abc,k=n))
        p=s[-(1+(n-1)%12):] if n%4 else 'Z'
        cases.append((s,p))
    groups.append(cases)
for group in groups:
    subprocess.run([sys.executable,__file__,json.dumps(group)],check=True)
print('PASS',sum(map(len,groups)),'typed commands and backspaces')
w=editor(QFont.PreferFullHinting)
for s,p in [('', 'a'),('a',''),('x'*25,'a'),('x','x'*13),('a|b','b'),('a;b','a')]:
    cmd=line('$',s,p)
    w.setPlainText(cmd)
    assert pixels(w)==image(cmd[:32]),cmd
print('PASS 6 invalid commands stay literal')
w.setPlainText(line('$','abc def','bc'))
assert pixels(w)==image('abc def')
w.setPlainText(line('$','acb def','bc'))
print('Cache control: reused $ shows stale result =',pixels(w)==image('abc def'))
