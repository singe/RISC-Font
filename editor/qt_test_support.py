"""Offscreen acceptance test. Inspect only rendered pixels and document text."""
import os, sys
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from font.bits import rows

app=QApplication([])
def editor(hint=None):
    w=QPlainTextEdit()
    w.resize(1400,130)
    f=QFont("RISC Font Editor 14")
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
manifest=json.loads(Path(__file__).with_name('RISC-Font-v1.4.json').read_text())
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

