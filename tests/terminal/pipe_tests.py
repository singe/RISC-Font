"""Independent native-oracle verification of actual font-only pipelines."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,subprocess,tempfile,struct
from pathlib import Path
from terminal.render import Session
from verify import expected_pixels,visible
from session_tests import oracle,sha
from tools.rfxpack import compile_payload
FONT=ROOT/'terminal/RISC-Font-v10.ttf'
def main():
    before=sha(FONT.read_bytes());tests=[];faults=[]
    def tx(c,old=None,payload=b'',expected=None,face=None):
        out,steps,want=oracle(c,payload,old)
        if expected is not None:assert out==expected,(c,out,expected)
        if face:_,lit,ms,ver,new=face.exchange(c,payload,old)
        else:
            with Session(FONT) as f:_,lit,ms,ver,new=f.exchange(c,payload,old)
        assert lit==expected_pixels(out),(c,out,visible(lit),steps)
        assert new==want,(c,'checkpoint mismatch',sha(new or b''),sha(want or b''))
        assert new is not None,(c,'expected commit')
        r=dict(command=c,output=out.decode('ascii',errors='backslashreplace'),guest_steps=steps,render_ms=round(ms,3),
               input_sha256=sha(old) if old else None,checkpoint_sha256=sha(new),checkpoint_bytes=len(new),
               payload_bytes=len(payload),freetype=ver)
        tests.append(r);print(r,flush=True);return new
    def app(n):return (ROOT/'userland/utilities'/f'{n}.rfx').read_bytes()
    s=tx('writeln a FIRST',expected=b'')
    s=tx('writeln a SECOND',s,expected=b'')
    for c,e in [
      ('cat a | grep FIRST',b'FIRST\n'),('head -n 2 a | wc',b'2 2 13\n'),
      ('cat a | grep FIRST | wc',b'1 1 6\n'),('cat<a|wc',b'2 2 13\n'),
      ('wc < a',b'2 2 13\n'),('cat a|wc|cat',b'2 2 13\n'),
      ('echo WORD | wc',b'1 1 5\n'),('cat a | head -n 1 > b',b''),
      ('cat b',b'FIRST\n'),('grep SECOND < a >> b',b''),
      ('cat b',b'FIRST\nSECOND\n'),('cat a | grep NEVER | wc',b'0 0 0\n'),
      ('status',b'0\n'),('cat a | grep NEVER',b''),('status',b'1\n'),
      ('cat a | head -n 0 | wc',b'0 0 0\n'),('cat a | grep FIRST | cat -',b'FIRST\n'),
      ('cat a | head -n 1 | wc -',b'1 1 6\n'),('cat a | grep FIRST -',b'FIRST\n'),
      ('cat > c < a',b''),('cat c',b'FIRST\nSECOND\n'),('cat',b''),('wc',b'0 0 0\n'),
      ('cat missing | wc',b'ERR\n0 0 0\n'),('notcmd | wc',b'ERR\n0 0 0\n'),('echo A | notcmd',b'ERR\n'),('status',b'127\n'),('grep X missing',b'ERR\n'),
      ('status',b'1\n'),('head -n',b'ERR\n'),('status',b'2\n'),
    ]:s=tx(c,s,expected=e)
    for c in ['echo X | | wc','| wc','echo X |','echo X | wc | wc | wc',
              'echo X > b | wc','echo X | wc < a','cat < a < b','echo X > b >> c',
              'cat <> a','echo >','cat < missing','cat > longname123','cat >>> b',
              'cat > b junk','echo X |    ']:
        s=tx(c,s,expected=b'REDIR ERR\n')
    s=tx('cat b',s,expected=b'FIRST\nSECOND\n')
    # No synthetic trailing newline inside the pipe or redirection.
    s=tx('write raw ABC',s,expected=b'')
    s=tx('cat raw | wc',s,expected=b'0 1 3\n')
    s=tx('cat raw > d',s,expected=b'')
    s=tx('wc d',s,expected=b'0 1 3\n')
    # External compiled users of fd 0 participate in pipelines, not just ROM filters.
    s=tx('load',s,app('wc'),b'LOADED\n')
    s=tx('cat a | exec',s,expected=b'2 2 13\n')
    s=tx('exec < a',s,expected=b'2 2 13\n')
    s=tx('exec',s,expected=b'0 0 0\n') # no stale stream after prior command
    s=tx('load',s,app('head'),b'LOADED\n')
    s=tx('cat a | exec -n 1 | wc',s,expected=b'1 1 6\n')
    s=tx('exec -n 1 < a > b',s,expected=b'')
    s=tx('cat b',s,expected=b'FIRST\n')
    s=tx('load',s,app('grep'),b'LOADED\n')
    s=tx('cat a | exec FIRST | wc',s,expected=b'1 1 6\n')
    # Same-face execution without retransporting the already-loaded image.
    with Session(FONT) as f:
        clean=tx('writeln a FIRST',expected=b'',face=f)
        clean=tx('writeln a SECOND',clean,expected=b'',face=f)
        clean=tx('load',clean,app('grep'),b'LOADED\n',face=f)
        tx('cat a | exec SECOND | wc',clean,expected=b'1 1 7\n',face=f)
    s=tx('exec SECOND < a > b',s,expected=b'')
    s=tx('cat b',s,expected=b'SECOND\n')
    s=tx('load',s,app('cat'),b'LOADED\n')
    s=tx('echo A | exec | exec',s,expected=b'A\n')
    s=tx('exec',s,expected=b'')
    # All eight real file slots occupied, unnamed pipes still work.
    full=None
    for n in 'abcdefgh':full=tx('write '+n+' DATA',full,expected=b'')
    full=tx('cat a | wc',full,expected=b'0 1 4\n')
    full=tx('ls',full,expected=b'a b c d e f g h\n')
    full=tx('echo A | cat > i',full,expected=b'REDIR ERR\n')
    full=tx('ls',full,expected=b'a b c d e f g h\n')
    # Interleave independent checkpoints in the same face.
    with Session(FONT) as f:
        a=tx('write z ONE',face=f,expected=b'')
        b=tx('write z TWO',face=f,expected=b'')
        a=tx('cat z | cat',a,expected=b'ONE',face=f)
        b=tx('cat z | cat',b,expected=b'TWO',face=f)
        tx('cat',face=f,expected=b'')
        tx('cat z | cat',a,expected=b'ONE',face=f)
    # Compile fresh guest programs only after the font has already been built.
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);src=p/'probe.c';exe=p/'probe.elf'
        def compile_body(body):
            src.write_text('#include "'+str(ROOT/'include/minicrt.h')+'"\nAPP_ENTRY int app_main(const struct RiscAPI *a,const char *args){'+body+'}\n')
            return compile_payload(src,exe)
        # Read from fd0 in chunks, check EOF, zero-length reads and invalid operations.
        chunk=compile_body('u8 b[8];if(r_read(a,0,b,0)!=0)return 1;if(r_read(a,0,b,2)!=2||b[0]!=65||b[1]!=66)return 2;if(r_read(a,0,b,8)!=2||b[0]!=67||b[1]!=10)return 3;if(r_read(a,0,b,8)!=0)return 4;if(r_write(a,0,b,1)!=-1||r_seek(a,0,0,0)!=-1||r_close(a,0)!=-1)return 5;return r_write(a,1,(const u8*)"OK\\n",3)!=3;')
        q=tx('load',payload=chunk,expected=b'LOADED\n')
        q=tx('echo ABC | exec',q,expected=b'OK\n')
        q=tx('status',q,expected=b'0\n')
        q=tx('writeln src ABC',q,expected=b'')
        q=tx('exec < src',q,expected=b'OK\n')
        # stderr escapes both pipe and final stdout redirection.
        err=compile_body('r_write(a,2,"SIDE\\n",5);r_write(a,1,"DATA",4);return 0;')
        q=tx('load',q,err,b'LOADED\n')
        q=tx('exec | cat > st',q,expected=b'SIDE\n')
        q=tx('wc st',q,expected=b'0 1 4\n')
        # Full 128-byte binary stream including embedded NUL and high bytes.
        writer=compile_body('static const u8 d[128] __attribute__((aligned(4)))={[0]=128,[1]=255,[63]=17,[127]=254};return r_write(a,1,d,128)!=128;')
        q=tx('load',q,writer,b'LOADED\n')
        q=tx('exec | cat > bin',q,expected=b'')
        q=tx('run wc bin',q,expected=b'128 bytes\n')
        q=tx('echo X | cat >> bin',q,expected=b'REDIR FULL\n')
        q=tx('run wc bin',q,expected=b'128 bytes\n')
        reader=compile_body('u8 d[128];int n=r_read(a,0,d,128);if(n!=128||r_read(a,0,d,1)!=0)return 1;return d[0]!=128||d[1]!=255||d[2]!=0||d[63]!=17||d[64]!=0||d[127]!=254?2:0;')
        q=tx('load',q,reader,b'LOADED\n')
        q=tx('exec < bin',q,expected=b'')
        q=tx('status',q,expected=b'0\n')
        q=tx('cat bin | exec',q,expected=b'')
        q=tx('status',q,expected=b'0\n')
        # Overflow must abort before downstream final redirection truncates a file.
        overflow=compile_body('static const u8 d[128] __attribute__((aligned(4)))={1};if(r_write(a,1,d,128)!=128)return 2;return r_write(a,1,"X",1)==-1?0:2;')
        q=tx('write dest SAFE',q,expected=b'')
        q=tx('load',q,overflow,b'LOADED\n')
        q=tx('exec | cat > dest',q,expected=b'PIPE FULL\n')
        q=tx('status',q,expected=b'1\n')
        q=tx('cat dest',q,expected=b'SAFE\n')
        # A guest cannot unlink an active redirected stdin handle; truncate
        # via separate descriptor must not underflow the fd0 position.
        trunc=compile_body('u8 b[4];if(r_read(a,0,b,2)!=2)return 1;if(r_unlink(a,"src")!=-1)return 2;int f=r_open(a,"src",R_O_WRONLY|R_O_TRUNC);if(f<0)return 3;r_close(a,f);return r_read(a,0,b,4)!=0?4:0;')
        q=tx('load',q,trunc,b'LOADED\n')
        q=tx('exec < src',q,expected=b'')
        q=tx('status',q,expected=b'0\n')
        # A hardware fault while executing a pipeline after modifying a
        # persistent file must publish no checkpoint.
        bad=compile_body('a->write_file("dest","BROKEN");__asm__ volatile(".word 0xffffffff");return 0;')
        q=tx('load',q,bad,b'LOADED\n')
        with Session(FONT) as f:
            _,lit,ms,_,new=f.exchange('echo A | exec > dest',checkpoint=q)
            assert new is None and visible(lit)[0].startswith('FAULT'),(new,visible(lit))
            faults.append(dict(case='pipeline guest fault after write; no checkpoint',result=visible(lit)[0],render_ms=round(ms,3)))
        q=tx('cat dest',q,expected=b'SAFE\n')
    # Raw checkpoint made by shipped v0.6, no host migration or re-encoding.
    fixture=ROOT/'tests/fixtures'/'v06-session.bin'
    meta=json.loads(fixture.with_suffix('.json').read_text());old=fixture.read_bytes()
    assert sha(old)==meta['checkpoint_sha256']
    old=tx('cat old',old,expected=b'HELLO WORLD\n')
    old=tx('get x',old,expected=b'SEVEN\n')
    old=tx('exec old',old,expected=b'0 2 11\n')
    old=tx('cat old | wc',old,expected=b'0 2 11\n')
    assert sha(FONT.read_bytes())==before
    Path('pipe-results.json').write_text(json.dumps(dict(font_sha256=before,tests=tests,faults=faults,v06_fixture=meta),indent=2)+'\n')
    print('PASS',len(tests),'differential pipeline/stdio transactions;',len(faults),'fault rollback probes')
if __name__=='__main__':main()
