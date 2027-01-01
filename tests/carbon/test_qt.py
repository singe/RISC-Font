"""Only text keystrokes after the initial placement. Inspect Qt's caret, text and pixels."""
from repo_paths import CARBON, TESTS
from carbon.run_results import component, output_dir, reports
run_dir=output_dir('carbon','qt')
from support import *
from PyQt5.QtGui import QTextOption
from font.layout import *
from cases import cases
import csv,time
w=editor(QFont.PreferFullHinting)
w.setWordWrapMode(QTextOption.WrapAnywhere)
w.resize(884,571)
assert (CARBON/'Prompts.txt').read_text()==sheet
w.setPlainText(sheet)
c=w.textCursor();c.setPosition(1);w.setTextCursor(c)
app.processEvents()
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
def snap(i=0,path=None):
    w.verticalScrollBar().setValue(i);app.processEvents()
    im=w.viewport().grab().toImage()
    if path:assert im.save(str(run_dir/(path+'.png')))
    def read(n):
        block=w.document().firstBlock()
        y=int(w.blockBoundingGeometry(block).translated(w.contentOffset()).top()+block.layout().lineAt(n).y())+5
        assert 0<=y and y+24<im.height(),(i,n,y)
        def cell(j):
            return abc.get(tuple(sum((16>>k) for k in range(5) if im.pixelColor(6+j*24+4*k,y+4*r).red()<128) for r in range(7)),'?')
        return ''.join(cell(j) for j in range(32)).rstrip()
    return read
def caret(n):
    r=w.cursorRect()
    assert (r.x(),r.y())==(52+24*n,4),(n,r)
    return r.x()
caret(0)
history=[]
body=''
measurements=[]
def feed(cmd,out,paste=False):
    global body
    if paste:
        w.insertPlainText(cmd+';');app.processEvents()
    else:
        for i,key in enumerate(cmd+';'):
            before=time.perf_counter_ns()
            QTest.keyClicks(w,key);app.processEvents()
            elapsed=time.perf_counter_ns()-before
            measurements.append((body.count(';')+1,i+1,key,elapsed,time.process_time_ns()))
            caret(i+1 if key!=';' else 0)
    body+=cmd+';'
    assert w.toPlainText()==PREFIX+body+STOP+markers
    assert w.textCursor().position()==len(body)+1
    assert w.document().firstBlock().layout().lineCount()==H+1
    history[:0]=[('$ '+cmd).rstrip(),*out.splitlines()]
    r=snap()
    got=[r(j+1) for j in range(min(len(history),8))]
    assert r(0)=='$' and got==history[:8],(cmd,r(0),got,history[:8])
    return caret(0)
if sys.argv[-1]=='unix':
    import json
    steps=json.loads((reports('carbon',CARBON/'evidence')/'unix.json').read_text())
    checks=[]
    for i,(cmd,out) in enumerate(steps):
        feed(cmd,out)
        if cmd=='status':
            prev,expected=steps[i-1]
            n=len(expected.splitlines())
            r=snap()
            actual='\n'.join(r(4+j) for j in range(n))
            assert actual==expected and r(2)==out
            checks.append([prev,expected,actual,out,r(2),'PASS'])
        if cmd=='sort f | uniq -c | sort -nr':snap(0,'frequency')
    assert len(checks)==44
    for i in range(0,min(len(history),H),10):
        r=snap(i+1)
        for j in range(i,min(i+10,len(history),H)):
            assert r(j+1)==history[j],(j,r(j+1),history[j])
    with open(run_dir/'unix-results.csv','w',newline='') as f:
        log=csv.writer(f)
        log.writerow(['command','linux_output','font_output','linux_status','font_status','result'])
        log.writerows(checks)
    print('PASS',len(checks),'Linux comparisons, outputs and statuses,',len(history),'rows')
elif sys.argv[-1]=='import':
    # Start a new Qt document with the import prompt before any guest writes.
    assert (CARBON/'Import.txt').read_text()==BULK+sheet[1:]
    w.setPlainText(BULK+sheet[1:])
    c=w.textCursor();c.setPosition(1);w.setTextCursor(c);app.processEvents()
    commands=''.join(cmd+';' for cmd,_ in cases)
    w.insertPlainText(commands);app.processEvents()
    assert w.toPlainText()==BULK+commands+sheet[1:]
    caret(0)
    transcript=[]
    for cmd,out in cases:transcript[:0]=[('$ '+cmd).rstrip(),*out.splitlines()]
    for start in range(0,len(transcript),10):
        r=snap(start+1)
        for i in range(start,min(start+10,len(transcript))):
            assert r(i+1)==transcript[i],(i,r(i+1),transcript[i])
    print('PASS native one-shot import, 100 commands and 173 rows')
