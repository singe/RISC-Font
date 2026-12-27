"""Exercise an ordinary QPlainTextEdit. No glyph loads, input hooks or editor painting."""
from support import *
from PyQt5.QtGui import QTextCursor
from cases import sheets,positioned
import csv
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.resize(884,571)
doc=Path('Prompts.txt').read_text().splitlines()
w.setPlainText('\n'.join(doc))
app.processEvents()
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
def snap(i,path=None):
    w.verticalScrollBar().setValue(i)
    app.processEvents()
    im=w.viewport().grab().toImage()
    if path:assert im.save('evidence/'+path+'.png')
    def read(n,head=False):
        block=w.document().findBlockByNumber(n)
        y=int(w.blockBoundingGeometry(block).translated(w.contentOffset()).top())+5
        assert 0<=y and y+24<im.height(),(i,n,y)
        def cell(j):
            return abc.get(tuple(sum((16>>k) for k in range(5) if im.pixelColor(6+j*24+4*k,y+4*r).red()<128) for r in range(7)),'?')
        return ''.join(cell(j) for j in range(0 if head else 2,34)).rstrip()
    return read
def enter(i,cmd=''):
    c=QTextCursor(w.document().findBlockByNumber(i))
    c.movePosition(QTextCursor.EndOfBlock)
    w.setTextCursor(c);w.ensureCursorVisible();app.processEvents()
    for key in cmd+';':
        QTest.keyClicks(w,key);app.processEvents()
    doc[i]+=cmd+';'
    assert w.toPlainText()=='\n'.join(doc)
if len(sys.argv)==1:
    for i,cmd in [(0,'write a hello'),(1,'cat a'),(3,'write a world'),(4,'cat a'),(6,'echo one > f'),(7,'echo two >> f'),(8,'cat f')]:
        enter(i,cmd)
    assert snap(2)(2)=='HELLO'
    assert snap(9)(9)=='' # negative control, cached prompt dots alone
    enter(11,'ls')
    r=snap(9)
    assert [r(9),r(10)]==['ONE','TWO']
    enter(12)
    assert snap(12)(12)=='A F'
    snap(0,'editor')
    enter(9);enter(10)
    snap(9,'scrolled')
    w.resize(884,40);app.processEvents()
    assert w.viewport().height()<40
    for _ in range(10):
        for i,line in [(12,'A F'),(10,'TWO'),(9,'ONE'),(10,'TWO')]:
            assert snap(i)(i)==line
    w.resize(884,571);app.processEvents()
    enter(13,'echo three >> f')
    enter(14,'echo four >> f')
    enter(15,'cat f')
    lines=['ONE','TWO','THREE','FOUR']
    assert [snap(15)(i) for i in range(16,20)]==lines
    enter(20,'true')
    assert [snap(16)(i) for i in range(16,20)]==lines
    for i in range(16,20):enter(i)
    w.resize(884,40);app.processEvents()
    assert [snap(i)(i) for i in range(16,20)]==lines
    print('PASS four-row output, lookbacks and independent rows')
    print('PASS cached blank control, automatic lookback and 40 isolated pin redraws')
else:
    b=int(sys.argv[1])
    with open(f'evidence/qt{b}.csv','w') as f:
        log=csv.writer(f)
        log.writerow(['physical_index','command','observed','pinned'])
        actual={}
        for i,cmd,out in positioned(sheets[b]):
            enter(i,cmd)
            r=snap(max(i-2,0))
            assert r(i,True)==('$ '+cmd.upper()).rstrip(),(i,cmd,r(i,True))
            lines=out.splitlines()
            got=[r(i+j+1) for j in range(len(lines))]
            assert got==lines,(i,cmd,got,lines)
            if i+1+len(lines)<100:assert not r(i+1+len(lines))
            for j,line in enumerate(lines,1):
                enter(i+j)
                actual[i+j]=line
                assert snap(i+j)(i+j)==line,(i,j,cmd)
            log.writerow([i,cmd,'\n'.join(got),len(lines)])
        for i in reversed(actual):assert snap(i)(i)==actual[i]
        print('PASS',len(sheets[b]),'commands,',len(actual),'pinned rows and reverse scroll')
