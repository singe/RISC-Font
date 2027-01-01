"""Verify stock FreeType's rendered pixel geometry against native mini-rv32ima."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import json, subprocess, sys, tempfile, struct, statistics, os, shutil
from pathlib import Path
from font.bits import rows,PAT
from terminal.render import run,Session
COLS,ROWS=32,4
def screen_bytes(out):
    cursor=0; screen=bytearray(COLS*ROWS)
    for c in out:
        if c==10:cursor=(cursor//COLS+1)*COLS
        elif cursor<len(screen):screen[cursor]=c;cursor+=1
    return screen
def expected_pixels(out):
    return [bool(r&(1<<(4-col))) for c in screen_bytes(out) for r in rows(c if c<128 else ord('?')) for col in range(5)]
def visible(lit):
    inv={tuple(bool(r&(1<<(4-k))) for r in rows(i) for k in range(5)):chr(i).upper() for i in map(ord,PAT)}
    return [''.join(inv.get(tuple(lit[(row*COLS+x)*35:(row*COLS+x+1)*35]),'?') for x in range(COLS)).rstrip() for row in range(ROWS)]
def native(c,guest=ROOT/'terminal/rom.bin',payload=b''):
    with tempfile.NamedTemporaryFile() as f:
        f.write(payload);f.flush()
        p=subprocess.run([str(ROOT/'reference'),c,str(guest),f.name],capture_output=True,check=True)
    return p.stdout,int(p.stderr.decode().strip().split('=')[-1])
def trial(command,font=ROOT/'terminal/RISC-Font-v10.ttf',guest=ROOT/'terminal/rom.bin',expected=None,payload=b''):
    out,steps=native(command,guest,payload)
    if expected is not None:assert out==expected,(command,out,expected)
    im,lit,ms,ft=run(command,font=font,payload=payload)
    assert lit==expected_pixels(out),(command,out,visible(lit))
    return dict(command=command,reference=out.decode(),guest_steps=steps,render_ms=round(ms,3),freetype=ft)
cases=[
('',b''),('echo HI',b'HI\n'),('echo Hello World!',b'Hello World!\n'),
('echo ABC;echo DEF',b'ABC\nDEF\n'),('echo ONE\necho TWO',b'ONE\nTWO\n'),
*[(f'sum {n}',f'{n*(n+1)//2}\n'.encode()) for n in range(10)],
('sum 10',b'ERR\n'),('sum x',b'ERR\n'),
('set x 7;get x;write a HI;cat a',b'7\nHI\n'),
('set x abc;set y xyz;get x;get y',b'abc\nxyz\n'),
('set x A;set x B;get x',b'B\n'),('set x A;get x;get y',b'A\nERR\n'),
('get x',b'ERR\n'),
('write a HELLO;write b WORLD;ls;cat a;cat b',b'a b\nHELLO\nWORLD\n'),
('write a.txt DATA;ls;cat a.txt',b'a.txt\nDATA\n'),
('write a HI;rm a;cat a',b'ERR\n'),
('write a HI;write a NEW;cat a',b'NEW\n'),
('write a HI;rm a;write b BYE;ls;cat b',b'b\nBYE\n'),
('cat missing',b'ERR\n'),('bogus',b'ERR\n'),
('help',b'ECHO SUM SET GET WRITE CAT LS RM\nPROGRAMS RUN LOAD UNLOAD EXEC\nWRITELN WC HEAD GREP < > >> |\nBATCH SOURCE TRUE FALSE && ||\n'),
('echo '+'A'*59,b'A'*59+b'\n'),
('echo '+'A'*123,b'A'*123+b'\n'),
('writeln a FIRST;writeln a SECOND;cat a',b'FIRST\nSECOND\n'),
('write a A;write b B;write c C;write d D;ls',b'a b c d\n'),
('set toolongname YES;get x',b'ERR\nERR\n'),
('write a '+('Q'*24),b''),
('programs',b'fib wc calc cp\n'),
('run fib 8',b'0 1 1 2 3 5 8 13\n'),
('run fib 15',b'0 1 1 2 3 5 8 13 21 34 55 89 144 233 377\n'),
('run fib 0;status',b'ERR\n2\n'),
('run calc 4+5',b'9\n'),
('run calc 99+99;status',b'198\n0\n'),
('run calc 2 - 7;status',b'-5\n0\n'),
('run calc nope;status',b'ERR\n2\n'),
('write a HELLO;run wc a;echo AFTER',b'5 bytes\nAFTER\n'),
('run wc missing;status',b'ERR\n1\n'),
('run missing;status',b'NO APP\n127\n'),
('run;status',b'NO APP\n127\n'),
('load;status',b'BAD IMAGE\n2\n'),
('exec;status',b'NO IMAGE\n127\n'),
('run fib 3;echo BACK;run calc 2+3;status',b'0 1 1\nBACK\n5\n0\n'),
('write a HI;run cp a b;cat b;ls;status',b'HI\na b\n0\n'),
('run cp a b;status',b'ERR\n1\n'),
('write a HI;run cp a b c;ls;status',b'ERR\na\n0\n'),
('write a HI;run cp a toolongname;ls;status',b'ERR\na\n0\n'),
('write a HI;write b BYE;run cp a b;cat b',b'HI\n'),
('write a HI;write b BYE;run cp a c;status',b'0\n'),
('write a HELLO;run cp a b;rm a;run wc b',b'5 bytes\n'),
]
def build(guest,text_size,budget,font):
    subprocess.run([sys.executable,'font/build_font.py','--guest',str(guest),'--text-size',str(text_size),'--budget',str(budget),'--output',str(font)],check=True,stdout=subprocess.DEVNULL)
def benchmark():
    stats=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);b=p/'loop.bin';b.write_bytes(struct.pack('<I',0x00000063)) # BEQ x0,x0,0
        for budget in [128,512,1024,2048,3072,3584,3840,4096,8192]:
            f=p/'loop.ttf';build(b,4,budget,f)
            try:
                times=[]
                for _ in range(5):
                    _,lit,ms,_=run('',font=f)
                    shown=visible(lit)[0]
                    assert shown=='LIMIT 0000',shown
                    times.append(ms)
                stats.append(dict(budget=budget,median_ms=round(statistics.median(times),3),min_ms=round(min(times),3),max_ms=round(max(times),3),result='bounded LIMIT'))
            except RuntimeError as e:stats.append(dict(budget=budget,result=str(e)))
        # Illegal opcode and a branch to before ROM must trap rather than execute.
        for name,word in [('illegal',0xffffffff),('negative_pc',0xffdff06f),('nonexec_gap',0x0040006f)]:
            b.write_bytes(struct.pack('<I',word));f=p/'bad.ttf';build(b,4,128,f)
            _,lit,_,_=run('',font=f)
            assert visible(lit)[0].startswith('FAULT'),(name,visible(lit))
    return stats
if __name__=='__main__':
    if '--existing-font' not in sys.argv:
        subprocess.run([os.getenv('HOST_CC','gcc'),'-O2','-Wall','tests/terminal/reference.c','-o','reference'],check=True)
        subprocess.run([sys.executable,'font/build_font.py'],check=True)
    else:
        assert Path('reference').is_file() and (ROOT/'terminal/RISC-Font-v10.ttf').is_file()
    report=[]
    for c,expected in cases:
        try:
            r=trial(c,expected=expected);report.append(r);print(r)
        except (AssertionError,RuntimeError) as e:
            print('FAIL',str(e));raise
    _,raw,_,_=run('echo HI',hint=False);assert len(raw)==4480 and not any(raw)
    repeats=[trial('write a HI;cat a')['render_ms'] for _ in range(20)]
    limits=benchmark()
    same_face=[]
    with Session() as f:
        for c,out in [('write a HI;cat a',b'HI\n'),('cat a',b'ERR\n'),('write a HI;cat a',b'HI\n'),('set x 8;get x',b'8\n'),('get x',b'ERR\n'),('set x 8;get x',b'8\n'),('set x 8;get x',b'8\n'),('run calc bad;status',b'ERR\n2\n'),('status',b'0\n'),('run calc 1+2',b'3\n')]:
            _,lit,ms,_=f.draw(c);assert lit==expected_pixels(out),(c,visible(lit))
            same_face.append(dict(command=c,expected=out.decode(),render_ms=round(ms,3)))

    result=dict(shell_tests=report,unhinted_pixels=sum(raw),repeat_count=len(repeats),
                median_repeat_ms=round(statistics.median(repeats),3),max_repeat_ms=max(repeats),
                budgets=limits,same_face_replay=same_face)
    print('Budget tests:',limits)
    Path('results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',len(report),'commands, 20 repeats, unhinted control, budget and fault probes')
