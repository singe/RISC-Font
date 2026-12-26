"""Stock editor pixel test and shaping audit. No adapter or axes."""
from qt_test_support import *
from PyQt5.QtGui import QTextLayout
import random
rng=random.Random(140)
alphabet=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|<>&$')
w=editor()
def shape(s):
    font=w.font();font.setHintingPreference(QFont.PreferNoHinting)
    layout=QTextLayout('$echo '+s+' | wc;',font)
    layout.beginLayout()
    layout.createLine().setLineWidth(2000)
    layout.endLayout()
    ids=[i for run in layout.glyphRuns() for i in run.glyphIndexes()]
    assert len(ids)==1,(s,ids)
    return ids[0]
short=list(alphabet)+[x+y for x in alphabet for y in alphabet]
assert len(set(map(shape,short)))==len(short)
print('PASS',len(short),'short inputs all shape to distinct single glyphs')
assert shape('cat nap')==shape('hot dog')
assert shape('cat nap')!=shape('catnap!')
print('PASS expected long-string collision and differing word counts')
def verify(s):
    trigger='$echo '+s+' | wc;'
    w.clear();w.insertPlainText(trigger)
    result=f'1 {len(s.split())} {len(s)+1}'
    assert w.toPlainText()==trigger
    assert pixels(w)==[rows(ord(c)) for c in result.ljust(32)],(s,result,pixels(w)[:6])
    return result
for s in ['something completely new','cat nap','hot dog','  a   b   c ', 'q'*32,'x '*16,'  ']:
    print(repr(s),verify(s))
for s in list(alphabet)+rng.sample(short[89:],100):verify(s)
print('PASS 89 single byte and 100 sampled pair rasters')
total=0
for n in range(3,33):
    for k in range((n+1)//2+1):
        s=' '.join(rng.choice('abcdefghij123') for _ in range(k)).ljust(n)
        verify(s)
        total+=1
    verify(''.join(rng.choices(alphabet,k=n)))
print('PASS',total,'length/word-count classes and 30 seeded strings')
w.clear();QTest.keyClicks(w,'$echo something completely new | wc')
before=pixels(w)
QTest.keyClicks(w,';')
assert pixels(w)!=before
QTest.keyClick(w,Qt.Key_Backspace)
assert pixels(w)==before
w=editor(QFont.PreferNoHinting)
for arg in ('xy','something completely new'):
    w.clear();w.insertPlainText('$echo '+arg+' | wc;')
    assert pixels(w)==[[0]*7]*32
print('PASS backspace and unhinted controls')
