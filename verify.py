"""Compare the actual font-rendered pixels with mini-rv32ima native reference output."""
import json, subprocess, sys, tempfile, struct, statistics
from pathlib import Path
from bits import rows
from render import run
ROOT=Path(__file__).resolve().parent
def expected_pixels(out):
    return [bool(r & (1<<(4-col))) for c in out.ljust(8,b'\0') for r in rows(c) for col in range(5)]
def native(c, guest='guest.bin'):
    p=subprocess.run([str(ROOT/'reference'),c,str(guest)],capture_output=True,check=True)
    return p.stdout,int(p.stderr.decode().strip().split('=')[-1])
def trial(command,font='RISC-Font-PoC.ttf',guest='guest.bin'):
    expected,steps=native(command,guest)
    im,lit,ms,ft=run(command,font=font)
    assert lit==expected_pixels(expected),(command,expected,lit)
    return dict(command=command,reference=expected.decode(),guest_steps=steps,render_ms=round(ms,3),freetype=ft)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--llvm',action='store_true',help='also compile and test independent LLVM guest')
    args=parser.parse_args()
    subprocess.run(['gcc','-O2','-Wall','reference.c','-o','reference'],check=True)
    subprocess.run([sys.executable,'build_font.py'],check=True)
    inputs=[f'sum {i}' for i in range(10)]+['echo HI','echo Z','echo ABC','echo ','bad','sum x','sum 10','sum 5x','']
    report=[trial(x) for x in inputs]
    for r in report:print(r)
    # A replacement guest using identical CPU and output device but new machine code.
    # x20=768; x10=ASCII; SB x10,0(x20); EBREAK. No font emulator changes.
    with tempfile.TemporaryDirectory() as t:
        p=Path(t); w=[(768<<20)|(20<<7)|0x13]
        for c in b'RV32I':
            w += [(c<<20)|(10<<7)|0x13,(10<<20)|(20<<15)|0x23]
        w += [0x00100073]
        (p/'alt.bin').write_bytes(struct.pack('<%dI'%len(w),*w))
        subprocess.run([sys.executable,'build_font.py','--guest-bin',str(p/'alt.bin'),'--output',str(p/'alt.ttf')],check=True)
        alternate=trial('sum 7',p/'alt.ttf',p/'alt.bin')
        print('Replacement guest:',alternate)
        # Infinite valid branch instruction; no external I/O. Budget must terminate.
        (p/'loop.bin').write_bytes(struct.pack('<I',0x00000063))
        subprocess.run([sys.executable,'build_font.py','--guest-bin',str(p/'loop.bin'),'--output',str(p/'loop.ttf')],check=True)
        _,lit,loop_ms,_=run('sum 7',font=p/'loop.ttf')
        assert lit==expected_pixels(b'TRAP'), 'budget termination did not render TRAP'
        print('Infinite loop bounded: TRAP',loop_ms)
    # If hinting is disabled, the entire geometric framebuffer is visible; the
    # output cannot be inferred from its original outline.
    _,raw,_,_=run('sum 7',hint=False)
    assert len(raw)==280 and all(raw)
    # Endpoint repeats with fresh faces check deterministic input replay.
    repeats=[trial('sum 9')['render_ms'] for _ in range(30)]
    results=dict(tests=report,replacement_guest=alternate,budget_test='TRAP',budget_ms=round(loop_ms,3),unhinted_pixels=sum(raw),median_render_ms=round(statistics.median(repeats),3),max_render_ms=max(repeats))
    if args.llvm:
        subprocess.run([sys.executable,'llvm_guest.py'],check=True)
        subprocess.run([sys.executable,'build_font.py','--guest-bin','llvm-guest.bin','--output','llvm-guest.ttf'],check=True)
        results['llvm_compiled_guest']=[trial(c,'llvm-guest.ttf','llvm-guest.bin') for c in ['12','45','03']]
        for r in results['llvm_compiled_guest']:print('LLVM guest:',r)
    Path('results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('PASS',len(report),'command tests; replacement guest; bounded loop; unhinted control; 30 repeat tests')
