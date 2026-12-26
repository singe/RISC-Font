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
    f=QFont("RISC Font Editor 12")
    f.setPixelSize(40)
    if hint is not None:
        f.setHintingPreference(hint)
    w.setFont(f)
    w.setCursorWidth(0)
    w.show()
    app.processEvents()
    assert w.fontInfo().family()==f.family()
    return w

import json
from catalog import commands
manifest=json.loads(Path(__file__).with_name('RISC-Font-v1.2.json').read_text())
reference=json.loads(Path(__file__).with_name('expected.json').read_text())
assert {k:v['command'] for k,v in manifest.items()}=={'$'+t+';':c for t,c in commands()}

def pixels(w):
    app.processEvents()
    im=w.viewport().grab().toImage()
    # Qt5 offscreen, 1x, 40 px: sample centers of the 5x7 cells.
    assert im.devicePixelRatio()==1 and im.pixelColor(0,0).lightness()>128
    return [[sum(16>>c for c in range(5)
             if im.pixelColor(6+24*i+4*c,13+4*r).lightness()<128)
             for r in range(7)] for i in range(32)]

w=editor()
for trigger,item in manifest.items():
    w.clear()
    QTest.keyClicks(w,trigger[:-1])
    before=pixels(w)
    QTest.keyClicks(w,';')
    expected=reference[item['command']]
    dots=[rows(ord(ch)) for ch in expected.ljust(32)]
    assert w.toPlainText()==trigger and pixels(w)==dots,(trigger,expected,pixels(w)[:4])
    QTest.keyClick(w,Qt.Key_Backspace)
    assert pixels(w)==before and w.toPlainText()==trigger[:-1],trigger
print('PASS',len(manifest),'typed triggers, result bitmaps, unchanged source and backspaces')
for trigger in ['$run fib 13;','$calc 99+1;','$echo unknown;','$xyz;']:
    w.clear()
    QTest.keyClicks(w,trigger)
    app.processEvents()
    assert pixels(w)==[rows(ord(ch)) for ch in trigger.ljust(32)],trigger
print('PASS four unsupported commands remain ordinary glyphs')
w=editor(QFont.PreferNoHinting)
for c in ['$run fib 8;','$calc 3+4;','$echo HI;']:
    w.clear();QTest.keyClicks(w,c)
    assert pixels(w)==[[0]*7]*32,c
print('PASS hinting disabled gives blank output in three command families')
