"""One process per phase. All observations come from pixels and saved text."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from carbon.run_results import output_dir
from tests.journal.renderers import drive,blank,dialogue,LITERAL
from tests.carbon.capacity import wrap

engine,phase=sys.argv[1:]
out=output_dir('fine',engine)/engine
out.mkdir(exist_ok=True)
previous={'edit':'create','discard':'edit','reopen':'discard','save':'reopen',
          'verify':'save','original':'full','recover':'full','retry':'recover','readback':'retry'}
source=out/(previous[phase]+'.txt') if phase in previous else blank
target=out/(phase+'.txt')
report={}
old=['int main(){','puts("Hello");','return 0;','}']
new=[old[0],'puts("Hello@Neon");',*old[2:]]
large=['old','A'*100,'B'*100]


def run(screen,paste,save,type_command):
    active=phase in ('edit','discard','save','original','recover','retry')
    send=dialogue(screen,type_command,report,'>' if active else '$')
    def exact(path,contents):
        data=contents.encode('ascii')
        rows=[row for i in range(0,len(data),30) for row in wrap(data[i:i+30].hex())]
        send('xxd -p '+path,*rows)
    def disk_copy(lines):
        exact('hi.c','\n'.join(lines)+'\n')
    def quit():
        send('q','QUIT',next_prompt='$')
    def show(cmd,lines):
        send(cmd,*(row for s in lines for row in wrap(s)))
    if phase=='create':
        send('ed hi.c','NEW',next_prompt='>')
        send('a','APPEND')
        for s in [old[0],':puts("Hello")@',':return 0@','}']:
            send(s,'APPEND')
        send('.','OK')
        send('w','WRITTEN')
    elif phase=='edit':
        send('p',*old)
        send('i 2','LINE')
        send('temporary','OK')
        send('d 3','OK')
        send('p',old[0],'temporary',*old[2:])
        send('q','UNSAVED - w OR Q')
    elif phase=='discard':
        send('v',*old)
        send('p',old[0],'temporary',*old[2:])
        send('Q','DISCARDED',next_prompt='$')
    elif phase=='reopen':
        disk_copy(old)
        send('ed hi.c','EDIT',next_prompt='>')
        send('c 2','LINE')
    elif phase=='save':
        send(':puts("Hello@@Neon")@','OK')
        send('p',*new)
        send('v',*old)
        send('w','WRITTEN')
        quit()
    elif phase=='verify':
        disk_copy(new)
        send('cc hi.c')
        send('./a.out','Hello@Neon')
        send('status','0')
        send('fsck','OK')
    elif phase=='full':
        paste('truncate a 8064;'+''.join('cp a '+c+';' for c in 'bcdefgh')+
              'truncate i 2880;writeln j old;')
        send('df','TOTAL USED FREE','67584 67584 0')
        send('ed j','EDIT',next_prompt='>')
        send('a','APPEND')
        for s in large[1:]:send(s,'APPEND')
        send('.','OK')
        send('w','DISK FULL - BUFFER KEPT')
    elif phase=='original':
        # Branch from the failed save independently of the recovery run.
        send('Q','DISCARDED',next_prompt='$')
        exact('j','old\n')
        send('df','TOTAL USED FREE','67584 67584 0')
        send('fsck','OK')
    elif phase=='recover':
        send('v','old')
        show('p',large)
        send('rm /j','REFUSED')
        send('rm i','REMOVED')
    elif phase=='retry':
        send('v','old')
        show('p',large)
        send('w','WRITTEN')
        quit()
    elif phase=='readback':
        exact('j','\n'.join(large)+'\n')
        send('stat j','j 206 2')
        send('stat i','ERR')
        send('fsck','OK')
    elif phase=='limits':
        send('ed x','NEW',next_prompt='>')
        send('a','APPEND')
        for s in ['x'*128,'y'*126]:send(s,'APPEND')
        send(':','LIMIT - BUFFER KEPT')
        send('.','OK')
        send('d 3','BAD LINE')
        send('w','WRITTEN')
        quit()
        send('stat x','x 256 2')
        send('truncate x 257')
        send('ed x','TEXT OR SIZE LIMIT')
    elif phase=='literals':
        send('ed note','NEW',next_prompt='>')
        send('a','APPEND')
        for s in (LITERAL[0],':',':.',':cancel','a@b "c" | >'):send(s,'APPEND')
        send('.','OK')
        send('w','WRITTEN')
        quit()
        exact('note',LITERAL[1]+'\n\n.\ncancel\na@b "c" | >\n')
    elif phase=='lines':
        send('ed rows','NEW',next_prompt='>')
        send('a','APPEND')
        paste('x;'*32)
        send('extra','LIMIT - BUFFER KEPT')
        send('.','OK')
        send('d 32','OK')
        send('w','WRITTEN')
        quit()
        send('stat rows','rows 62 1')
    elif phase=='paths':
        send('mkdir src')
        send('ed /src','USAGE: ed FILE')
        send('write /src/t abc')
        send('ed /src/t','EDIT',next_prompt='>')
        send('w','WRITTEN')
        quit()
        exact('/src/t','abc')
        send('ed /src/t','EDIT',next_prompt='>')
        send('d 1','OK')
        send('cancel','CANCELLED',next_prompt='$')
        send('status','130')
        exact('/src/t','abc')
    else: raise ValueError(phase)
    save(target)
    if phase=='create':assert target.read_bytes()==(here/'Fine.txt').read_bytes()

drive(engine,'fine',phase,source,target,run,report)
print('FINE-RESULT',engine,phase,len(report['keys_ms']),report['maximum'],
      report['at_least_20'],report['sha256'],flush=True)
assert report['median']<20,report
