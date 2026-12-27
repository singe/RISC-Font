"""An independent two-line control for reader reuse, outside the 100-command set."""
from support import *
from PyQt5.QtGui import QTextLayout
w=editor(QFont.PreferFullHinting)
for n in (5,31):
    line=f'$echo test {n} | grep t;'
    w.clear()
    QTest.keyClicks(w,line)
    result=pixels(w)
    f=w.font()
    f.setHintingPreference(QFont.PreferNoHinting)
    layout=QTextLayout(line,f)
    layout.beginLayout()
    layout.createLine().setLineWidth(4000)
    layout.endLayout()
    reader=[i for run in layout.glyphRuns() for i in run.glyphIndexes()][-1]
    actual=next((text for text in ('TEST 5','TEST 31','[STALE]','')
                 if result==[rows(ord(c)) for c in text.ljust(32)]),'other')
    print(line,'reader',reader,'display',repr(actual))
