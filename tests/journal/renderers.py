"""Drive one fresh Qt, Chromium or Node renderer and time individual keys."""
import hashlib, json, math, os, statistics, sys, time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'neon'))
blank = root/'copy/Prompts.txt'


def drive(engine, case, phase, source, target, run, report):
    report.update(pid=os.getpid(),engine=engine,case=case,phase=phase,keys_ms=[],submissions={})
    if engine=='qt':
        from tests.journal import test_restart as q
        report['version']=q.QT_VERSION_STR
        report['open_seconds']=q.load(source)
        def screen(n,start=1):
            result=[]
            for j in range(0,n,10): result+=q.screen(j+start,min(10,n-j))
            q.w.verticalScrollBar().setValue(0)
            q.app.processEvents()
            return result
        def paste(s):
            q.app.clipboard().setText(s)
            q.w.paste()
            q.app.processEvents()
        def save(path): path.write_text(q.w.toPlainText())
        def type_command(cmd,check_draft=None):
            if check_draft: q.type_line(cmd,check_draft)
            else: q.command(cmd)
            samples=q.keys[-len(cmd)-1:]
            report['keys_ms'].extend(round(t/1e6,3) for _,_,c,t in samples if c!=';')
            return round(samples[-1][-1]/1e6,3)
        run(screen,paste,save,type_command)
    elif engine=='node':
        import subprocess, checks
        report['version']=subprocess.check_output(['node','-v'],text=True).strip()
        process=subprocess.Popen(['node',str(Path(__file__).with_name('neon.cjs')),
                                 str(root/'neon/Carbon-Copy-Neon.html')],text=True,
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        def rpc(**params):
            print(json.dumps(params),file=process.stdin,flush=True)
            return json.loads(process.stdout.readline())
        rpc()
        started=time.perf_counter()
        rpc(open=source.read_text())
        report['open_seconds']=time.perf_counter()-started
        def screen(n,start=1):
            pixels=rpc(rows=n,start=start)
            return [''.join(checks.abc.get(tuple(pixels[j:j+7]),'?') for j in range(i,i+224,7)).rstrip()
                    for i in range(0,len(pixels),224)]
        def paste(s): rpc(insert=s)
        def save(path): path.write_text(rpc(save=True))
        def type_command(cmd,check_draft=None):
            for c in cmd: report['keys_ms'].append(round(rpc(insert=c),3))
            if check_draft: check_draft()
            return round(rpc(insert=';'),3)
        try: run(screen,paste,save,type_command)
        finally:
            process.stdin.close()
            assert process.wait(timeout=60)==0
    elif engine=='chromium':
        import checks
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
            report['version']=browser.version
            page=browser.new_page(permissions=['clipboard-read','clipboard-write'])
            page.on('dialog',lambda d:d.accept())
            page.add_init_script("""let began;
                window.keyStages=[];
                addEventListener('keydown',()=>began=performance.now(),true);
                document.addEventListener('rendered',()=>{
                    document.getElementById('caret').getBoundingClientRect();
                    const end=performance.now();
                    window.elapsed=end-began;
                    if(Number.isFinite(began)){
                        const {sent,received,layout,rows}=lastRender;
                        keyStages.push([sent-began,layout,received-sent-layout,end-received,rows]);
                        began=undefined;
                    }
                });""")
            page.goto((root/'neon/Carbon-Copy-Neon.html').as_uri())
            checks.ready(page)
            started=time.perf_counter()
            if source==blank: page.click('#fresh')
            else:
                page.set_input_files('#file',source)
                page.wait_for_function('s=>edit.value===s',arg=source.read_text())
            checks.ready(page)
            report['open_seconds']=time.perf_counter()-started
            def screen(n,start=1): return checks.read(page,n,start)
            def paste(s):
                page.evaluate('s=>navigator.clipboard.writeText(s)',s)
                page.keyboard.press('Control+v')
                page.wait_for_function('s=>edit.value.includes(s)',arg=s)
                checks.ready(page)
            def save(path):
                with page.expect_download() as dl: page.click('#save')
                dl.value.save_as(path)
            def type_command(cmd,check_draft=None):
                for c in cmd+';':
                    if c==';' and check_draft: check_draft()
                    page.keyboard.type(c)
                    ms=page.evaluate("""()=>finished===version?elapsed:new Promise(r=>
                        document.addEventListener('rendered',()=>r(elapsed),{once:true}))""")
                    if c!=';': report['keys_ms'].append(round(ms,3))
                return round(ms,3)
            run(screen,paste,save,type_command)
            if case=='hair-trigger':
                report['stages']=page.evaluate('keyStages')
            browser.close()
    else:
        raise ValueError(engine)
    keys=sorted(report['keys_ms'])
    report.update(sha256=hashlib.sha256(target.read_bytes()).hexdigest(),median=statistics.median(keys),
                  p95=keys[math.ceil(.95*len(keys))-1],maximum=max(keys),at_least_20=sum(k>=20 for k in keys))
    target.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',engine,case,phase,report['median'],report['p95'],flush=True)


def dialogue(screen,type_command,report,prompt):
    """Check ownership before, during and after each submission from pixels."""
    from tests.carbon.capacity import wrap
    def check_prompt():
        got=screen(1,0)
        assert got==[prompt],(report['phase'],got,prompt)
    check_prompt()
    def send(s,*rows,next_prompt=None):
        nonlocal prompt
        check_prompt()
        def check_draft():
            line=screen(1,0)[0]
            assert line.startswith(prompt+' '),(s,line,prompt)
        report['submissions'][s]=type_command(s,check_draft)
        expected=[*wrap(prompt+' '+s),*rows]
        got=screen(len(expected))
        assert got==expected,(got,expected)
        if next_prompt is not None: prompt=next_prompt
        check_prompt()
    return send


# Both the guest and Fine Editor use the same quoted line decoder.
LITERAL=':two@three@@four','two;three@four'
