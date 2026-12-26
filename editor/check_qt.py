"""Offscreen acceptance test. Inspect only rendered pixels and document text."""
import os, sys
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bits import rows

app=QApplication([])
def editor(hint=None):
    w=QPlainTextEdit()
    w.resize(960,130)
    f=QFont("RISC Font Editor")
    f.setPixelSize(40)
    if hint is not None:
        f.setHintingPreference(hint)
    w.setFont(f)
    w.setCursorWidth(0)
    w.show()
    app.processEvents()
    assert w.fontInfo().family()==f.family()
    return w

def ink(w):
    app.processEvents()
    im=w.viewport().grab().toImage()
    return {(x,y) for x in range(850) for y in range(60)
            if im.pixelColor(x,y).lightness()<128}

def read(w):
    dots=ink(w)
    assert dots,"Expected visible output. Check native hinting."
    x0=min(x for x,y in dots)
    y0=min(y for x,y in dots)
    # The leading 0 has ink at the first column and top row.
    digits={tuple(rows(ord(ch))):ch for ch in "0123456789 "}
    return ''.join(digits[tuple(sum(16>>c for c in range(5)
        if (x0+24*i+4*c+1,y0+4*r+1) in dots) for r in range(7))]
        for i in range(32)).rstrip()

w=editor()
a,b=0,1
values=[]
for n in range(1,11):
    values.append(str(a));a,b=b,a+b
    cmd=f"$run fib {n};"
    w.clear()
    QTest.keyClicks(w,cmd[:-1])
    before=ink(w)
    QTest.keyClicks(w,';')
    actual=read(w)
    assert w.toPlainText()==cmd and actual==' '.join(values),(cmd,actual)
    QTest.keyClick(w,Qt.Key_Backspace)
    assert ink(w)==before and w.toPlainText()==cmd[:-1]
    print('PASS',cmd,actual)
w.clear()
QTest.keyClicks(w,'$run fib 11;')
assert ink(w)
w=editor(QFont.PreferNoHinting)
QTest.keyClicks(w,'$run fib 8;')
assert not ink(w),'Hinting-off control must be blank'
print('PASS unhinted negative control and 10 backspace reversals')
