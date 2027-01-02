"""Read guest output from pixels, reopening only the saved UTF-8 journal."""
import sys
from workload import prepare, program, demo, data
from carbon.run_results import output_dir
from tests.journal.renderers import drive, blank, dialogue
from tests.carbon.capacity import wrap

engine,phase=sys.argv[1:]
out=output_dir('scriptorium',engine)/engine
out.mkdir(exist_ok=True)
previous={'run':'edit','resume':'run','second':'resume','read':'second',
          'cancel':'spin','snapshot':'queue','limit':'spin'}
source=out/(previous[phase]+'.txt') if phase in previous else blank
target=out/(phase+'.txt')
report={}


def run(screen,paste,save,type_command):
    send=dialogue(screen,type_command,report,'$')
    def check(expected,status):
        send('status',str(status))
        send('xxd -p out',expected.hex())
        send('fsck','OK')
    def edit(name,lines):
        paste(';'.join(['ed '+name,'a',*lines,'.','w','q'])+';')
    if phase=='edit':
        paste(prepare)
        send('ed report','NEW',next_prompt='>')
        send('a','APPEND')
        for line in program:send(line,'APPEND')
        send('.','OK')
        send('w','WRITTEN')
        send('q','QUIT',next_prompt='$')
    elif phase=='run':
        send('cat report',*(row for line in program for row in wrap(line)))
        send('source -s report /data/big out','PAUSED')
    elif phase=='resume':
        send('resume','PAUSED')
        send('resume','PAUSED')
        send('resume')
    elif phase=='second':
        hits=[line for line in data.lower().splitlines(True) if b'hello' in line]
        check(f'matches {len(hits)}\n'.encode(),0)
        send('stat hits',f'hits {sum(map(len,hits))} 19')
        paste('echo HELLO > x;echo other >> x;echo Hello >> x;')
        send('source -s report x out')
    elif phase=='read':
        check(b'matches 2\n',0)
        send('source -s report none out')
        check(b'missing\n',7)
    elif phase=='spin':
        edit('spin',['echo kept > mark','while true','done'])
        send('source -s spin','PAUSED')
    elif phase=='cancel':
        send('cancel','CANCELLED')
        send('status','130')
        send('cat mark','kept')
        send('echo recovered','recovered')
    elif phase=='limit':
        for _ in range(6):send('resume','PAUSED')
        send('resume','STEP LIMIT')
        send('status','124')
        send('cat mark','kept')
    elif phase=='queue':
        edit('go',['echo "$1" > out'])
        send('batch -s go first','JOB READY')
    elif phase=='snapshot':
        send('resume')
        check(b'first\n',0)
        send('write go echo changed')
        send('batch -s - second','JOB READY')
        send('resume')
        check(b'second\n',0)
        send('source go','changed')
    elif phase=='bounds':
        edit('go',['let n 3','while n','sub n 1','done','echo $n'])
        send('source -s go','0')
        edit('over',['let n 9999','add n 1'])
        edit('under',['sub n 1'])
        for cmd in ['over','under','absent','go a b c','go x|y']:
            send('source -s '+cmd,'SCRIPT ERR')
            send('status','2')
        edit('cond',['false','if ok','echo $2','else','echo failed $?','fi'])
        send('source -s cond','failed 1')
        send('fsck','OK')
    else:raise ValueError(phase)
    save(target)
    if phase=='edit':assert target.read_text()==demo

drive(engine,'scriptorium',phase,source,target,run,report)
print('SCRIPTORIUM-RESULT',engine,phase,len(report['keys_ms']),report['maximum'],
      report['at_least_20'],report['sha256'],flush=True)
assert report['p95']<20,report['p95']
