"""Each invocation opens a fresh renderer. Only visible rows cross the bridge."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root/'neon')]
import rollover
from carbon.run_results import output_dir
from tests.carbon.capacity import cabinet

engine, case, phase = sys.argv[1:]
out = output_dir('bridge', engine)/engine
out.mkdir(exist_ok=True)
from tests.journal.renderers import drive, blank
report = {}
target = out/f'{case}-{phase}.txt'
fixtures = Path(__file__).parent/'fixtures'
image = fixtures/'Bridge.txt' if case=='legacy' else out/f'{case}-write.txt'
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

def run(screen,paste,save,type_command):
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
        if case=="tree": assert target.read_bytes()==(fixtures/'Tree.txt').read_bytes()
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
        if case in ('tree','legacy','mixed'):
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
        elif case in ('tree','legacy','mixed'):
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
drive(engine,case,phase,source,target,run,report)
