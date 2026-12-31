"""Paste a separately compiled RFX4 file, save, exit, and verify from pixels."""
import os,sys,statistics,time,math,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
program,engine,stage=sys.argv[1:]
sys.path.insert(0,str(root/'carbon'))
from run_results import output_dir, component
out=output_dir('file-api',engine)/component(program)/engine
out.mkdir(exist_ok=True,parents=True)
paste=(here/(program+'.txt')).read_text()
doc=out/(engine+'.txt')
installed=['$ chmod +x '+program]
saved,expected=('./relay note','/tmp/note bytes 13') if program=='relay' else ('/probe','ABI OK')
if program=='stamp':
    saved,expected='./stamp /data/sub/file','Saved'
def verify_flow():
    if stage=='write':
        command('echo live','live')
        paste_once()
        command('rm pkg.b64')
        command('mkdir data')
        command('mkdir tmp')
        if program=='relay':
            command('echo Hello from C > /data/note')
            command('echo decoy > note')
        elif program=='stamp':
            command('mkdir /data/sub')
        else:
            command('cd tmp')
        command(saved,expected)
    elif program=='relay':
        command('cat /tmp/note','Hello from C')
        command('cat note','decoy')
        command('cmp /data/note /tmp/note','SAME')
        command('echo new > /data/note')
        command('./relay note','/tmp/note bytes 4')
        command('cat /tmp/note','new')
        command('echo Again > /data/next')
        command('cd /tmp')
        command('/relay next','/tmp/next bytes 6')
        command('cat next','Again')
        command('pwd','/tmp')
        command('/relay absent')
        command('status','3')
        command('fsck','OK')
    elif program=='stamp':
        command('cat /data/sub/file','stamped')
        command('cd tmp')
        command('/stamp ../data/sub/second','Saved')
        command('cat /data/sub/second','stamped')
        command('/stamp /missing/child')
        command('status','1')
        command('/stamp /data/sub')
        command('status','1')
        command('fsck','OK')
    else:
        command('pwd','/tmp')
        command('cat ../data/note','written')
        command('cat new','reused')
        command('fsck','OK')
        command('/probe','ABI OK')
        command('status','0')
        command('fsck','OK')
def stats():
    return dict(n=len(keys),median_ms=round(statistics.median(keys),3),
                p95_ms=round(sorted(keys)[math.ceil(.95*len(keys))-1],3),
                max_ms=round(max(keys),3),at_least_20ms=sum(v>=20 for v in keys))
result={}
if engine=='qt':
    sys.path.insert(0,str(root/'tests/journal'))
    import importlib.util
    spec=importlib.util.spec_from_file_location('qt',root/'tests/journal/test_restart.py')
    q=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    def command(cmd,*reply):q.command(cmd,reply)
    def paste_once():
        q.app.clipboard().setText(paste)
        t=time.perf_counter()
        q.QTest.keyClick(q.w,q.Qt.Key_V,q.Qt.ControlModifier)
        q.app.processEvents()
        result['paste_ms']=round((time.perf_counter()-t)*1000,2)
        q.verify(['$',*installed])
    result['version']=q.QT_VERSION_STR
    result['open_ms']=q.load(root/'copy/Prompts.txt' if stage=='write' else doc)*1000
    if stage=='read':q.verify(['$','$ '+saved,expected])
    verify_flow()
    if stage=='write':doc.write_bytes(q.w.toPlainText().encode())
    keys=[ns/1e6 for _,_,c,ns in q.keys if c!=';']
else:
    from playwright.sync_api import sync_playwright
    sys.path[:0]=[str(root/p) for p in ('neon','carbon','')]
    from checks import ready,verify
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
        ctx=browser.new_context(permissions=['clipboard-read','clipboard-write'])
        page=ctx.new_page()
        page.on('dialog',lambda d:d.accept())
        page.add_init_script("""window.keys=[];let t,key;
        addEventListener('keydown',e=>{t=performance.now();key=e.ctrlKey?'':e.key},true);
        document.addEventListener('rendered',()=>{
          document.getElementById('caret').getBoundingClientRect();
          if(key && key.length===1 && key!==';')keys.push(performance.now()-t);
          key=''
        })""")
        page.goto((root/'neon/Carbon-Copy-Neon.html').as_uri());ready(page)
        result['version']=browser.version
        if stage=='write':page.click('#fresh')
        else:
            page.set_input_files('#file',doc)
            page.wait_for_function("s=>edit.value.includes(s)",arg=saved+';')
        result['open_ms']=ready(page)
        if stage=='read':verify(page,['$ '+saved,expected])
        def command(cmd,*reply):
            for c in cmd+';':
                page.keyboard.type(c)
                page.evaluate("()=>finished===version?true:new Promise(r=>document.addEventListener('rendered',()=>r(true),{once:true}))")
            verify(page,['$ '+cmd,*reply])
        def paste_once():
            page.evaluate('s=>navigator.clipboard.writeText(s)',paste)
            page.keyboard.press('Control+v')
            page.wait_for_function("s=>edit.value.includes(s)",arg=paste)
            result['paste_ms']=ready(page)
            verify(page,installed)
        verify_flow()
        if stage=='write':
            with page.expect_download() as dl:page.click('#save')
            dl.value.save_as(doc)
        keys=page.evaluate('window.keys')
        browser.close()
assert paste in doc.read_text() and expected not in doc.read_text()
result["keys_ms"]=[round(t,3) for t in keys]
result.update(typing=stats(),document_sha256=hashlib.sha256(doc.read_bytes()).hexdigest())
print(program,engine,stage,result['typing'],flush=True)
(out/(engine+'-'+stage+'.json')).write_text(json.dumps(result,indent=2)+'\n')
