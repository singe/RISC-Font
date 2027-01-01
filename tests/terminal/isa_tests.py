"""Independent RV32I assembly conformance probes, compiled by Clang and run
through both the font and native C reference. Focused tests, not an official
full RISC-V architectural test suite.
"""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import os,random,subprocess,sys,tempfile,json
from pathlib import Path
from verify import trial,build,visible
from terminal.render import run
rng=random.Random(20261226)
def u(n):return n&0xffffffff
def s(n):return n-2**32 if n&0x80000000 else n
def li(r,n):return f'li {r}, {s(u(n))}'
class Test:
 def __init__(self,name):self.name=name;self.lines=['.section .text.start,"ax"','.globl _start','_start:','li t4,0x5c00'];self.labels=[];self.cases=[];self.blocks=[]
 def add(self,desc,asm,expected=None):
    k=len(self.cases);assert k<90
    self.cases.append(desc);block=[li('a2',33+k)]+asm
    if expected is not None:block += [li('t5',expected),'bne t2,t5,fail']
    self.lines += block;self.blocks.append(block)
 def finish(self):
    def printstr(txt):
      return [i for c in txt for i in [li('t0',ord(c)),'sb t0,0(t4)']]
    self.lines+=printstr('PASS')+['ebreak','fail:']+printstr('FAIL')+['sb a2,0(t4)','ebreak']+self.labels
    return '\n'.join(self.lines)+'\n'
def alu_cases():
 t=Test('arithmetic')
 vals=[(0xffffffff,1),(0x7fffffff,1),(0x80000000,1),(0,1),(0x1234ffff,0x98760001),(0xffffffff,0xffffffff)]
 for name,op in [('add',lambda a,b:u(a+b)),('sub',lambda a,b:u(a-b)),('slt',lambda a,b:int(s(a)<s(b))),('sltu',lambda a,b:int(a<b))]:
   for a,b in vals:t.add(f'{name} {a:08x} {b:08x}',[li('t0',a),li('t1',b),f'{name} t2,t0,t1'],op(a,b))
 for a,n in [(0,2047),(0,-2048),(0x7fffffff,1),(0x80000000,-1),(0xffffffff,1)]:
   for name,op in [('addi',lambda a,b:u(a+b)),('slti',lambda a,b:int(s(a)<b)),('sltiu',lambda a,b:int(a<u(b)))]:
    t.add(f'{name} {a:08x} {n}',[li('t0',a),f'{name} t2,t0,{n}'],op(a,n))
 return t
