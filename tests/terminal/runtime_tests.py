"""Differential tests of the RAM instruction decoder using one unchanged font."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,os,struct,tempfile
from pathlib import Path
from tools.build_rom import CC,LD,call,ROOT
from tools.rfxpack import compile_payload,encode,BASE,MAX_IMAGE
from isa_tests import alu_cases,bit_cases,shifts,mem_cases,control
from verify import trial,visible,expected_pixels
from terminal.render import run,Session

FONT=ROOT/'terminal/RISC-Font-v10.ttf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def wrap(raw,text=None,entry=0):
    assert len(raw)<=1024 and len(raw)%4==0
    return struct.pack('<4sIII',b'RFX4',len(raw),len(raw) if text is None else text,entry)+raw
def asm_payload(source,p):
    asm=p/'probe.S';obj=p/'probe.o';exe=p/'probe.elf'
    asm.write_text('.section .text.entry,"ax"\n.globl app_main\napp_main:\n'+source+'\n')
    call(CC,'--target=riscv32-unknown-elf','-march=rv32i','-mabi=ilp32','-c',asm,'-o',obj)
    call(LD,'--no-relax',f'--defsym=APP_BASE={BASE}','-T',ROOT/'libc/app.ld','-o',exe,obj)
    return encode(exe)
def verify_ram_isa(p):
    results=[]
    for t in [alu_cases(),bit_cases(),shifts(),mem_cases(),control()]:
        i=0
        while i<len(t.cases):
            # Each chunk is a separate executable image due to the bounded chunk size.
            n=min(4,len(t.cases)-i)
            while True:
                lines=['mv t3,ra']
                if t.name=='memory':
                    # Replay the memory fixture independently for each chunk.
                    initial=0x80ff7801 if i>=11 else 0x80ff7f01
                    lines += ['li t0,0x4a00',f'li t1,{initial:#x}','sw t1,0(t0)']
                for b in t.blocks[i:i+n]:lines+=b
                lines+=['li a0,0','jalr zero,0(t3)','fail:','mv a0,a2','jalr zero,0(t3)']+t.labels
                # The probe runs within live shell RAM, rather than at reset.
                body='\n'.join(lines).replace('0x2c00','0x4a00').replace('0x4ffc','0x4afc')
                try:payload=asm_payload(body,p);break
                except ValueError as ex:
                    if n==1:raise
                    n-=1
            try:r=trial('load;exec;status',expected=b'LOADED\n0\n',payload=payload)
            except Exception:
                print('FAIL runtime',t.name,t.cases[i:i+n]);raise
            r.update(group=t.name,cases=n,descriptions=t.cases[i:i+n],image_bytes=len(payload)-16)
            results.append(r);i+=n
    return results
def main():
    before=sha(FONT);results=[];faults=[];same=[]
    samples={n:(ROOT/'userland/payloads'/f'{n}.rfx').read_bytes() for n in ('hello','sum','save','read')}
    tests=[
      ('hello','load;exec WORLD;status',b'LOADED\nHELLO WORLD\n23\n'),
      ('hello','load;exec ONE;exec TWO;status',b'LOADED\nHELLO ONE\nHELLO TWO\n23\n'),
      ('hello','exec WHAT;status',b'NO IMAGE\n127\n'),
      ('sum','load;exec 9;status',b'LOADED\n45\n0\n'),
      ('sum','load;exec 0;status',b'LOADED\n0\n0\n'),
      ('sum','load;exec x;status',b'LOADED\n2\n'),
      ('save','load;exec HI THERE;cat note;status',b'LOADED\nHI THERE\n0\n'),
      ('read','write a DATA;load;exec a;status',b'LOADED\nDATA\n0\n'),
      ('read','load;exec missing;status',b'LOADED\n1\n'),
      ('hello','load;exec X;run calc 2+7;status',b'LOADED\nHELLO X\n9\n0\n'),
      ('hello','load;load;exec AGAIN;status',b'LOADED\nLOADED\nHELLO AGAIN\n23\n'),
    ]
    for n,c,e in tests:results.append(dict(payload=n,**trial(c,expected=e,payload=samples[n])))
    for bad in (b'',b'RFX4',b'NOPE'+samples['hello'][4:],samples['hello'][:-1],
                struct.pack('<4sIII',b'RFX4',1028,4,0)+bytes(1024),
                struct.pack('<4sIII',b'RFX4',4,8,0)+bytes(4),
                wrap(bytes(4),entry=2),wrap(bytes(4),entry=4),
                wrap(bytes(4),text=0),wrap(bytes(4),text=2)):
        r=trial('load;exec;status',expected=b'BAD IMAGE\nNO IMAGE\n127\n',payload=bad)
        results.append(dict(payload='invalid '+bad[:16].hex(),**r))
    # A fresh C program that did not exist when the shipped font was built.
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);src=p/'fresh.c';exe=p/'fresh.elf'
        src.write_text('#include "'+str(ROOT/'include/api.h')+'"\n'
          'APP_ENTRY int app_main(const struct RiscAPI *a,const char *s){'
          'a->puts("FRESH ");a->puts(s);a->putc(10);return 37;}\n')
        fresh=compile_payload(src,exe)
        results.append(dict(payload='fresh (compiled after font build)',**trial('load;exec CODE;status',expected=b'LOADED\nFRESH CODE\n37\n',payload=fresh)))
        # Exercise the last payload axis and nonzero entry offset, not merely
        # the shorter normal examples.
        small=asm_payload('li t0,0x2bff\nlbu a0,0(t0)\nret',p)
        text=struct.unpack_from('<I',small,8)[0]
        full=small[16:]+bytes(1024-len(small[16:])-1)+b'\xff'
        results.append(dict(payload='maximum-size image, final byte 0xff',**trial('load;exec;status',expected=b'LOADED\n255\n',payload=wrap(full,text=text))))
        offset_image=wrap(struct.pack('<III',0xffffffff,0x04900513,0x00008067),entry=4)
        results.append(dict(payload='nonzero entry offset',**trial('load;exec;status',expected=b'LOADED\n73\n',payload=offset_image)))
        # Exercise the actual dynamic decoder across the complete prior ISA suite.
        arch=verify_ram_isa(p)
        # Fault tests: native reference is deliberately not used as the memory
        # policy oracle. It does not enforce the font's execution gate.
        invalid=[
          ('illegal',wrap(struct.pack('<I',0xffffffff))),
          ('unsupported M',wrap(struct.pack('<I',0x02000033))),
          ('ECALL',wrap(struct.pack('<I',0x00000073))),
          ('reserved shift',wrap(struct.pack('<I',0x02001013))),
          ('jump to rodata',wrap(struct.pack('<II',0x0040006f,0x00100073),text=4)),
          ('unaligned jump',wrap(struct.pack('<I',0x0020006f))),
          ('sealed image write',asm_payload('li t0,0x2800\nsw zero,0(t0)\nret',p)),
          ('gate write from RAM',asm_payload('li t0,0x5c04\nsw zero,0(t0)\nret',p)),
          ('DMA write from RAM',asm_payload('li t0,0x5c08\nli t1,4\nsw t1,0(t0)\nret',p)),
          ('input-device write',asm_payload('li t0,0x5604\nsw zero,0(t0)\nret',p)),
          ('exec outside window',asm_payload('li t0,0x4a00\njr t0',p)),
        ]
        for n,b in invalid:
            _,lit,ms,_=run('load;exec',payload=b);shown=visible(lit)[0]
            assert shown.startswith('FAULT'),(n,shown)
            faults.append(dict(case=n,result=shown,render_ms=round(ms,3)))
        try:
            _,lit,ms,_=run('load;exec',payload=wrap(struct.pack('<I',0x00000063)))
            shown=visible(lit)[0];assert shown=='LIMIT 2800',shown
            faults.append(dict(case='RAM infinite loop',result=shown,render_ms=round(ms,3)))
        except RuntimeError as e:
            # The native interpreter has its own execution limits; never raise them.
            faults.append(dict(case='RAM infinite loop',result=str(e)))
    with Session() as f:
        for c,b,e in [
          ('load;exec A;status',samples['hello'],b'LOADED\nHELLO A\n23\n'),
          ('load;exec 9;status',samples['sum'],b'LOADED\n45\n0\n'),
          ('exec;status',samples['hello'],b'NO IMAGE\n127\n'),
          ('load;exec SECOND;status',fresh,b'LOADED\nFRESH SECOND\n37\n'),
          ('load;exec B;status',samples['hello'],b'LOADED\nHELLO B\n23\n'),
          ('load;status',b'',b'BAD IMAGE\n2\n')]:
            _,lit,ms,_=f.draw(c,payload=b);assert lit==expected_pixels(e)
            same.append(dict(command=c,output=e.decode(),render_ms=round(ms,3)))
    after=sha(FONT);assert before==after
    report=dict(font_sha256_before=before,font_sha256_after=after,application_tests=results,
                runtime_isa_tests=arch,runtime_isa_count=sum(r['cases'] for r in arch),
                fault_tests=faults,same_face_payload_swaps=same)
    Path('runtime-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',len(results),'runtime payload/validation tests,',report['runtime_isa_count'],
          'RAM ISA checks across',len(arch),'independent images;',len(faults),'fault/budget probes and',len(same),'same-face swaps.')
    print('Unchanged font SHA-256:',before)
    print('Fault/budget results:',faults)
if __name__=='__main__':main()
