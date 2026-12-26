from support import *
from PyQt5.QtGui import QTextCursor,QTextLayout
w=editor(QFont.PreferFullHinting)
def inspect():
 s=w.toPlainText()
 p=pixels(w)
 font=w.font()
 font.setHintingPreference(QFont.PreferNoHinting)
 l=QTextLayout(s,font);l.beginLayout();l.createLine().setLineWidth(4000);l.endLayout()
 ids=[i for r in l.glyphRuns() for i in r.glyphIndexes()]
 print(s,ids[0],ids[-1],repr(''.join(next((chr(c) for c in range(32,127) if rows(c)==x),'?') for x in p).rstrip()))
QTest.keyClicks(w,'$echo abc def | grep bc;')
inspect()
for i,t in [(7,'cb'),(7,'bc'),(22,'d'),(22,'c'),(22,'j')]:
 c=w.textCursor();c.setPosition(i);c.setPosition(i+len(t),QTextCursor.KeepAnchor);w.setTextCursor(c);QTest.keyClicks(w,t);inspect()
