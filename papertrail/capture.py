"""Capture the stock editor while typing, without any overlay or custom paint."""
from support import *
w=editor(QFont.PreferFullHinting)
w.resize(852,698)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.setPlainText(Path('Prompts.txt').read_text(encoding='utf-8'))
w.setCursorWidth(2)
app.setCursorFlashTime(0)
w.setFocus()
def snap(name):
    app.processEvents()
    w.grab().save('evidence/'+name+'.png')
for i,cmd in enumerate(['write a hello','cat a','write a world','cat a']):
    if i:QTest.keyClick(w,Qt.Key_Down)
    QTest.keyClick(w,Qt.Key_End)
    QTest.keyClicks(w,cmd)
    if i==1:snap('typing')
    QTest.keyClicks(w,';')
    app.processEvents()
snap('editor')
