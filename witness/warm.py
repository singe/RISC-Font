"""Continuous session. Simulate a person retrying only when the bars have gaps."""
from support import *
import csv
from pairs import pairs
import itertools
w=editor(QFont.PreferFullHinting)
abc={tuple(rows(c)):chr(c).upper() for c in range(32,127)}
abc[(0,)*7]=' '
def observe(s):
    result=pixels(w)
    out=''.join(abc.get(tuple(cell),'?') for cell in result).rstrip()
    im=w.viewport().grab().toImage()
    gaps=sum((im.pixelColor(6+21*i+6*(i>=24)+3*k,y).lightness()<128)!=(i<len(s) or i==24)
             for i in range(36) for k in range(7) for y in (42,45))
    return out,gaps
with open('evidence/warm.csv','w',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['input','initial','gaps','final','final_gaps'])
    for pair in itertools.islice(pairs(),100):
        for s in pair:
            w.clear()
            QTest.keyClicks(w,'$echo '+s+' | grep t;')
            initial=final=observe(s)
            if initial[1]:
                QTest.keyClicks(w,';')
                final=observe(s)
            writer.writerow([s,*initial,*final])
