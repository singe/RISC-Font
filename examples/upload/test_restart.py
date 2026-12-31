"""Black-box real clipboard and process restart tests for the two editors."""
import os,sys,statistics,time,math,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
os.chdir(here)
dir_mode='--directory' in sys.argv
if dir_mode:sys.argv.remove('--directory')
file_mode='--files' in sys.argv or dir_mode
if file_mode:
    if not dir_mode:sys.argv.remove('--files')
    here=root/'examples/executables'
sys.path.insert(0,str(root/'carbon'))
from run_results import output_dir
engine,stage=sys.argv[1:]
out=output_dir('paths' if dir_mode else here.name,engine)/engine
out.mkdir(exist_ok=True)
paste=(here/'Paste.txt').read_text()
doc=out/(engine+'.txt')
keys=[]
installed=['$ chmod +x vowels'] if file_mode else ['$ '+paste.split(';')[-2],'LOADED']
saved='./vowels Johannesburg' if file_mode else 'vowels Sneakernet'
if dir_mode:saved='vowels hello'
expected='Vowels: 2' if dir_mode else 'Vowels: 4'
def verify_flow():
    if dir_mode:
        if stage=='write':
            command('echo live','live')
            paste_once()
            command('rm pkg.b64')
            command('mkdir bin')
            command('mv vowels bin')
            command('export PATH=/bin')
            command('vowels hello','Vowels: 2')
        else:
            command('vowels AEIOU','Vowels: 5')
            command('echo $PATH','/bin')
            command('ls -l /bin','-rwx vowels 188 1')
            command('cd bin')
            command('pwd','/bin')
            command('./vowels why','Vowels: 0')
            command('cd ..')
            command('mkdir tools')
            command('mv bin/vowels tools')
            command('export PATH=/bin:/tools')
            command('vowels hello','Vowels: 2')
            command('chmod -x /tools/vowels')
            command('vowels hello','Permission denied')
            command('status','126')
            command('fsck','OK')
        return
    if file_mode:
        if stage=='write':
            command('echo live','live')
            paste_once()
            command('rm pkg.b64')
            command('ls -l','-rwx vowels 188 1')
            command('echo #!/bin/sh > go')
            command('echo echo works >> go')
            command('chmod +x go')
            command(saved,'Vowels: 4')
        else:
            command('./go','works')
            command('./vowels AEIOU','Vowels: 5')
            command('chmod -x vowels')
            command('./vowels why','Permission denied')
            command('status','126')
            command('chmod +x vowels')
            command('cp vowels count')
            command('rm vowels')
            command('./vowels hello','No such file')
            command('mv count cnt')
            command('./cnt hello','Vowels: 2')
            command('fsck','OK')
        return
    if stage=='write':
        command('echo live','live')
        paste_once()
        command('vowels Sneakernet','Vowels: 4')
    else:
        command('vowels RISC Font','Vowels: 2')
        command('vowels AEIOU','Vowels: 5')
        command('vowels rhythm','Vowels: 0')
        command('fsck','OK')
        command('unload vowels','UNLOADED')
        command('run vowels','NO APP')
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
assert paste in doc.read_text() and 'Vowels:' not in doc.read_text()
result["keys_ms"]=[round(t,3) for t in keys]
result.update(typing=stats(),document_sha256=hashlib.sha256(doc.read_bytes()).hexdigest())
print(result)
(out/(engine+'-'+stage+'.json')).write_text(json.dumps(result,indent=2)+'\n')
