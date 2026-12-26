"""Optional offscreen recording of a regular QPlainTextEdit. Only keystrokes and grabs."""
from support import *
from PyQt5.QtGui import QFontDatabase
assert QFontDatabase.addApplicationFont(str(Path(__file__).with_name('RISC-Font-v1.5-Twilight.ttf')))>=0
w=editor(QFont.PreferFullHinting)
w.resize(1280,360)
w.setCursorWidth(2)
w.setStyleSheet('QPlainTextEdit {background:#102128; color:#8bffc3; padding:22px; border:none;}')
frame=0
def capture(n):
    global frame
    app.processEvents()
    im=w.grab()
    for _ in range(n):
        assert im.save(f'frame{frame:04}.png')
        frame+=1
for i,cmd in enumerate(['$echo banana | grep an','#echo acb def | grep bc',
                        '@echo abc def | grep bc','%echo something completely new | grep completely']):
    if i:QTest.keyClick(w,Qt.Key_Return)
    for c in cmd:
        QTest.keyClicks(w,c)
        capture(1)
    capture(10)
    QTest.keyClicks(w,';')
    capture(22)
    assert w.toPlainText().endswith(cmd+';')
capture(14)
