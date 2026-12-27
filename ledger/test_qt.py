"""Read actual viewport pixels after each append and repaint."""
from support import *
from cases import cases
import csv
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.setCursorWidth(1)
w.resize(1100,215)
app.processEvents()
def sample():
    im=w.viewport().grab().toImage()
    x=w.cursorRect().left()-792+2
    assert x>=0
    def cell(i):
        return abc.get(tuple(sum(16>>k for k in range(5) if im.pixelColor(x+24*(i%32)+4*k,13+32*(i//32)+4*r).lightness()<128) for r in range(7)),'?')
    return '\n'.join(''.join(cell(i+j) for j in range(32)).rstrip() for i in range(0,128,32)).rstrip()
history=''
with open('evidence/qt.csv','w',newline='') as out:
    wr=csv.writer(out,lineterminator='\n')
    wr.writerow(['slot','command','expected','observed','repaint'])
    for i,(cmd,expected) in enumerate(cases):
        src='$'+cmd+';'
        for key in src:
            QTest.keyClicks(w,key);app.processEvents()
        history+=src
        assert w.toPlainText()==history
        seen=sample()
        w.viewport().repaint()
        again=sample()
        wr.writerow([i+1,src,expected,seen,again])
        assert seen==expected==again,(i,cmd,expected,seen,again)
print('PASS Qt append and repaint',len(cases))
