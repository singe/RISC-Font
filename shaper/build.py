"""Emit a small WebAssembly interpreter for the RV32I instructions in rom.bin."""
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools import subset

def leb(n, signed=False):
    digit, rest = n & 127, n >> 7
    if rest == (-1 if signed and digit & 64 else 0):
        return bytes([digit])
    return bytes([digit | 128]) + leb(rest, signed)

def seq(*items):
    return b''.join(bytes([x]) if isinstance(x,int) else x for x in items)

def blob(data):
    return leb(len(data))+data

def val(x):
    return seq(65,leb(x,True)) if isinstance(x,int) else x

def local(i): return seq(32,i)
def put(i,x): return seq(val(x),33,i)
def load(a,offset=0,op=40): return seq(val(a),op,0,leb(offset))
def write(a,x,offset=0,op=54): return seq(val(a),val(x),op,0,leb(offset))
def iff(c,t,e=b''): return seq(c,4,64,t,seq(5,e) if e else b'',11)
def ret(x): return seq(val(x),15)
def until(c,*body): return seq(2,64,3,64,c,13,1,*body,12,0,11,11)
def choose(c,t,e): return seq(val(t),val(e),c,27)
def binary(op): return lambda a,b:seq(val(a),val(b),op)
eq,ne,lt,ltu,gt,gtu,le,leu,ge,geu=map(binary,range(70,80))
add,sub,mul=map(binary,range(106,109))
band,bor,xor,shl,sar,shr=map(binary,range(113,119))

def switch(key,cases):
    code=ret(0)
    for k,v in reversed(list(cases.items())):
        code=iff(eq(key,k),v,code)
    return code

REG,STEPS,COUNT,DESC,OUT,ROM=0x8000,0x9000,0x9004,0x9100,0x9200,0x10000
INPUT=0x5400
rom=Path('rom.bin').read_bytes()
assert len(rom)<=REG

def cpu():
    pc,ir,op,f,a,b,rd,nxt,res,addr,steps=map(local,range(11))
    field=lambda shift,mask:band(shr(ir,shift),mask)
    reg=lambda shift:add(REG,shl(field(shift,31),2))
    imm=sar(ir,20)
    simm=bor(band(imm,-32),field(7,31))
    branch=bor(bor(band(sar(ir,31),-4096),band(shl(ir,4),2048)),
               bor(field(20,2016),field(7,30)))
    jump=bor(bor(band(sar(ir,31),-1048576),band(ir,0xff000)),
             bor(field(9,2048),field(20,2046)))
    flag=band(ir,1<<30)
    alu=switch(f,{i:put(8,x) for i,x in enumerate([
        choose(band(eq(op,51),ne(flag,0)),sub(a,b),add(a,b)),
        shl(a,b),lt(a,b),ltu(a,b),xor(a,b),choose(flag,sar(a,b),shr(a,b)),
        bor(a,b),band(a,b)])})
    branches=switch(f,{k:iff(test(a,b),put(7,add(pc,branch)))
                        for k,test in zip([0,1,4,5,6,7],[eq,ne,lt,ge,ltu,geu])})
    # Constrain every guest access to its own 32 KiB region.
    def effective(offset):
        return seq(put(9,add(a,offset)),iff(gtu(addr,32764),ret(0)))
    uart=seq(iff(geu(load(COUNT),256),ret(0)),
             write(load(COUNT),b,OUT,58),write(COUNT,add(load(COUNT),1)))
    execute=switch(op,{
        19:seq(put(5,imm),alu),51:alu,
        3:seq(effective(imm),switch(f,{k:put(8,load(addr,0,x))
                                      for k,x in enumerate([44,46,40,0,45,47]) if x})),
        35:seq(put(6,REG),effective(simm),iff(eq(addr,0x5c00),uart,
                 switch(f,{k:write(addr,b,0,x) for k,x in enumerate([58,59,54])}))),
        99:seq(put(6,REG),branches),
        55:put(8,band(ir,-4096)),23:put(8,add(pc,band(ir,-4096))),
        111:seq(put(8,nxt),put(7,add(pc,jump))),
        103:seq(put(8,nxt),put(7,band(add(a,imm),-2)))})
    return seq(write(0x9008,add(load(0x9008),1)),until(geu(steps,50000),
        iff(bor(gtu(pc,32764),band(pc,3)),ret(0)),
        put(1,load(pc)),put(10,add(steps,1)),
        iff(eq(ir,0x100073),seq(write(STEPS,steps),ret(1))),
        put(2,band(ir,127)),put(3,field(12,7)),
        put(4,load(reg(15))),put(5,load(reg(20))),put(6,reg(7)),
        put(7,add(pc,4)),execute,iff(ne(rd,REG),write(rd,res)),put(0,nxt)),
        val(0))

