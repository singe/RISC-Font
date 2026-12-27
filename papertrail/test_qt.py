"""Type after real PUA prompts in a stock QPlainTextEdit and read pixels."""
from support import *
from cases import cases
from layout import prompts
from PyQt5.QtGui import QTextCursor
import csv
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.setCursorWidth(1)
w.resize(864,738)
app.setCursorFlashTime(0)
w.setFocus()
lines=Path('Prompts.txt').read_text(encoding='utf-8').splitlines()
assert lines==prompts
w.setPlainText('\n'.join(lines))
def visit(i):
    c=QTextCursor(w.document().findBlockByNumber(i))
    c.movePosition(QTextCursor.EndOfBlock)
    w.setTextCursor(c);w.ensureCursorVisible();app.processEvents()
def sample():
    im=w.viewport().grab().toImage()
    x,y=6,w.cursorRect().top()+9
    assert y>=0 and y+152<im.height(),(x,y,im.height())
    def cell(i):
        return abc.get(tuple(sum(16>>k for k in range(5) if im.pixelColor(x+24*(i%32)+4*k,y+32*(i//32)+4*r).lightness()<128) for r in range(7)),'?')
    return [''.join(cell(i+j) for j in range(32)).rstrip() for i in range(0,160,32)]
visit(0)
with open('evidence/qt.csv','w',newline='') as out:
    wr=csv.writer(out,lineterminator='\n')
    wr.writerow(['slot','prompt','command','display','expected','observed','repaint'])
    for i,(cmd,expected) in enumerate(cases):
        if i:
            QTest.keyClick(w,Qt.Key_Down);QTest.keyClick(w,Qt.Key_End);app.processEvents()
        assert w.textCursor().blockNumber()==i and w.textCursor().positionInBlock()==1
        for key in cmd+';':
            QTest.keyClicks(w,key);app.processEvents()
        lines[i]+=cmd+';'
        assert w.toPlainText()=='\n'.join(lines)
        seen=sample()
        if i==0:w.grab().save('/tmp/trail.png')
        w.viewport().repaint()
        again=sample()
        actual='\n'.join(seen[1:]).rstrip()
        wr.writerow([i+1,'U+%04X'%ord(prompts[i]),cmd,seen[0],expected,actual,again==seen])
        assert seen[0]=='$ '+cmd.upper() and actual==expected and seen==again,(i,cmd,seen,expected)
print('PASS Qt 100 commands, outputs, source preservation and repaint')
for i in reversed(range(100)):
    visit(i)
    seen=sample()
    assert seen[0]=='$ '+cases[i][0].upper() and '\n'.join(seen[1:]).rstrip()==cases[i][1],(i,seen)
print('PASS reverse scroll 100')
