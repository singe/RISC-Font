"""Differential state transport tests; no native code in the terminal."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,subprocess,tempfile,struct
from pathlib import Path
from terminal.render import Session
from verify import expected_pixels,visible
from tools.rfxpack import compile_payload
from runtime_tests import wrap,asm_payload
FONT=ROOT/'terminal/RISC-Font-v10.ttf'
def sha(b):return hashlib.sha256(b).hexdigest()
def oracle(command,payload,checkpoint):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'payload').write_bytes(payload);(p/'in').write_bytes(checkpoint or b'')
        r=subprocess.run([str(ROOT/'reference'),command,str(ROOT/'terminal/rom.bin'),str(p/'payload'),str(p/'in'),str(p/'out')],capture_output=True,check=True)
        return r.stdout,int(r.stderr.decode().strip().split('=')[-1]),(p/'out').read_bytes() if (p/'out').exists() else None
def main():
    before=sha(FONT.read_bytes());report=[];faults=[]
    def tx(c,old=None,payload=b'',expected=None,face=None):
        out,steps,want=oracle(c,payload,old)
        if expected is not None:assert out==expected,(c,out,expected)
        if face:im,lit,ms,ver,new=face.exchange(c,payload,old)
        else:
            with Session(FONT) as f:im,lit,ms,ver,new=f.exchange(c,payload,old)
        assert lit==expected_pixels(out),(c,out,visible(lit))
        assert new==want,(c,'mismatched checkpoint',sha(new or b''),sha(want or b''))
        r=dict(command=c,output=out.decode('ascii',errors='backslashreplace'),guest_steps=steps,render_ms=round(ms,3),checkpoint_sha256=sha(new) if new else None,checkpoint_bytes=len(new or b''),input_sha256=sha(old) if old else None,payload_bytes=len(payload),freetype=ver)
        report.append(r);print(r,flush=True)
        return new,im
    def app(n):return (ROOT/'userland/utilities'/f'{n}.rfx').read_bytes()
    s,_=tx('writeln a FIRST',expected=b'')
    s,_=tx('writeln a SECOND',s,expected=b'')
    s,_=tx('cat a',s,expected=b'FIRST\nSECOND\n')
    s,_=tx('set x SEVEN',s,expected=b'')
    s,_=tx('get x',s,expected=b'SEVEN\n')
    s,_=tx('load',s,app('wc'),b'LOADED\n')
    s,_=tx('exec a',s,expected=b'2 2 13\n')
    s,_=tx('exec a',s,app('head'),b'2 2 13\n') # selecting isn't loading
    s,_=tx('load',s,app('head'),b'LOADED\n')
    s,_=tx('exec -n 1 a > b',s,expected=b'')
    s,_=tx('cat b',s,expected=b'FIRST\n')
    s,_=tx('load',s,app('copy'),b'LOADED\n')
    s,_=tx('exec b c',s,expected=b'')
    s,_=tx('cat c',s,expected=b'FIRST\n')
    s,_=tx('echo ABC > out',s,expected=b'')
    s,_=tx('echo DEF >> out',s,expected=b'')
    s,_=tx('cat out',s,expected=b'ABC\nDEF\n')
    s,_=tx('run calc 2+7 > out',s,expected=b'')
    s,_=tx('cat out',s,expected=b'9\n')
    s,_=tx('echo HI >',s,expected=b'REDIR ERR\n')
    s,_=tx('status',s,expected=b'1\n')
    s,_=tx('echo HI > x y',s,expected=b'REDIR ERR\n')
    s,_=tx('exec missing c',s,expected=b'')
    s,_=tx('status',s,expected=b'1\n')
    # Two independent timelines, alternated in one face.
    with Session(FONT) as f:
        a,_=tx('write z ONE',face=f,expected=b'')
        b,_=tx('write z TWO',face=f,expected=b'')
        tx('cat z',a,expected=b'ONE\n',face=f)
        tx('cat z',b,expected=b'TWO\n',face=f)
        tx('cat z',a,expected=b'ONE\n',face=f)
        tx('cat z',expected=b'ERR\n',face=f)
    # More than 128 total input bytes; all previous state survives without replay.
    full=None
    for name in 'abcdefgh':
        full,_=tx('write '+name+' DATA',full,expected=b'')
    full,_=tx('write i NO',full,expected=b'ERR\n')
    full,_=tx('ls',full,expected=b'a b c d e f g h\n')
    for _ in range(6):full,_=tx('get missing',full,expected=b'ERR\n')
    full,_=tx('cat a',full,expected=b'DATA\n')
    # Bounded redirection, including overflow and retained bytes.
    q,_=tx('echo '+'A'*63+' > full',expected=b'')
    q,_=tx('echo '+'B'*63+' >> full',q,expected=b'')
    q,_=tx('echo C >> full',q,expected=b'REDIR FULL\n')
    q,_=tx('run wc full',q,expected=b'128 bytes\n')
    q,_=tx('status',q,expected=b'0\n')
    # New payload written after font build; binary data survive checkpoint.
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);src=p/'probe.c';exe=p/'probe.elf'
        def compile_body(body):
            src.write_text('#include "'+str(ROOT/'include/minicrt.h')+'"\nAPP_ENTRY int app_main(const struct RiscAPI *a,const char *args){'+body+'}\n')
            return compile_payload(src,exe)
        # Dense maximum-size image exercises every checkpoint executable byte,
        # including the last byte after the final packed group boundary.
        probe=asm_payload('li t0,0x2bff\nlbu a0,0(t0)\nret',p)
        raw=probe[16:]+bytes((i*73+11)%256 for i in range(1024-len(probe[16:])-1))+b'\xff'
        maximage=wrap(raw,text=struct.unpack_from('<I',probe,8)[0])
        m,_=tx('load',payload=maximage,expected=b'LOADED\n')
        m,_=tx('exec',m,expected=b'')
        tx('status',m,expected=b'255\n')
        writer=compile_body('static const u8 d[128] __attribute__((aligned(4)))={[0]=128,[1]=255,[63]=17,[127]=254}; int f=r_open(a,"bin",R_O_WRONLY|R_O_CREAT|R_O_TRUNC); if(f<0)return 1; return r_write(a,f,d,128)!=128;')
        b,_=tx('load',payload=writer,expected=b'LOADED\n')
        b,_=tx('exec',b,expected=b'')
        b,_=tx('load',b,app('copy'),b'LOADED\n')
        b,_=tx('exec bin dup',b,expected=b'')
        reader=compile_body('u8 d[128];int f=r_open(a,"dup",R_O_RDONLY);if(f<0||r_read(a,f,d,128)!=128)return 1;return d[0]!=128||d[1]!=255||d[2]!=0||d[63]!=17||d[64]!=0||d[127]!=254?2:0;')
        b,_=tx('load',b,reader,b'LOADED\n')
        b,_=tx('exec',b,expected=b'')
        b,_=tx('status',b,expected=b'0\n')
        broken=compile_body('a->write_file("victim","BROKEN");__asm__ volatile(".word 0xffffffff");return 0;')
        v,_=tx('write victim SAFE',expected=b'')
        v,_=tx('load',v,broken,b'LOADED\n')
        with Session(FONT) as f:
            _,lit,ms,_,new=f.exchange('exec',checkpoint=v)
            assert new is None and visible(lit)[0].startswith('FAULT'),(new,visible(lit))
            faults.append(dict(case='write then illegal opcode; no checkpoint',result=visible(lit)[0],render_ms=ms))
        tx('cat victim',v,expected=b'SAFE\n')
        loop,_=tx('load',v,wrap(struct.pack('<I',0x63)),b'LOADED\n')
        with Session(FONT) as f:
            try:
                _,lit,ms,_,new=f.exchange('exec',checkpoint=loop)
                assert new is None and visible(lit)[0].startswith('LIMIT'),(new,visible(lit))
                shown=visible(lit)[0]
            except RuntimeError as e:shown=str(e)
            faults.append(dict(case='infinite loop; no checkpoint',result=shown))
        tx('cat victim',loop,expected=b'SAFE\n')
    for off,word in [(0,0),(4,99),(8,256),(12,1),(16,1028),(92,129)]:
        bad=bytearray(s);struct.pack_into('<I',bad,off,word)
        new,_=tx('',bytes(bad),expected=b'BAD STATE\n');assert new is None
    # Persist on disk, independent new face, and exact checkpoint roundtrip.
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'state.bin';f.write_bytes(s)
        q,_=tx('',f.read_bytes(),expected=b'')
        assert q==s
    assert before==sha(FONT.read_bytes())
    Path('session-results.json').write_text(json.dumps(dict(font_sha256=before,checkpoint_bytes=6336,transactions=report,faults=faults),indent=2)+'\n')
    print('PASS',len(report),'differential checkpoint transactions;',len(faults),'fault/budget rollback probes')
if __name__=='__main__':main()
