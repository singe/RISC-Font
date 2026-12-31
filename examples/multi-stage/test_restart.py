"""Each invocation is a new Qt or browser process, using visible pixels only."""
import os,sys,json,math,statistics,hashlib
from pathlib import Path
from time import perf_counter
from workload import root,install,result,wrap,run,head,pipeline,body,data
engine,stage=sys.argv[1:]
sys.path.insert(0,str(root/'carbon'))
from run_results import output_dir
out=output_dir('multi-stage',engine)/engine
out.mkdir(parents=True,exist_ok=True)
doc=out/('Repeated.txt' if stage=='repeat' else 'Pipeline.txt')
report=dict(engine=engine,stage=stage,submissions={})
keys=[]
def issue(cmd):
    before=len(keys)
    report['submissions'].setdefault(cmd,[]).append(type_command(cmd))
    if cmd==pipeline:report['pipeline_keys']=keys[before:]
def exercise():
    if stage=='write':
        started=perf_counter()
        paste()
        report["paste_ms"]=round((perf_counter()-started)*1000,3)
        issue('stat /data/big')
        verify(['$ stat /data/big','big 8192 43'])
    else:verify(head)
    if stage in ('write','read'):
        if stage=='read':
            issue('truncate /tmp/result 7')
            issue('stat /tmp/result')
            verify(['$ stat /tmp/result','result 7 1'])
        for cmd in run:issue(cmd)
        verify(head)
        save(doc if stage=='write' else out/'Repeated.txt')
    elif stage in ('data','tmp','repeat'):
        recovered=bytearray()
        path,expected,size=('/data/big',data,1024) if stage=='data' else ('/tmp/result',result,896)
        for start in range(0,len(expected),size):
            issue(f'dd {path} p {start} {size}')
            issue('cat p')
            lines=expected[start:start+size].decode().splitlines()
            rows=read_rows(1+sum(len(wrap(l)) for l in lines))
            assert rows.pop(0)=='$ cat p'
            for line in lines:
                for _ in wrap(line):
                    recovered.extend(rows.pop(0).encode())
                recovered.extend(b'\n')
        assert recovered==expected,(stage,len(recovered),recovered[-64:])
        report['bytes']=len(recovered)
        report['sha256']=hashlib.sha256(recovered).hexdigest()
        if stage!='data':
            issue('fsck')
            verify(['$ fsck','OK'])
    else:assert stage=='demo'
def verify(wanted):
    got=read_rows(len(wanted))
    assert got==wanted,(got,wanted)
if engine=='qt':
    sys.path.insert(0,str(root/'tests/journal'))
    import test_restart as q
    report['version']=q.QT_VERSION_STR
    report['open_seconds']=q.load(q.here/'Prompts.txt' if stage=='write' else doc)
    def paste():
        q.app.clipboard().setText(install)
        q.w.paste();q.app.processEvents()
    def type_command(cmd):
        q.command(cmd)
        sample=q.keys[-len(cmd)-1:]
        keys.extend(round(t/1e6,3) for _,_,c,t in sample if c!=';')
        return round(sample[-1][-1]/1e6,3)
    def read_rows(n):
        rows=[]
        for i in range(0,n,10):rows+=q.screen(i+1,min(n-i,10))
        q.w.verticalScrollBar().setValue(0);q.app.processEvents()
        return rows
    def save(path):path.write_bytes(q.w.toPlainText().encode())
    exercise()
else:
    from playwright.sync_api import sync_playwright
    sys.path[:0]=[str(root/p) for p in ('neon','carbon','')]
    import checks
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
        report['version']=browser.version
        page=browser.new_page(permissions=['clipboard-read','clipboard-write'])
        page.on('dialog',lambda d:d.accept())
        page.add_init_script("""let started;
          addEventListener('keydown',()=>started=performance.now(),true);
          document.addEventListener('rendered',()=>{
            document.getElementById('caret').getBoundingClientRect();
            window.elapsed=performance.now()-started
          });""")
        page.goto((root/'neon/Carbon-Copy-Neon.html').as_uri())
        checks.ready(page)
        started=perf_counter()
        if stage=='write':page.click('#fresh')
        elif stage=='demo':page.locator('.item',has_text='Two C stages').click()
        else:
            page.set_input_files('#file',doc)
            page.wait_for_function("()=>edit.value.includes('./lower | ./grep hello')")
        checks.ready(page)
        report['open_seconds']=perf_counter()-started
        def paste():
            page.evaluate('s=>navigator.clipboard.writeText(s)',install)
            page.keyboard.press('Control+v')
            page.wait_for_function("()=>edit.value.includes('chmod +x grep;')")
            checks.ready(page)
        def type_command(cmd):
            for c in cmd+';':
                page.keyboard.type(c)
                ms=page.evaluate("""()=>finished===version?elapsed:new Promise(r=>document.addEventListener('rendered',()=>r(elapsed),{once:true}))""")
                if c!=';':keys.append(round(ms,3))
            return round(ms,3)
        def read_rows(n):return checks.read(page,n)
        def save(path):
            with page.expect_download() as dl:page.click('#save')
            dl.value.save_as(path)
        exercise()
        browser.close()
if keys:
    saved=body+('truncate /tmp/result 7;stat /tmp/result;'+';'.join(run)+';' if stage=='repeat' else '')
    assert doc.read_text()==(root/'copy/Prompts.txt').read_text().replace(chr(0xe001),saved+chr(0xe001))
    report['typing']=dict(n=len(keys),median=statistics.median(keys),p95=sorted(keys)[math.ceil(.95*len(keys))-1],maximum=max(keys),over_or_equal_20=sum(t>=20 for t in keys))
    report['keys_ms']=keys
(out/(stage+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print('PASS',engine,stage,report.get('typing'),report['submissions'].get(pipeline),report.get('sha256'),flush=True)
