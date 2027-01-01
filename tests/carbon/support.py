"""Offscreen acceptance test. Inspect only rendered pixels and document text."""
from repo_paths import CARBON, TESTS
import os, sys
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt
sys.path.insert(0,str(CARBON.parent))
from font.alphabet import rows

app=QApplication([])
def editor(hint=None):
    w=QPlainTextEdit()
    w.resize(1400,130)
    f=QFont(os.environ.get("TEST_FAMILY","RISC Font Carbon Paper"))
    f.setPixelSize(40)
    if hint is not None:
        f.setHintingPreference(hint)
    w.setFont(f)
    w.setCursorWidth(0)
    w.show()
    app.processEvents()
    assert w.fontInfo().family()==f.family()
    return w

