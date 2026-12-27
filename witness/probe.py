"""One Qt process per pair. Measure the visible answer and both halves of every bit."""
import csv, itertools, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pairs import pairs

def trial(a,b):
    from support import editor,QFont,QTest,pixels,rows
    from PyQt5.QtGui import QTextLayout
    w=editor(QFont.PreferFullHinting)
    record=[a,b]
    for stage,s in enumerate([a,b,b]):
        if stage==2:
            QTest.keyClicks(w,';')
        else:
            w.clear()
            QTest.keyClicks(w,'$echo '+s+' | grep t;')
        answer=pixels(w)
        label=next((v for v in [a.upper(),b.upper(),'[STALE]','']
                    if answer==[rows(ord(c)) for c in v.ljust(32)]),'other')
        im=w.viewport().grab().toImage()
        if a=='test 00093':
            im.copy(0,0,795,60).save('evidence/stage-%d.png'%stage)
        gaps=0
        for slot in range(36):
            active=slot<len(s) or slot==24
            for bit in range(7):
                x=6+21*slot+6*(slot>=24)+3*bit
                for y in (42,45):
                    gaps+=((im.pixelColor(x,y).lightness()<128)!=active)
        f=w.font()
        f.setHintingPreference(QFont.PreferNoHinting)
        layout=QTextLayout(w.toPlainText(),f)
        layout.beginLayout()
        layout.createLine().setLineWidth(4000)
        layout.endLayout()
        gid=[i for run in layout.glyphRuns() for i in run.glyphIndexes()][-1]
        record.extend([gid,label,gaps])
    print(*record,sep=',')

def run(pair):
    return subprocess.check_output([sys.executable,__file__,*pair],text=True).strip().split(',')

if __name__=='__main__':
    if len(sys.argv)==3:
        trial(*sys.argv[1:])
    else:
        with ThreadPoolExecutor(4) as pool, open('evidence/pairs.csv','w',newline='') as out:
            writer=csv.writer(out,lineterminator='\n')
            writer.writerow(['a','b']+[s+'_'+k for s in ['first','second','retry'] for k in ['reader','output','gaps']])
            for row in pool.map(run,itertools.islice(pairs(),100)):
                writer.writerow(row)
