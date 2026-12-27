"""Stock Qt widget. Observe the output via pixels, never supply guest state."""
from support import *
import random,csv
abc={tuple(rows(ord(c))):c for c in '0123456789ABCDEF! '}
w=editor(QFont.PreferFullHinting)
w.setLineWrapMode(QPlainTextEdit.NoWrap)
w.resize(7600,110)
app.processEvents()
def sample(count):
    app.processEvents()
    im=w.viewport().grab().toImage()
    assert im.devicePixelRatio()==1
    def cell(x):
        code=tuple(sum(16>>k for k in range(5) if im.pixelColor(x+4*k,13+4*r).lightness()<128) for r in range(7))
        return abc.get(code,'?')
    return [cell(6+72*i)+cell(30+72*i) for i in range(count)]
def type_op(op):
    for key in '$'+op+';':
        QTest.keyClicks(w,key)
        app.processEvents()
mode=sys.argv[1]
if mode=='reuse':
    for op in ['get','inc','get']:type_op(op)
    assert sample(3)==['00','01','01']
    print('initial',sample(3))
    w.clear()
    type_op('get')
    assert sample(1)==['00']
    print('same position',sample(1))
    type_op('add7')
    assert sample(2)==['00','!!']
    print('conflict',sample(2))
    sys.exit()
if mode=='control':
    for n,op in enumerate(['get','inc','get']):
        type_op(op)
        print(op,sample(n+1))
    sys.exit()
if mode=='mixed':
    rng=random.Random(19)
    ops=['get','inc','get','add7','get']+[rng.choice(['get','inc','add7']) for _ in range(95)]
elif mode=='repeat':ops=['inc']*100
elif mode=='wrap':ops=['add7']*100
elif mode=='alternate':ops=['get','add7','get','inc','get']
else:raise ValueError(mode)
expected=[]
value=0
with open('evidence/'+mode+'.csv','w',newline='') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow(['slot','command','expected_hex','observed_hex','prior_cells_equal','repaint_equal'])
    for i,op in enumerate(ops):
        type_op(op)
        value=(value+{'get':0,'inc':1,'add7':7}[op])%256
        expected.append('%02X'%value)
        seen=sample(i+1)
        w.viewport().repaint()
        again=sample(i+1)
        out.writerow([i,'$'+op+';',expected[-1],seen[-1],seen[:-1]==expected[:-1],seen==again])
        if i==4:
            w.viewport().grab().toImage().copy(0,0,360,50).save('evidence/'+mode+'.png')
        assert seen==expected==again,(i,seen[-5:],expected[-5:],again[-5:])
    assert w.toPlainText()==''.join('$'+op+';' for op in ops)
    print(mode,len(ops),expected[:5],expected[-1])
    if len(ops)==100:
        type_op('get')
        type_op('inc')
        assert sample(102)==expected+['!!','!!']