elif sys.argv[-1]=='full':
    # Fill past the 256-row journal and check every possible viewport start.
    commands=['echo one > f','echo two >> f','echo three >> f','echo four >> f']+['cat f']*96
    w.setPlainText(BULK+sheet[1:])
    c=w.textCursor();c.setPosition(1);w.setTextCursor(c);app.processEvents()
    w.insertPlainText(''.join(c+';' for c in commands));app.processEvents()
    caret(0)
    expected=(['$ cat f','one','two','three','four']*96)[:H]
    for i in range(1,H+1):
        r=snap(i)
        assert r(i)==expected[i-1],(i,r(i),expected[i-1])
    print('PASS all 176 rows after 484 lines, including clipped tile boundaries')
elif sys.argv[-1]=='distinct':
    from statistics import median
    for n in range(100):
        msg=f'line{n:03d}'
        feed('echo '+msg,msg)
    assert len(set(history[:H]))==H
    for i in range(1,H+1):
        r=snap(i)
        assert r(i)==history[i-1],(i,r(i),history[i-1])
    with open(run_dir/'distinct-keys.csv','w') as f:
        log=csv.writer(f)
        log.writerow(['command','column','key','ns'])
        log.writerows(m[:4] for m in measurements)
    times=[ns/1e6 for n,_,key,ns,_ in measurements if n>88 and key!=';']
    print('PASS 176 distinct rows, full-window typing median (ms)',median(times))
elif sys.argv[-1]=='filenames':
    from cases import filename_cases
    for i,(cmd,out) in enumerate(filename_cases):
        feed(cmd,out)
        if i==13:snap(0,'filenames')
    print('PASS exact filename case, append and independent deletion')
elif sys.argv[-1]=='continuous':
    # Never move the cursor or change the viewport between commands.
    w.setCursorWidth(2);app.setCursorFlashTime(0);w.setFocus()
    text='echo one > f;echo two >> f;echo three >> f;echo four >> f;cat f;'
    for k in text:
        QTest.keyClicks(w,k);app.processEvents()
        if k==';':caret(0)
    QTest.keyClicks(w,'echo nexz');QTest.keyClick(w,Qt.Key_Backspace)
    QTest.keyClicks(w,'t');app.processEvents();caret(9)
    assert w.toPlainText()==PREFIX+text+'echo next'+STOP+markers
    snap(0,'draft')
    QTest.keyClicks(w,';');app.processEvents();caret(0)
    assert w.toPlainText()==PREFIX+text+'echo next;'+STOP+markers
    r=snap(0,'ready')
    assert [r(i) for i in range(1,8)]==['$ echo next','next','$ cat f','one','two','three','four']
    print('PASS continuous typing, four-row output, draft correction and next prompt')
elif len(sys.argv)==1:
    for cmd,out in [('write a hello',''),('cat a','hello'),('write a world',''),('cat a','world'),('echo one > f',''),('echo two >> f',''),('cat f','one\ntwo'),('run fib 8','0 1 1 2 3 5 8 13')]:
        feed(cmd,out)
    snap(0,'editor')
    assert snap(4,'scrolled')(4)=='one'
    # Type after scrolling without manually returning to the input line.
    feed('cat a','world')
    print('PASS typing and scroll')
else:
    label=component(sys.argv[1])
    started=time.monotonic()
    cpu=time.process_time_ns()
    with open(run_dir/(label+'-commands.csv'),'w') as f:
        log=csv.writer(f);log.writerow(['number','command','expected_output','verified_caret_x','source_position'])
        for n,(cmd,out) in enumerate(cases,1):
            x=feed(cmd,out,sys.argv[1]=='insert')
            log.writerow([n,cmd,out,x,w.textCursor().position()]);f.flush()
            if n%10==0:print(n,'elapsed',round(time.monotonic()-started,1),flush=True)
    for i in range(0,len(history),10):
        r=snap(i+1)
        for j in range(i,min(i+10,len(history))):assert r(j+1)==history[j],(j,r(j+1),history[j])
    with open(run_dir/(label+'-keys.csv'),'w') as f:
        log=csv.writer(f);log.writerow(['command','column','key','ns','cumulative_cpu_ns'])
        log.writerows((n,i,k,t,c-cpu) for n,i,k,t,c in measurements)
    print('PASS all',len(history),'transcript rows')
