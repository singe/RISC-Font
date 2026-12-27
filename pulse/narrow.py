"""Realistic width, default visible caret, horizontal auto-scroll."""
from support import *
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.setCursorWidth(1)
w.resize(900,180)
app.processEvents()
abc={tuple(rows(ord(c))):c for c in '0123456789ABCDEF! '}
for i in range(100):
    for c in '$inc;':
        QTest.keyClicks(w,c)
        app.processEvents()
    im=w.viewport().grab().toImage()
    x=w.cursorRect().left()-72+2
    def cell(x):
        return abc.get(tuple(sum(16>>k for k in range(5) if im.pixelColor(x+4*k,13+4*r).lightness()<128) for r in range(7)),'?')
    actual=cell(x)+cell(x+24)
    assert actual=='%02X'%(i+1),(i,x,actual)
print('PASS 100 identical increments, 900 px widget with horizontal scrolling')
