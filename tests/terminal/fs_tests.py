"""External utilities and guest-only filesystem ABI tests."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,tempfile
from pathlib import Path
from tools.rfxpack import compile_payload
from verify import trial,native,visible,expected_pixels
from terminal.render import run,Session
from session_tests import oracle
FONT=ROOT/'terminal/RISC-Font-v10.ttf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(name,command,expected,payload):
    try:r=trial(command,expected=expected,payload=payload)
    except RuntimeError as e:
        # Long combined v0.5-style transcripts can exceed the native cap.
        # Test the identical commands at separate v0.7 checkpoint boundaries;
        # keep the stateless regression visible in the report.
        if str(e)!='FreeType error 0x8b':raise
        state=None;out=b'';steps=0;timings=[]
        for cmd in command.split(';'):
            expected_out,n,want=oracle(cmd,payload,state)
            with Session(FONT) as f:_,lit,ms,ver,new=f.exchange(cmd,payload,state)
            assert lit==expected_pixels(expected_out),(name,cmd,visible(lit),expected_out)
            assert new==want,(name,cmd,'checkpoint mismatch')
            out+=expected_out;steps+=n;timings.append(ms);state=new
        assert out==expected,(name,out,expected)
        r=dict(command=command,reference=out.decode(),guest_steps=steps,render_ms=round(sum(timings),3),freetype=ver,stateless_result=str(e),mode='separate checkpoint transactions',transaction_count=len(timings))
    r.update(case=name,image_bytes=len(payload)-16);print(r);return r
def main():
    before=sha(FONT);report=[]
    cases=[
      ('wc','writeln a ONE TWO;load;exec a',b'LOADED\n1 2 8\n'),
      ('head','writeln a FIRST;writeln a SECOND;load;exec -n 1 a',b'LOADED\nFIRST\n'),
      ('stat','write a HELLO;load;exec a;status',b'LOADED\n5\n0\n'),
      ('copy','write a HELLO;load;exec a b;cat b;status',b'LOADED\nHELLO\n0\n'),
      ('wc','load;exec missing;status',b'LOADED\n1\n'),
      ('head','load;exec -n X a;status',b'LOADED\n2\n'),
      ('head','write a ABC;load;exec -n 0 a;status',b'LOADED\n0\n'),
      ('stat','load;exec;status',b'LOADED\n2\n'),
      ('crtcheck','load;exec 123 test;status',b'LOADED\ntest\n0\n'),
      ('crtcheck','load;exec 65536 test;status',b'LOADED\n2\n'),
    ]
    for n,c,e in cases:report.append(verify(n,c,e,(ROOT/'userland/utilities'/f'{n}.rfx').read_bytes()))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        probes={
          'binary roundtrip and EOF':r'''
            static const u8 data[]={0,255,128,65,0,3,0,127};u8 b[8];
            int f=r_open(a,"bin",R_O_RDWR|R_O_CREAT|R_O_TRUNC);if(f<0)return 1;
            if(r_write(a,f,data,8)!=8||r_size(a,f)!=8)return 2;
            if(r_seek(a,f,-1,R_SEEK_END)!=7||r_read(a,f,b,1)!=1||b[0]!=127)return 3;
            if(r_read(a,f,b,1)!=0||r_seek(a,f,0,R_SEEK_SET)!=0||r_read(a,f,b,8)!=8)return 4;
            for(u32 i=0;i<8;i++)if(b[i]!=data[i])return 5;
            return r_close(a,f)!=0?6:0;
          ''',
          'full 128-byte binary file':r'''
            static const u8 data[128] __attribute__((aligned(4)))={[0]=128,[127]=255};
            int f=r_open(a,"full",R_O_RDWR|R_O_CREAT|R_O_TRUNC);if(f<0)return 1;
            if(r_write(a,f,data,128)!=128||r_size(a,f)!=128)return 2;
            if(r_write(a,f,data,1)!=-1)return 3;
            if(r_seek(a,f,-1,R_SEEK_END)!=127)return 4;
            u8 x=0;if(r_read(a,f,&x,1)!=1||x!=255)return 5;
            return r_close(a,f)!=0?6:0;
          ''',
          'eight files and ninth rejection':r'''
            char name[2]={'a',0};for(;name[0]<='h';name[0]++)if(a->write_file(name,"X"))return 1;
            if(a->write_file("i","Y")!=-1)return 2;
            return 0;
          ''',
          'four descriptors, reuse and exhaustion':r'''
            int f[4];for(int i=0;i<4;i++){f[i]=r_open(a,"fd",R_O_RDWR|R_O_CREAT);if(f[i]!=3+i)return 1;}
            if(r_open(a,"fd",R_O_RDONLY)!=-1)return 2;
            if(r_close(a,f[2])||r_open(a,"fd",R_O_RDONLY)!=f[2])return 3;
            return 0;
          ''',
          'access modes and invalid seek':r'''
            u8 b=0;int f=r_open(a,"x",R_O_WRONLY|R_O_CREAT|R_O_TRUNC);if(f<0)return 1;
            if(r_read(a,f,&b,1)!=-1||r_seek(a,f,1,R_SEEK_SET)!=-1)return 2;
            if(r_close(a,f))return 3;
            f=r_open(a,"x",R_O_RDONLY);if(f<0||r_write(a,f,&b,1)!=-1)return 4;
            return r_close(a,f)!=0?5:0;
          ''',
          'unlink and open-handle rejection':r'''
            int f=r_open(a,"x",R_O_WRONLY|R_O_CREAT);if(f<0)return 1;
            if(r_unlink(a,"x")!=-1||r_close(a,f)||r_unlink(a,"x"))return 2;
            if(r_open(a,"x",R_O_RDONLY)!=-1||r_close(a,f)!=-1)return 3;
            return 0;
          ''',
          'descriptors closed at application return':r'''
            return r_open(a,"x",R_O_WRONLY|R_O_CREAT);
          ''',
        }
        for name,body in probes.items():
            src=p/'probe.c';exe=p/'probe.elf'
            src.write_text('#include "'+str(ROOT/'include/minicrt.h')+'"\nAPP_ENTRY int app_main(const struct RiscAPI *a,const char *args){'+body+'}\n')
            b=compile_payload(src,exe)
            c='load;exec;status'
            expected=b'LOADED\n0\n'
            if name=='eight files and ninth rejection':c='load;exec;ls;status';expected=b'LOADED\na b c d e f g h\n0\n'
            if name=='descriptors closed at application return':c='load;exec;exec;status';expected=b'LOADED\n3\n'
            report.append(verify(name,c,expected,b))
    after=sha(FONT);assert before==after
    report_data=dict(font_sha256_before=before,font_sha256_after=after,tests=report)
    Path('fs-results.json').write_text(json.dumps(report_data,indent=2)+'\n')
    print('PASS',len(report),'runtime C utility/filesystem tests with untouched font')
if __name__=='__main__':main()
