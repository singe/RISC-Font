"""Each invocation opens a fresh renderer. Only visible rows cross the bridge."""
import hashlib, json, math, os, statistics, sys, time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root/'neon')]
import rollover
from carbon.run_results import output_dir
from tests.carbon.capacity import cabinet

engine, case, phase = sys.argv[1:]
out = output_dir('bridge', engine)/engine
out.mkdir(exist_ok=True)
report = dict(pid=os.getpid(), engine=engine, case=case, phase=phase, keys_ms=[], submissions={})
blank = root/'copy/Prompts.txt'
target = out/f'{case}-{phase}.txt'
image = out/f'{case}-write.txt'
saved = out/f'{case}-read.txt'
# Force a hole in both name and block allocation, then reuse freed blocks.
tree = ('echo discard > tmp;mkdir bin;echo Hi > /bin/a;rm tmp;'
        'csrc h.c int main(){puts("hello")@return 7@};cc h.c;mv a.out bin;'
        'echo Root > a;touch empty;mkdir work;cd work;export PATH=/bin;')
full = ''.join(f'touch f{i};truncate f{i} {8192 if i<8 else 1536};' for i in range(9))
overflow = ''.join('echo '+'abcde'*19+' >> big;' for _ in range(12))
nonzero=''.join(c+';' for c,_ in cabinet()[0][:44])
setup = dict(empty='', full=full, nonzero=nonzero, overflow=overflow).get(case,tree)
from font.layout import STOP as stop, W

def document(body):
    return blank.read_text().replace(stop,body+stop)

def check(*rows):
    got = screen(len(rows))
    assert got == list(rows), (got,rows)

def capture(cmd='snap'):
    rows = screen(49)
    assert rows[0] == '$ '+cmd and 'restore;' in rows, rows[:6]
    codes = rows[1:rows.index('restore;')]
    assert codes and all(len(c)==W+1 and c.startswith('~') and c.endswith(';') for c in codes)
    return ''.join(codes)+'restore;'

def issue(cmd,*expected):
    report['submissions'][cmd] = type_command(cmd)
    check('$ '+cmd,*expected)

def run():
    if case=='guards':
        paste('write go echo ready;batch go;')
        issue('roll','FINISH OR CANCEL JOB')
        paste('cancel;install x;')
        issue('roll','COMMIT OR ABORT UPLOAD')
        paste('abort;')
        issue('roll')
        capture('roll')
        issue('fsck','OK')
        save(target)
        return
    if case=='boundary':
        paste('true;'*rollover.ORDINARY)
        issue('roll')
        capture('roll')
        save(target)
        return
    if case=='large':
        paste(overflow)
        issue('roll','TOO LARGE - KEEP OLD SHEET')
        issue('fsck','OK')
        save(target)
        return
    if generation is not None:
        return rollover.exercise(generation,phase,source,target,report,check,issue,paste,
                                 save,capture,document,screen)
    if phase=='write':
        if setup: paste(setup)
        if case=='overflow':
            issue('snap','SNAP TOO LARGE')
            issue('fsck','OK')
            save(target)
            return
        export = 'roll' if case=='mixed' else 'snap'
        issue(export)
        body=capture(export)
        # Transfer visible text only. The original document is never saved.
        if case=='corrupt': body=body[:6]+('A' if body[6]!='A' else 'B')+body[7:]
        if case=='truncated': body=body[30:]
        if case=='live': body='echo keep > old;'+body
        target.write_text(document(body))
        if case=="tree": assert target.read_bytes()==(Path(__file__).parent/"fixtures/Bridge.txt").read_bytes()
        report['transfer_chars']=len(body)
    elif phase=='read':
        if case in ('corrupt','truncated','live'):
            check('$ restore','BAD SNAPSHOT')
            if case=='live': issue('cat old','keep')
            else: issue('df','TOTAL USED FREE','67584 0 67584')
            issue('fsck','OK')
            save(target)
            return
        check('$ restore','RESTORED')
        issue('fsck','OK')
        export = 'roll' if case=='mixed' else 'snap'
        issue(export)
        assert document(capture(export))==image.read_text()
        if case in ('tree','mixed'):
            issue('pwd','/')
            issue('cat /bin/a','Hi')
            issue('cat a','Root')
            issue('/bin/a.out','hello')
            issue('status','7')
            issue('echo More >> a')
        elif case=='nonzero':
            issue('df','TOTAL USED FREE','67584 67584 0')
            issue('cmp f x29','SAME')
            issue('truncate x29 1')
            issue('stat f','f 2112 11')
        elif case=='full':
            issue('df','TOTAL USED FREE','67584 67584 0')
            issue('cmp f0 f7','SAME')
            issue('status','0')
        else: issue('echo More > a')
        issue('fsck','OK')
        save(target)
    else:
        check('$ fsck','OK')
        if case=='full': issue('df','TOTAL USED FREE','67584 67584 0')
        elif case=='nonzero':
            issue('stat x29','x29 1 1')
            issue('stat f','f 2112 11')
        elif case in ('tree','mixed'):
            issue('cat a','Root','More')
            issue('/bin/a.out','hello')
        else: issue('cat a','More')
        issue('fsck','OK')
        save(target)

