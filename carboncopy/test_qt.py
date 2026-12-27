"""Exercise an ordinary QPlainTextEdit. No glyph loads, input hooks or editor painting."""
from support import *
from PyQt5.QtGui import QTextCursor,QTextOption
from cases import sheets,positioned
import csv
w=editor(QFont.PreferFullHinting)
w.setWordWrapMode(QTextOption.WrapAnywhere)
w.resize(884,571)
from layout import sheet,STOP
doc=sheet.copy()
assert Path("Prompts.txt").read_text()=="".join(doc)
w.setPlainText(''.join(doc))
app.processEvents()
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
def snap(i,path=None):
    w.verticalScrollBar().setValue(i)
    app.processEvents()
    im=w.viewport().grab().toImage()
    if path:assert im.save('evidence/'+path+'.png')
    def read(n,head=False):
        block=w.document().firstBlock()
        y=int(w.blockBoundingGeometry(block).translated(w.contentOffset()).top()+block.layout().lineAt(n).y())+5
        assert 0<=y and y+24<im.height(),(i,n,y)
        def cell(j):
            return abc.get(tuple(sum((16>>k) for k in range(5) if im.pixelColor(6+j*24+4*k,y+4*r).red()<128) for r in range(7)),'?')
        return ''.join(cell(j) for j in range(0 if head else 2,34)).rstrip()
    return read
def enter(i,cmd=''):
    c=w.textCursor()
    c.setPosition(sum(map(len,doc[:i]))+1)
    w.setTextCursor(c);w.ensureCursorVisible();app.processEvents()
    for key in cmd+';':
        QTest.keyClicks(w,key);app.processEvents()
    doc[i]=doc[i][0]+cmd+';'+STOP
    l=w.document().firstBlock().layout()
    assert l.lineCount()==100 and l.lineAt(i).textLength()==len(doc[i]),(i,cmd,l.lineCount(),l.lineAt(i).textLength())
    assert w.toPlainText()==''.join(doc)
if sys.argv[-1] in ('control','live'):
    # Warm the candidate as blank after an earlier silent command.
    c=w.textCursor();c.setPosition(1);w.setTextCursor(c)
    for i,cmd in [(0,'write a hello'),(1,'cat a'),(3,'write a world'),(4,'cat a')]:
        pos=sum(map(len,doc[:i]))+1
        for _ in range(pos-w.textCursor().position()):QTest.keyClick(w,Qt.Key_Right)
        assert w.textCursor().position()==pos
        assert w.cursorRect().x()==52
        for key in cmd+';':QTest.keyClicks(w,key);app.processEvents()
        doc[i]=doc[i][0]+cmd+';'+STOP
        assert w.toPlainText()==''.join(doc)
    assert snap(0)(5)==('WORLD' if sys.argv[-1]=='live' else '')
    w.resize(884,40);app.processEvents()
    actual=snap(5,sys.argv[-1])(5)
    print(sys.argv[-1],'command offscreen, last result',repr(actual))
    assert actual==('WORLD' if sys.argv[-1]=='live' else '')
elif sys.argv[-1]=='banks':
    # Warm the exact same source character three times before it gets output.
    ids=[]
    def sample(n):
        l=w.document().firstBlock().layout().lineAt(4)
        gid=[g for run in l.glyphRuns() for g in run.glyphIndexes()][-1]
        assert doc[4]==sheet[4] and gid not in ids
        ids.append(gid)
        actual=snap(0)(4)
        assert actual==('FRESH' if n==4 else '')
        return [n,gid,actual]
    trace=[sample(0)]
    for i,cmd in enumerate(['true','true','true','echo fresh']):
        enter(i,cmd)
        trace.append(sample(i+1))
    assert snap(4)(4)=='FRESH'
    with open('evidence/banks.csv','w') as f:
        log=csv.writer(f);log.writerow(['commands','stop_gid','observed']);log.writerows(trace)
    print('PASS unchanged fifth marker',ids)
elif len(sys.argv)==1:
    for i,cmd in [(0,'write a hello'),(1,'cat a'),(3,'write a world'),(4,'cat a'),(6,'echo one > f'),(7,'echo two >> f'),(8,'cat f')]:
        enter(i,cmd)
    assert snap(2)(2)=='HELLO'
    assert snap(9)(9)=='ONE'
    enter(11,'ls')
    r=snap(9)
    assert [r(9),r(10)]==['ONE','TWO']
    assert snap(12)(12)=='A F'
    snap(0,'editor')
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
    # No following command.
    assert [snap(16)(i) for i in range(16,20)]==lines
    w.resize(884,40);app.processEvents()
    assert [snap(i)(i) for i in range(16,20)]==lines
    print('PASS four-row output, automatic rows and independent rows')
    print('PASS 40 isolated redraws without pins')
else:
    b=int(sys.argv[1])
    with open(f'evidence/sheet{b}.csv','w') as f:
        log=csv.writer(f)
        log.writerow(['physical_index','command','observed','automatic'])
        actual={}
        for i,cmd,out in positioned(sheets[b]):
            if i%10==0:print('row',i,flush=True)
            enter(i,cmd)
            r=snap(max(i-2,0))
            assert r(i,True)==('$ '+cmd.upper()).rstrip(),(i,cmd,r(i,True))
            lines=out.splitlines()
            got=[r(i+j+1) for j in range(len(lines))]
            assert got==lines,(i,cmd,got,lines)
            if i+1+len(lines)<100:assert not r(i+1+len(lines))
            for j,line in enumerate(lines,1):
                actual[i+j]=line
                assert snap(i+j)(i+j)==line,(i,j,cmd)
            log.writerow([i,cmd,'\n'.join(got),len(lines)]);f.flush()
        for i in reversed(actual):assert snap(i)(i)==actual[i]
        print('PASS',len(sheets[b]),'commands,',len(actual),'automatic rows and reverse scroll')
