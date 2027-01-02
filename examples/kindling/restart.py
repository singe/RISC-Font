"""Check visible pixels in independent processes against POSIX tr and grep."""
import sys,subprocess,hashlib
from workload import prepare,program,lines,demo,data,pipeline
from carbon.run_results import output_dir
from tests.journal.renderers import drive,blank,dialogue
from tests.carbon.capacity import wrap

engine,phase=sys.argv[1:]
out=output_dir('kindling',engine)/engine
out.mkdir(exist_ok=True)
previous={'compile':'edit','run':'compile','repeat':'run','read':'repeat',
          'reject':'compile','recover':'reject','tails':'compile','tails2':'compile'}
source=out/(previous[phase]+'.txt') if phase in previous else blank
target=out/(phase+'.txt')
report={}
lower=subprocess.check_output(['tr','A-Z','a-z'],input=data,env={'LC_ALL':'C'})
result=subprocess.check_output(['grep','hello'],input=lower)
assert len(lower)==8192 and len(result)==3584


def run(screen,paste,save,type_command):
    send=dialogue(screen,type_command,report,'$')
    def check_file(path,expected,size):
        for offset in range(0,len(expected),size):
            send(f'dd {path} p {offset} {size}')
            block=expected[offset:offset+size]
            assert block.endswith(b'\n')
            send('cat p',*(row for line in block.decode().splitlines() for row in wrap(line)))
        report[path]=hashlib.sha256(expected).hexdigest()
    if phase=='edit':
        paste(prepare)
        send('stat /data/big','big 8192 43')
        send('ed l.c','NEW',next_prompt='>')
        send('a','APPEND')
        for line in lines:send(line,'APPEND')
        send('.','OK')
        send('w','WRITTEN')
        send('q','QUIT',next_prompt='$')
    elif phase=='compile':
        send('cat l.c',*program)
        send('cc l.c -o lower')
        send('status','0')
        send('stat lower','lower 584 4')
    elif phase in ('run','repeat','recover'):
        if phase=='repeat':send('truncate /tmp/result 7')
        send(pipeline)
        send('status','0')
        send('stat /tmp/result','result 3584 19')
        send('fsck','OK')
        if phase=='run':send('cat /data/big | ./lower > all')
    elif phase=='read':
        check_file('/tmp/result',result,896)
        check_file('all',lower,1024)
        send('fsck','OK')
    elif phase=='reject':
        for cmd,reason in [('csrc x int main(){return u@}','invalid source'),
                           ('truncate x 257','source >256'),
                           ('csrc x int main(){puts("'+'A'*64+'")@}','image >1024')]:
            send(cmd)
            send('cc x -o lower','cc: '+reason+', unchanged')
            send('status','2')
        send('rm l.c')
    elif phase in ('tails','tails2'):
        for n in ([0,1,127,128,129] if phase=='tails' else [255,256,257,8191,8192]):
            send('cp /data/big x')
            send('truncate x '+str(n))
            send('cat x | ./lower > y')
            send('status','0')
            send('stat y',f'y {n} {(n+191)//192}')
            if n:
                k=min(n,15)
                send(f'dd y p {n-k} {k}')
                send('xxd -p p',lower[n-k:n].hex())
        send('fsck','OK')
    else:raise ValueError(phase)
    save(target)
    if phase=='edit':assert target.read_text()==demo

drive(engine,'kindling',phase,source,target,run,report)
print('KINDLING-RESULT',engine,phase,len(report['keys_ms']),report['maximum'],
      report['at_least_20'],report['sha256'],flush=True)
assert report['p95']<20,report['p95']
