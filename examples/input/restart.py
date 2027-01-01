"""No guest hooks. Submit ordinary text, decode displayed pixels and save the sheet."""
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root))
from tests.journal.renderers import drive, blank
from tests.carbon.capacity import wrap
from carbon.run_results import output_dir

engine,phase=sys.argv[1:]
out=output_dir('input',engine)/engine
out.mkdir(exist_ok=True)
target=out/(phase+'.txt')
report={}
previous={'first':'launch','second':'first','reopen':'second','empty':'launch',
          'cancel':'first','eof':'launch','quoted':'launch','long':'launch'}
source=out/(previous[phase]+'.txt') if phase in previous else blank
one='one | cat > f $x & "hi" @'
two=':two@three@@four'
initial=['$ ./ask','first','INPUT']
after=['> '+one,one,'second','INPUT',*initial]
finished=['> '+two,'two;three@four','done',*after]

def run(screen,paste,save,type_command):
    prompt='>' if phase in ('first','second','empty','eof','cancel','quoted','long') else '$'
    def check_prompt():
        got=screen(1,0)
        assert got==[prompt],(phase,got,prompt)
    check_prompt()
    def expect(rows):
        got=screen(len(rows))
        assert got==rows,(got,rows)
    def repaint(rows):
        before=screen(32)
        assert before[:len(rows)]==rows,(before,rows)
        assert screen(32)==before
    def send(s,*rows):
        nonlocal prompt
        check_prompt()
        def check_draft():
            line=screen(1,0)[0]
            assert line.startswith(prompt+' '),(phase,s,line,prompt)
        report['submissions'][s]=type_command(s,check_draft)
        expect([*wrap(prompt+' '+s),*rows])
        prompt='>' if rows and rows[-1].startswith('INPUT') else '$'
        check_prompt()
    def next_prompt(code):
        send('status',str(code))
        send('echo ready','ready')
        send('fsck','OK')
    if phase=='launch':
        paste((here/'ask.txt').read_text()+'rm pkg.b64;')
        send('./ask','first','INPUT')
        repaint(initial)
    elif phase=='first':
        repaint(initial)
        send(one,one,'second','INPUT')
        repaint(after)
    elif phase=='second':
        repaint(after)
        send(two,'two;three@four','done')
        repaint(finished)
    elif phase=='reopen':
        repaint(finished)
        next_prompt(0)
        send('stat f','ERR')
        send('uname -r','1.48.1')
    elif phase=='empty':
        send(':','','second','INPUT')
        send('last','last','done')
        next_prompt(0)
    elif phase=='eof':
        send('eof','EOF')
        next_prompt(2)
    elif phase=='cancel':
        repaint(after)
        send('roll','INPUT - FINISH OR CANCEL')
        send('cancel','CANCELLED')
        next_prompt(130)
        send('./ask','first','INPUT')
        send('again','again','second','INPUT')
        send('eof','EOF')
        next_prompt(2)
    elif phase=='quoted':
        send(':eof','eof','second','INPUT')
        send(':cancel','cancel','done')
        next_prompt(0)
    elif phase=='long':
        line='0123456789abcdef'*8
        send(line,*wrap(line),'','second','INPUT')
        send('end','end','done')
        next_prompt(0)
    elif phase=='bindings':
        paste((root/'examples/pipeline-stage/lower.txt').read_text()+'rm pkg.b64;echo ABC > f;')
        send('./lower < f','abc')
        send('cat f | ./lower | upper','ABC')
        send('./lower','INPUT')
        send('UPPER','upper','INPUT')
        send('eof')
        next_prompt(0)
    else:
        raise ValueError(phase)
    save(target)
    if phase=='launch': assert target.read_bytes()==(here/'Awaiting.txt').read_bytes()

drive(engine,'input',phase,source,target,run,report)
print('INPUT-RESULT',engine,phase,len(report['keys_ms']),report['maximum'],
      report['at_least_20'],report['sha256'],flush=True)
assert report['median']<20, report