generation=int(case[1:]) if case.startswith('g') and case[1:].isdigit() else None
if generation is not None:
    source=out/f'{case}-fill.txt' if phase=='roll' else rollover.previous(out,generation,blank)
else:
    source={'write':blank,'read':image,'reopen':saved}[phase]
if engine=='qt':
    from tests.journal import test_restart as q
    report['version']=q.QT_VERSION_STR
    report['open_seconds']=q.load(source)
    def screen(n):
        result=[]
        for j in range(0,n,10): result+=q.screen(j+1,min(10,n-j))
        q.w.verticalScrollBar().setValue(0)
        q.app.processEvents()
        return result
    def paste(s):
        q.app.clipboard().setText(s)
        q.w.paste()
        q.app.processEvents()
    def save(path): path.write_text(q.w.toPlainText())
    def type_command(cmd):
        q.command(cmd)
        samples=q.keys[-len(cmd)-1:]
        report['keys_ms'].extend(round(t/1e6,3) for _,_,c,t in samples if c!=';')
        return round(samples[-1][-1]/1e6,3)
    run()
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
    def screen(n):
        pixels=rpc(rows=n)
        return [''.join(checks.abc.get(tuple(pixels[j:j+7]),'?') for j in range(i,i+224,7)).rstrip()
                for i in range(0,len(pixels),224)]
    def paste(s): rpc(insert=s)
    def save(path): path.write_text(rpc(save=True))
    def type_command(cmd):
        for c in cmd: report['keys_ms'].append(round(rpc(insert=c),3))
        return round(rpc(insert=';'),3)
    try: run()
    finally:
        process.stdin.close()
        assert process.wait(timeout=60)==0
else:
    import checks
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
        report['version']=browser.version
        page=browser.new_page(permissions=['clipboard-read','clipboard-write'])
        page.on('dialog',lambda d:d.accept())
        page.add_init_script("""let began;
            addEventListener('keydown',()=>began=performance.now(),true);
            document.addEventListener('rendered',()=>{
                document.getElementById('caret').getBoundingClientRect();
                window.elapsed=performance.now()-began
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
        def screen(n): return checks.read(page,n)
        def paste(s):
            page.evaluate('s=>navigator.clipboard.writeText(s)',s)
            page.keyboard.press('Control+v')
            page.wait_for_function('s=>edit.value.includes(s)',arg=s)
            checks.ready(page)
        def save(path):
            with page.expect_download() as dl: page.click('#save')
            dl.value.save_as(path)
        def type_command(cmd):
            for c in cmd+';':
                page.keyboard.type(c)
                ms=page.evaluate("""()=>finished===version?elapsed:new Promise(r=>
                    document.addEventListener('rendered',()=>r(elapsed),{once:true}))""")
                if c!=';': report['keys_ms'].append(round(ms,3))
            return round(ms,3)
        run()
        browser.close()
keys=sorted(report['keys_ms'])
report.update(sha256=hashlib.sha256(target.read_bytes()).hexdigest(),median=statistics.median(keys),
              p95=keys[math.ceil(.95*len(keys))-1],maximum=max(keys),at_least_20=sum(k>=20 for k in keys))
target.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS',engine,case,phase,report['median'],report['p95'],flush=True)