def bit_cases():
 t=Test('bitwise')
 pairs=[(0x12345678,0x89abcdef),(0xffffffff,0x0f0f0f0f),(0x80000000,0x7fffffff),(0,0xffffffff)]
 pairs += [(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(4)]
 for name,op in [('and',lambda a,b:a&b),('or',lambda a,b:a|b),('xor',lambda a,b:a^b)]:
   for a,b in pairs:
    t.add(f'{name} {a:08x} {b:08x}',[li('t0',a),li('t1',b),f'{name} t2,t0,t1'],op(a,b))
   for a,b in [(0x12345678,-2048),(0x98765432,2047),(0xffffffff,-1)]:
    t.add(f'{name}i {a:08x} {b}',[li('t0',a),f'{name}i t2,t0,{b}'],op(a,u(b)))
 return t
def shifts():
 t=Test('shifts')
 for name,op in [('sll',lambda a,b:u(a<<b)),('srl',lambda a,b:a>>b),('sra',lambda a,b:u(s(a)>>b))]:
   for a in [0x80000001,0x7fffffff,0xa5a55a5a]:
    for b in [0,1,15,16,31]:
     t.add(f'{name} {a:08x} {b}',[li('t0',a),li('t1',b),f'{name} t2,t0,t1'],op(a,b))
   for b in [0,1,16,31]:
    a=0x87654321;t.add(f'{name}i {b}',[li('t0',a),f'{name}i t2,t0,{b}'],op(a,b))
   a=0x81234567;b=63;t.add(f'{name} count mask',[li('t0',a),li('t1',b),f'{name} t2,t0,t1'],op(a,b&31))
 return t
def mem_cases():
 t=Test('memory')
 t.add('SW+LW roundtrip',['li t0,0x2c00',li('t1',0x80ff7f01),'sw t1,0(t0)','lw t2,0(t0)'],0x80ff7f01)
 for name,idx,val in [('lb',0,1),('lb',1,127),('lb',2,-1),('lb',3,-128),('lbu',2,255),('lbu',3,128),('lh',0,0x7f01),('lh',2,0xffff80ff),('lhu',2,0x80ff)]:
   t.add(f'{name} {idx}',['li t0,0x2c00',f'{name} t2,{idx}(t0)'],val)
 t.add('SB narrow store',['li t0,0x2c00',li('t1',0x12345678),'sb t1,1(t0)','lw t2,0(t0)'],0x80ff7801)
 t.add('SH narrow store',['li t0,0x2c00',li('t1',0xabcd1234),'sh t1,2(t0)','lw t2,0(t0)'],0x12347801)
 t.add('zeroed high RAM',['li t0,0x4ffc','lw t2,0(t0)'],0)
 return t
def control():
 t=Test('control')
 for n,cmp in [('beq',lambda a,b:a==b),('bne',lambda a,b:a!=b),('blt',lambda a,b:s(a)<s(b)),('bge',lambda a,b:s(a)>=s(b)),('bltu',lambda a,b:a<b),('bgeu',lambda a,b:a>=b)]:
   for a,b in [(0xffffffff,1),(1,0xffffffff),(0,0)]:
    k=len(t.cases);target=f'take{k}';end=f'end{k}'
    t.add(f'{n} {a:08x} {b:08x}',[li('t0',a),li('t1',b),f'{n} t0,t1,{target}','li t2,0',f'j {end}',target+':','li t2,1',end+':'],int(cmp(a,b)))
 t.add('JAL/JALR return',['jal ra,subroutine'],42);t.labels+=['subroutine:','li t2,42','jalr x0,0(ra)']
 t.add('AUIPC address',['anchor:','auipc t2,0','la t5,anchor','bne t2,t5,fail'])
 t.add('LUI high word',['lui t2,0xabcde'],0xabcde000)
 t.add('FENCE',['li t2,42','fence rw,rw'],42)
 t.add('x0 immutable',['addi x0,x0,1','addi t2,x0,0'],0)
 return t
if __name__=='__main__':
 results=[]
 cc=os.environ.get('RV_CLANG','clang');ld=os.environ.get('RV_LLD','ld.lld')
 for t in [alu_cases(),bit_cases(),shifts(),mem_cases(),control()]:
    d=Path(tempfile.mkdtemp(prefix='risc-isa-'))
    asm=d/'probe.S';asm.write_text(t.finish())
    subprocess.run([cc,'--target=riscv32-unknown-elf','-march=rv32i','-mabi=ilp32','-c',str(asm),'-o',str(d/'probe.o')],check=True)
    subprocess.run([ld,'--no-relax','-T','kernel/link.ld','--oformat=binary','-o',str(d/'probe.bin'),str(d/'probe.o')],check=True)
    b=d/'probe.bin';f=d/'probe.ttf';build(b,b.stat().st_size,3072,f)
    try:
        r=trial('',font=f,guest=b,expected=b'PASS')
    except Exception:
        _,lit,_,_=run('',font=f);o=visible(lit)[0];print('Font probe result',t.name,o)
        if o.startswith('FAIL') and len(o)>4:
            i=ord(o[4])-33;print('Potential failing case',i,t.cases[i] if i<len(t.cases) else 'unknown')
        raise
    r.update(group=t.name,cases=len(t.cases),binary_bytes=b.stat().st_size)
    print(r);results.append(r)
 Path('isa-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('PASS',sum(r['cases'] for r in results),'independent architectural checks across',len(results),'guest programs')
