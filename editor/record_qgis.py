"""Optional stock QGIS editor recording. Run via with-font from a scratch directory."""
from pathlib import Path
from qgis.core import QgsApplication
from qgis.gui import QgsRichTextEditor
from PyQt5.QtWidgets import QTextEdit
from PyQt5.QtGui import QFont
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt
app=QgsApplication([],True)
w=QgsRichTextEditor()
w.resize(980,390)
w.show()
e=w.findChild(QTextEdit)
e.setCurrentFont(QFont("RISC Font Editor 12",27))
e.setFocus()
frame=0
def capture(count):
    global frame
    app.processEvents()
    shot=w.grab()
    for _ in range(count):
        shot.save(f'frame{frame:03}.png')
        frame+=1
def type_text(text):
    for c in text:
        QTest.keyClicks(e,c)
        capture(2)
capture(3)
type_text('$run fib 8')
capture(8)
type_text(';')
capture(20)
assert e.toPlainText()=='$run fib 8;'
QTest.keyClick(e,Qt.Key_Backspace)
capture(12)
type_text(';')
capture(9)
for command in ['calc 7-9','sum 9','echo HELLO WORLD | wc','write f HI;run cp f g;ls','fib 8 | wc','programs']:
    QTest.keyClick(e,Qt.Key_Return)
    type_text('$'+command)
    capture(7)
    type_text(';')
    capture(14)
capture(20)
Path('document.txt').write_text(e.toPlainText())
