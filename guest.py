"""Tiny assembler for genuine RV32I encodings used by the proof of concept."""
from pathlib import Path
import struct

def assemble():
    ops=[]; labels={}
    def label(s): labels[s]=len(ops)*4
    def op(s,*a): ops.append((s,a))
    def li(r,n): op('addi',r,0,n)
    def emit(n): li(10,n); op('sb',10,20,0)
    def emit_text(s):
        for c in s: emit(ord(c))
    def jump(l): op('beq',0,0,l)
    # Input is an ASCII line at address 512, output device at 768.
    li(21,512); li(20,768)
    # Real command parser, accepts 'sum N' or 'echo X'.
    op('lbu',1,21,0); li(2,ord('s')); op('beq',1,2,'sum')
    li(2,ord('e')); op('beq',1,2,'echo')
    jump('error')
    label('sum')
    for i,c in enumerate('um ',1):
        op('lbu',1,21,i); li(2,ord(c)); op('bne',1,2,'error')
    op('lbu',3,21,4); op('addi',3,3,-48)
    op('blt',3,0,'error'); li(4,10); op('bge',3,4,'error')
    op('lbu',1,21,5); op('bne',1,0,'error') # no trailing input
    # sum 1..n
    li(5,0); li(6,1)
    label('loop'); op('bge',6,3,'last')
    op('add',5,5,6); op('addi',6,6,1); jump('loop')
    label('last'); op('beq',3,0,'result'); op('add',5,5,3)
    label('result')
    emit_text('SUM=')
    li(7,0)
    label('decimal'); op('blt',5,4,'decimal_done')
    op('sub',5,5,4); op('addi',7,7,1); jump('decimal')
    label('decimal_done'); op('beq',7,0,'ones')
    op('addi',10,7,48); op('sb',10,20,0)
    label('ones'); op('addi',10,5,48); op('sb',10,20,0); op('ebreak')
    label('echo')
    for i,c in enumerate('cho ',1):
        op('lbu',1,21,i); li(2,ord(c)); op('bne',1,2,'error')
    # Copy bytes until NUL; input bounded independently by font runtime.
    op('addi',21,21,5)
    label('echo_loop'); op('lbu',10,21,0); op('beq',10,0,'done')
    op('sb',10,20,0); op('addi',21,21,1); jump('echo_loop')
    label('done'); op('ebreak')
    label('error'); emit_text('ERR'); op('ebreak')
    data=bytearray(); listing=[]
    for pc,(mn,a) in enumerate(ops):
        pc*=4
        if mn=='addi' or mn=='lbu':
            rd,rs1,imm=a; w=((imm&4095)<<20)|(rs1<<15)|((4 if mn=='lbu' else 0)<<12)|(rd<<7)|(3 if mn=='lbu' else 19)
        elif mn=='sb':
            rs2,rs1,imm=a; imm&=4095; w=((imm>>5)<<25)|(rs2<<20)|(rs1<<15)|((imm&31)<<7)|35
        elif mn in ('add','sub'):
            rd,rs1,rs2=a; w=((32 if mn=='sub' else 0)<<25)|(rs2<<20)|(rs1<<15)|(rd<<7)|51
        elif mn in ('beq','bne','blt','bge'):
            rs1,rs2,t=a; d=labels[t]-pc
            assert d%2==0 and -4096<=d<4096
            w=((d>>12&1)<<31)|((d>>5&63)<<25)|(rs2<<20)|(rs1<<15)|({'beq':0,'bne':1,'blt':4,'bge':5}[mn]<<12)|((d>>1&15)<<8)|((d>>11&1)<<7)|99
        elif mn=='ebreak': w=0x00100073
        else: raise ValueError(mn)
        data.extend(struct.pack('<I',w))
        listing.append(f'{pc:04x}: {w:08x}  {mn} '+', '.join(map(str,a)))
    assert len(data)<512
    return bytes(data),'\n'.join(listing)+'\n'

if __name__=='__main__':
    b,l=assemble(); Path('guest.bin').write_bytes(b); Path('guest.disasm.txt').write_text(l)
    print(len(b),'bytes',len(b)//4,'instructions')
