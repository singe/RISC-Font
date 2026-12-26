"""One stock widget, one font size, 100 distinct commands. No host command transport."""
from support import *
from PyQt5.QtGui import QTextCursor,QTextLayout
from collections import Counter
import json,csv
here=Path(__file__).resolve().parent
cases=json.loads((here/'cases.json').read_text())
assert len(cases)==len(set(map(tuple,cases)))==100
if len(sys.argv)>2:
    import random
    random.Random(int(sys.argv[2])).shuffle(cases)
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
def rendered():
    font=w.font()
    font.setHintingPreference(QFont.PreferNoHinting)
    s=w.textCursor().block().text()
    layout=QTextLayout(s,font)
    layout.beginLayout()
    layout.createLine().setLineWidth(4000)
    layout.endLayout()
    ids=[i for run in layout.glyphRuns() for i in run.glyphIndexes()]
    return ids
def sample():
    app.processEvents()
    im=w.viewport().grab().toImage()
    rect=w.cursorRect()
    y=rect.top()+9
    assert y>=0 and y+24<im.height(),(rect,im.height())
    return [tuple(sum(16>>c for c in range(5)
        if im.pixelColor(6+24*i+4*c,y+4*r).lightness()<128)
        for r in range(7)) for i in range(32)]
abc={tuple(rows(c)):chr(c).upper() for c in range(32,127)}
abc[tuple([0]*7)]=' '
def image(s):return [tuple(rows(ord(c))) for c in s.ljust(32)]
def command(i):
    s,p=cases[i]
    return '$echo '+s+' | grep '+p+';'
records=[]
seen={}
def observe(i,phase):
    s,p=cases[i]
    expected=s if p in s else ''
    assert w.textCursor().block().text()==command(i)
    bitmap=sample()
    out=''.join(abc.get(cell,'~') for cell in bitmap).rstrip()
    ids=rendered()
    reader=ids[-1]
    old=seen.get(reader)
    if bitmap==image(expected):flag='match' if expected else 'miss'
    elif bitmap==image('[STALE]'):flag='rejected'
    elif not out:flag='unexpected blank'
    elif old and old[1]==out:flag='stale'
    else:flag='wrong'
    records.append([phase,i+1,command(i),expected.upper(),out,flag,ids[0],reader,
                    old[0]+1 if old and old[0]!=i else ''])
    seen[reader]=(i,out)
def change(i):
    # Replace just the changed substring with one edit, preserving the semicolon.
    old=w.toPlainText()
    new=command(i)
    a=0
    while old[a]==new[a]:a+=1
    b=1
    while min(len(old),len(new))-b>a and old[-b-1]==new[-b-1]:b+=1
    c=w.textCursor()
    c.setPosition(a)
    c.setPosition(len(old)-b,QTextCursor.KeepAnchor)
    w.setTextCursor(c)
    w.insertPlainText(new[a:len(new)-b])
for i in range(80):
    if i in range(1,40):change(i)
    else:
        w.clear()
        QTest.keyClicks(w,command(i))
    observe(i,'edit' if 0<i<40 else 'typed')
for i in [0,1,4,5,6,10,17,32,49,77]:
    w.setPlainText(command(i))
    observe(i,'repeat')
w.clear()
for i in range(80,100):
    if i>80:QTest.keyClick(w,Qt.Key_Return)
    QTest.keyClicks(w,command(i))
    observe(i,'multiline')
for i in list(range(99,79,-1))+list(range(80,100)):
    c=QTextCursor(w.document().findBlockByNumber(i-80))
    c.movePosition(QTextCursor.EndOfBlock)
    w.setTextCursor(c)
    w.ensureCursorVisible()
    observe(i,'scroll')
with open(sys.argv[1] if len(sys.argv)>1 else 'results.csv','w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow(['phase','id','command','expected','observed','status','head_gid','reader_gid','previous_id_for_reader'])
    wr.writerows(records)
for phase in ['distinct','typed','edit','multiline','repeat','scroll']:
    sub=[r for r in records if (r[0] not in ('repeat','scroll') if phase=='distinct' else r[0]==phase)]
    print(phase,len(sub),dict(Counter(r[5] for r in sub)),len(set(r[7] for r in sub)),'reader IDs')
