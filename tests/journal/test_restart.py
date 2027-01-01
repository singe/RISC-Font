"""Qt black-box test. Each invocation starts an independent process.
The editor receives only a UTF-8 sheet and the release TTF. Read output
from actual pixels, never from internal font data or a second renderer.
"""
from repo_paths import COPY
import csv, hashlib, json, math, os, statistics, subprocess, sys, time
from pathlib import Path
here=COPY
os.chdir(here)
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5.QtCore import QT_VERSION_STR, Qt
from PyQt5.QtWidgets import QApplication,QPlainTextEdit
from PyQt5.QtGui import QFont,QFontDatabase,QTextOption
from PyQt5.QtTest import QTest
from font.alphabet import rows
from tests.carbon.fixture import fixture,pipeline
from tests.carbon.capacity import wrap

mode,trial=sys.argv[1:] if __name__=="__main__" else ("guide","1")
from carbon.run_results import output_dir
if __name__=='__main__':
    out=output_dir('copy','qt')/'qt'
    out.mkdir(exist_ok=True)
    file=out/'Pipeline.txt'
stem=mode+'-'+trial
app=QApplication([])
font_id=QFontDatabase.addApplicationFont(str(here/'RISCFont-v1.48.1.ttf'))
assert font_id>=0
font=QFont('RISC Font')
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
w=QPlainTextEdit()
w.setFont(font)
w.setWordWrapMode(QTextOption.WrapAnywhere)
w.resize(884,571)
w.setCursorWidth(0)
w.show()
app.processEvents()
assert w.fontInfo().family()==font.family()
print(stem,os.getpid(),QT_VERSION_STR,w.fontInfo().family(),flush=True)
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
def screen(start,count,shot=None):
    w.verticalScrollBar().setValue(start)
    app.processEvents()
    im=w.viewport().grab().toImage()
    if shot:assert im.save(str(out/(shot+'.png')))
    block=w.document().firstBlock()
    top=w.blockBoundingGeometry(block).translated(w.contentOffset()).top()
    def line(n):
        y=int(top+block.layout().lineAt(n).y())+5
        assert 0<=y and y+24<im.height()
        def cell(j):
            return abc.get(tuple(sum((16>>k) for k in range(5) if im.pixelColor(6+j*24+4*k,y+4*r).red()<128) for r in range(7)),'?')
        return ''.join(cell(j) for j in range(32)).rstrip()
    return [line(i) for i in range(start,start+count)]
def verify(want,shot=None):
    actual=[]
    for i in range(0,len(want),10):
        actual+=screen(i,min(10,len(want)-i),shot if not i else None)
    assert actual==want,(actual,want)
    w.verticalScrollBar().setValue(0)
    app.processEvents()
def load(path):
    text=path.read_bytes().decode('utf-8')
    t=time.perf_counter()
    w.setPlainText(text)
    app.processEvents()
    if trial=='1':
        cursor=w.textCursor()
        cursor.setPosition(text.index(chr(0xe001)))
        w.setTextCursor(cursor)
    else:
        QTest.keyClick(w,Qt.Key_End)
        QTest.keyClick(w,Qt.Key_Left)
    app.processEvents()
    assert w.textCursor().position()==text.index(chr(0xe001))
    assert w.toPlainText()==text
    return round(time.perf_counter()-t,4)
