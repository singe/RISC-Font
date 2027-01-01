"""Pixel checks of standalone chmod, decoders, image validation and catalogue isolation."""
from pathlib import Path
import sys,struct
from encode import encode
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
def check(line,*rows):
    q.app.clipboard().setText(line)
    q.w.paste();q.app.processEvents()
    print(line[-45:],q.screen(0,4),flush=True)
    q.verify(['$',*rows])
raw=(here.parents[1]/'examples/upload/vowels.rfx').read_bytes()
case=sys.argv[1]
if case in ('max','hex'):
    padded=raw[:4]+struct.pack('<I',1024)+raw[8:].ljust(1032,b'\0')
    check(encode(padded,'full',case=='hex'),'$ chmod +x full')
    check('stat full;','$ stat full','full 1040 6')
    check('./full alphabet;','$ ./full alphabet','Vowels: 3')
elif case=='words':
    cmd=encode((here/'words.rfx').read_bytes(),'a.out')
    assert cmd==(here/'Words.txt').read_text()
    check(cmd,'$ chmod +x a.out')
    check('./a.out one two three;','$ ./a.out one two three','Words: 3')
    check('./a.out;status;','$ status','1','$ ./a.out','Words: 0')
elif case=='errors':
    check('echo hello > t;./t;status;','$ status','126','$ ./t','Permission denied')
    check('chmod +x t;./t;','$ ./t','Exec format error')
    check('echo ! > src;base64 -d src > t;','$ base64 -d src > t','Invalid input')
    check('cat t;','$ cat t','hello')
    check('echo a > src;xxd -r -p src > t;','$ xxd -r -p src > t','Invalid input')
    check('rm t;echo test > f;./f;','$ ./f','Permission denied')
    check('./missing;status;','$ status','127','$ ./missing','No such file')
    check('echo #!/bin/sh > s;echo echo hello >> s;echo false >> s;chmod +x s;./s;status;','$ status','1','$ ./s','hello')
elif case=='banks':
    check('load args;load read;load hello;','$ load hello','LOADED')
    for n in ['a','b','c','d']:
        check(encode(raw,n),'$ chmod +x '+n)
        check('./'+n+' nice;','$ ./'+n+' nice','Vowels: 2')
    check('args abc;','$ args abc','3:abc')
    check('exec;','$ exec','NO IMAGE')
elif case=='status':
    check(encode((here.parents[1]/'userland/payloads/hello.rfx').read_bytes(),'hi'),'$ chmod +x hi')
    check('./hi world;status;','$ status','23','$ ./hi world','HELLO world')
    check('cp hi alt;rm hi;./alt OK;','$ ./alt OK','HELLO OK')
    check('truncate alt 36;./alt;','$ ./alt','Exec format error')
check('fsck;','$ fsck','OK')
print('PASS',case)