def shape():
    font,buf=local(1),local(2)
    n,info,pos,i,ch,ok,cluster=map(local,range(5,12))
    def ptr(base,index):return add(base,mul(index,20))
    def char(index):return load(ptr(info,index))
    def call(k,*args):return seq(*(val(x) for x in args),16,k)
    free=call(2,DESC)
    fail=seq(free,ret(0))
    def each(start,end,*body):
        return seq(put(8,start),until(geu(i,end),*body,put(8,add(i,1))))
    ip,pp=ptr(info,i),ptr(pos,i)
    byte=lambda idx:load(idx,OUT,45)
    return seq(
        write(STEPS,0),write(COUNT,0),write(0x9008,0),
        write(DESC,0),write(DESC+4,0),write(DESC+8,0),
        iff(eq(call(0,buf,DESC),0),ret(0)),
        put(5,load(DESC)),put(6,load(DESC+4)),put(7,load(DESC+8)),
        iff(bor(ltu(n,3),gtu(n,130)),fail),
        put(11,load(info,8)),
        iff(bor(ne(char(0),36),ne(char(sub(n,1)),59)),fail),
        # Fresh image for every complete run. No state shared across calls.
        seq(val(0),val(0),val(0x8020),252,11,0),
        val(0),val(ROM),val(len(rom)),252,10,0,0,
        each(1,sub(n,1),put(9,char(i)),
             iff(gtu(sub(ch,32),94),fail),write(i,ch,INPUT-1,58)),
        write(n,0,INPUT-2,58),
        iff(ne(load(INPUT),int.from_bytes(b'echo','little')),fail),
        iff(ne(load(INPUT+4,0,45),32),fail),
        iff(eq(call(4),0),fail),
        iff(gtu(load(COUNT),n),fail),put(5,load(COUNT)),
        iff(n,iff(eq(byte(sub(n,1)),10),put(5,sub(n,1)))),
        # A blank cell keeps an empty match result in the shaping buffer.
        iff(eq(n,0),seq(put(5,1),write(OUT,32,0,58))),
        each(0,n,put(9,byte(i)),iff(gtu(sub(ch,32),94),fail),
             write(ip,sub(ch,31)),write(ip,cluster,8),write(ip,0,12),write(ip,0,16),
             write(pp,call(3,font,sub(ch,31))),*[write(pp,0,k) for k in (4,8,12,16)]),
        write(DESC,n),put(10,call(1,buf,DESC)),free,ok)

def module():
    def section(i,*entries):return seq(i,blob(seq(leb(len(entries)),*entries)))
    def sig(n,result=True):return seq(96,n,b'\x7f'*n,b'\1\x7f' if result else b'\0')
    def imp(name,t):return seq(blob(b'env'),blob(name.encode()),0,t)
    def body(n,code):return blob(seq(1,n,127,code,11))
    return seq(b'\0asm\1\0\0\0',section(1,sig(2),sig(1,False),sig(0),sig(5)),
        section(2,imp('buffer_copy_contents',0),imp('buffer_set_contents',0),
                imp('buffer_contents_free',1),imp('font_get_glyph_h_advance',0)),
        section(3,2,3),section(5,b'\0\2'),
        section(7,seq(blob(b'memory'),2,0),seq(blob(b'shape'),0,5)),
        section(10,body(11,cpu()),body(7,shape())),
        section(11,seq(0,val(ROM),11,blob(rom))))

font=TTFont('editor/RISC-Font-v1.4.ttf',recalcTimestamp=False)
for tag in ('GSUB','fvar','gvar'):
    if tag in font: del font[tag]
opts=subset.Options()
opts.layout_features=[]
opts.hinting=False
opts.glyph_names=True
ss=subset.Subsetter(options=opts)
ss.populate(unicodes=range(32,127))
ss.subset(font)
assert all(font.getGlyphID(font.getBestCmap()[c])==c-31 for c in range(32,127))
for rec in font['name'].names:
    name={1:'RISC Font Shaper 15',3:'RISCFontShaper15-Regular',4:'RISC Font Shaper 15',
          5:'Version 1.500',6:'RISCFontShaper15-Regular'}.get(rec.nameID)
    if name:rec.string=name.encode(rec.getEncoding())
font['head'].fontRevision=1.5
font['Wasm']=newTable('Wasm')
font['Wasm'].data=module()
font.save('shaper/RISC-Font-v1.5.ttf')