keys=[]
def type_line(cmd,check_draft=None):
    for j,key in enumerate(cmd+';',1):
        if key==';' and check_draft: check_draft()
        t=time.perf_counter_ns()
        QTest.keyClicks(w,key)
        app.processEvents()
        keys.append((cmd,j,key,time.perf_counter_ns()-t))
        x=2 if key==';' else j+2
        r=w.cursorRect()
        assert (r.x(),r.y())==(4+x%35*24,4+x//35*40),(cmd,j,r)

def command(cmd,lines=()):
    type_line(cmd)
    verify(['$']+wrap('$ '+cmd)+list(lines))
def stats(data):
    data=sorted(t/1e6 for t in data)
    return dict(n=len(data),median_ms=round(statistics.median(data),3),
                p95_ms=round(data[math.ceil(.95*len(data))-1],3),
                at_least_20ms=sum(t>=20 for t in data),max_ms=round(max(data),3))
if __name__=="__main__":
    summary=dict(qt=QT_VERSION_STR,pid=os.getpid(),mode=mode,trial=trial)
    head=['$','$ fsck','OK','$ stat result','result 3584 19','$ status','0',
          '$ cat big | lower | grep hello >',' result','$ stat big','big 8192 43']
    if mode=='write':
        load(here/'Prompts.txt')
        setup,data=fixture()
        for cmd in setup:command(cmd)
        command('stat big',['big 8192 43'])
        command(pipeline)
        command('status',['0'])
        command('stat result',['result 3584 19'])
        command('fsck',['OK'])
        verify(head,'saved')
        text=w.toPlainText()
        assert text[1:text.index(chr(0xe001))]==''.join(k for _,_,k,_ in keys)
        file.write_bytes(text.encode('utf-8'))
        summary['pipeline_ms']=next(t/1e6 for c,i,k,t in keys if c==pipeline and k==';')
        summary['pipeline_typing']=stats(t for c,i,k,t in keys if c==pipeline and k!=';')
    elif mode=='read':
        summary['open_seconds']=load(file)
        verify(head,'reopened')
        print('cold open',summary['open_seconds'],flush=True)
        command('stat big',['big 8192 43'])
        command('stat result',['result 3584 19'])
        command('fsck',['OK'])
        command('echo kept > note')
        command('cat note',['kept'])
        verify(['$','$ cat note','kept','$ echo kept > note','$ fsck','OK','$ stat result','result 3584 19','$ stat big','big 8192 43'],'continued')
        (out/'continued.txt').write_bytes(w.toPlainText().encode())
    elif mode=='audit':
        summary['open_seconds']=load(out/'continued.txt')
        verify(['$','$ cat note','kept','$ echo kept > note','$ fsck','OK'])
        command('cat note',['kept'])
        # No reference bytes are fed into Qt. Read back the files through
        # ordinary dd/cat commands in whole-line sections that fit the screen.
        data=fixture()[1]
        lower=subprocess.check_output(['tr','A-Z','a-z'],input=data,env=dict(os.environ,LC_ALL='C'))
        result=subprocess.check_output(['grep','-aF','hello'],input=lower,env=dict(os.environ,LC_ALL='C'))
        for name,expected,size in [('big',data,1024),('result',result,896)]:
            assert len(expected)%size==0
            recovered=bytearray()
            for start in range(0,len(expected),size):
                command(f'dd {name} piece {start} {size}')
                part=expected[start:start+size]
                assert part.endswith(b'\n')
                lines=part.decode().splitlines()
                wanted=[r for line in lines for r in wrap(line)]
                command('cat piece',wanted)
                actual=[]
                for i in range(0,len(wanted),10):
                    actual+=screen(i+2,min(10,len(wanted)-i))
                w.verticalScrollBar().setValue(0);app.processEvents()
                for line in lines:
                    n=len(wrap(line))
                    recovered.extend((''.join(actual[:n])+'\n').encode())
                    actual=actual[n:]
                assert not actual
            assert recovered==expected
            summary[name]=dict(bytes=len(recovered),sha256=hashlib.sha256(recovered).hexdigest())
            print(name,summary[name],flush=True)
        command('fsck',['OK'])
    else:raise ValueError(mode)
    summary['document_sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
    summary['typing']=stats(t for c,i,k,t in keys if k!=';')
    summary['submission']=stats(t for c,i,k,t in keys if k==';')
    with (out/(stem+'.csv')).open('w') as f:
        log=csv.writer(f)
        log.writerow(['command','column','key','ns'])
        log.writerows(keys)
    (out/(stem+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print('PASS',summary,flush=True)
