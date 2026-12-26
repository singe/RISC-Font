"""RISC.ttf experimental font: genuine RV32I-subset fetch/decode/execute in TT bytecode."""
from pathlib import Path
import argparse
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program, opcodeDict
from guest import assemble
from bits import rows

# Storage slots: 0..31 registers, 32..63 scratch, 64..71 output,
# 128..895 guest byte memory, 1024..1919 bitmap data.
RAM=128; INPUT=512; UART=768; OUT=64; NOUT=8; BITMAP=1024
PC=32; STOP=33; OCOUNT=34; NEXT=35; B0=36; B1=37; B2=38; B3=39
OP=40; RD=41; F3=42; R1=43; R2=44; F7=45; IMM=46; V=47; A=48; B=49
ADDR=50; ROW=51; STATUS=52; CYCLES=53
RUN_LIMIT=128
# The CPU intentionally implements a small subset of RV32I for small operands.
# Data/addresses are bounded by the guest memory map. Unknown/malformed
# instructions and out-of-range accesses set STOP=1, STATUS=2.
parser=argparse.ArgumentParser()
parser.add_argument('--guest-bin',type=Path,help='Alternative preassembled RV32I-subset binary')
parser.add_argument('--output',type=Path,default=Path('RISC-Font-PoC.ttf'))
args=parser.parse_args()
GUEST,LISTING=assemble()
if args.guest_bin:
    GUEST=args.guest_bin.read_bytes()
    if not 0<len(GUEST)<512 or len(GUEST)%4:
        parser.error('guest must have 1..127 aligned instructions (4 bytes each)')

codes={v[0]:k for k,v in opcodeDict.items() if v[1]==0}
class Expr:
    def __init__(self,code): self.code=code
    def bin(self,b,op): return Expr(self.code+ex(b).code+[codes[op]])
    def __add__(self,b): return self.bin(b,'ADD')
    def __radd__(self,b): return ex(b)+self
    def __sub__(self,b): return self.bin(b,'SUB')
    def __rsub__(self,b): return ex(b)-self
    def eq(self,b): return self.bin(b,'EQ')
    def ne(self,b): return self.bin(b,'NEQ')
    def lt(self,b): return self.bin(b,'LT')
    def ge(self,b): return self.bin(b,'GTEQ')
    def and_(self,b): return self.bin(b,'AND')
    def or_(self,b): return self.bin(b,'OR')
    def not_(self): return Expr(self.code+[codes['NOT']])
    def mul(self,n): return self.bin(n*64,'MUL')
    def q(self,n):
        # Exact for nonnegative 8-bit values and power-of-two n<=64.
        # DIV gives F26.6 quotient; FLOOR clears low 6 bits then second
        # division restores an integer.
        if n==128:return self.ge(128)
        return Expr(self.code+push(n)+[codes['DIV'],codes['FLOOR']]+push(4096)+[codes['DIV']])
    def mod(self,n): return self-self.q(n).mul(n)
def push(n):
    if 0<=n<=255:return [0xb0,n]
    if -32768<=n<=32767:return [0xb8,(n>>8)&255,n&255]
    assert n>=0
    h,l=divmod(n,256)
    return push(h)+push(16384)+[codes['MUL']]+push(l)+[codes['ADD']]
def ex(n): return n if isinstance(n,Expr) else Expr(push(n))
def read(n): return Expr(ex(n).code+[codes['RS']])
class Emitter:
    def __init__(self):self.code=[]
    def put(self,*items):
        for a in items:
            if isinstance(a,str):self.code.append(codes[a])
            elif isinstance(a,Expr):self.code.extend(a.code)
            else:self.code.extend(push(a))
    def ws(self,n,v): self.put(ex(n),ex(v),'WS')
    def iff(self,cond,yes,no=None):
        self.put(cond,'IF'); yes()
        if no is not None:self.put('ELSE');no()
        self.put('EIF')
    def cases(self,cond,items,default):
        if not items:default(); return
        a,body=items[0]
        self.iff(cond.eq(a),body,lambda:self.cases(cond,items[1:],default))
    def call(self,f): self.put(f,'CALL')
    def fdef(self,n,body): self.put(n,'FDEF');body();self.put('ENDF')
    def program(self):
        p=Program();p.fromBytecode(self.code);return p

e=Emitter()
def stop(code=2):e.ws(STOP,1);e.ws(STATUS,code)
def writeback():
    e.iff(read(RD).ne(0),lambda:e.ws(read(RD),read(V)))
def sext(slot,threshold,mod):
    e.iff(read(slot).ge(threshold),lambda:e.ws(slot,read(slot)-mod))
def iimm():e.ws(IMM,read(B2).q(16)+read(B3).mul(16));sext(IMM,2048,4096)
def addi():
    def body():
        iimm();e.ws(V,read(A)+read(IMM));writeback()
    e.iff(read(F3).eq(0),body,stop)
def load():
    def ok():
        iimm();e.ws(ADDR,read(A)+read(IMM))
        # Only the virtual guest byte-memory region is accessible.
        e.iff(read(ADDR).ge(0).and_(read(ADDR).lt(UART)),
              lambda:(e.ws(V,read(RAM+read(ADDR))),writeback()),stop)
    e.iff(read(F3).eq(4),ok,stop)
def store():
    def ok():
        e.ws(IMM,read(RD)+read(F7).mul(32));sext(IMM,2048,4096)
        e.ws(ADDR,read(A)+read(IMM))
        def output():
            e.iff(read(OCOUNT).lt(NOUT).and_(read(B).ge(0)).and_(read(B).lt(128)),
                  lambda:(e.ws(OUT+read(OCOUNT),read(B)),e.ws(OCOUNT,read(OCOUNT)+1)),stop)
        # The initial POC has read-only guest code+input, with UART as sole write device.
        e.iff(read(ADDR).eq(UART),output,stop)
    e.iff(read(F3).eq(0),ok,stop)
def alu():
    def doadd(): e.ws(V,read(A)+read(B));writeback()
    def dosub(): e.ws(V,read(A)-read(B));writeback()
    e.iff(read(F3).eq(0),
          lambda:e.cases(read(F7),[(0,doadd),(32,dosub)],stop),stop)
def branch():
    e.ws(IMM,read(B1).mod(16).mul(2)+read(B0).q(128).mul(2048)+read(B3).mod(128).q(2).mul(32)+read(B3).q(128).mul(4096))
    sext(IMM,4096,8192)
    def taken():e.ws(NEXT,read(PC)+read(IMM))
    e.cases(read(F3),[(0,lambda:e.iff(read(A).eq(read(B)),taken)),
                       (1,lambda:e.iff(read(A).ne(read(B)),taken)),
                       (4,lambda:e.iff(read(A).lt(read(B)),taken)),
                       (5,lambda:e.iff(read(A).ge(read(B)),taken))],stop)
def system():
    e.iff(read(B0).eq(0x73).and_(read(B1).eq(0)).and_(read(B2).eq(0x10)).and_(read(B3).eq(0)),lambda:stop(1),stop)
def step():
    def active():
        def valid():
            e.ws(CYCLES,read(CYCLES)+1)
            for i,b in enumerate([B0,B1,B2,B3]): e.ws(b,read(RAM+read(PC)+i))
            e.ws(OP,read(B0).mod(128))
            e.ws(RD,read(B0).q(128)+read(B1).mod(16).mul(2))
            e.ws(F3,read(B1).q(16).mod(8))
            e.ws(R1,read(B1).q(128)+read(B2).mod(16).mul(2))
            e.ws(R2,read(B2).q(16)+read(B3).mod(2).mul(16))
            e.ws(F7,read(B3).q(2))
            e.ws(A,read(read(R1)));e.ws(B,read(read(R2)))
            e.ws(NEXT,read(PC)+4)
            e.cases(read(OP),[(0x13,addi),(0x03,load),(0x23,store),(0x33,alu),(0x63,branch),(0x73,system)],stop)
            e.ws(PC,read(NEXT))
        e.iff(read(PC).ge(0).and_(read(PC).lt(len(GUEST))).and_(read(PC).mod(4).eq(0)),valid,stop)
    e.iff(read(STOP).eq(0),active)
e.fdef(0,step)
fpgm=e.program()
# Glyph program: reset state deterministically, load program and glyph variations.
g=Emitter()
for slot in list(range(54))+list(range(OUT,OUT+NOUT)):
    g.ws(slot,0)
for i,b in enumerate(GUEST):g.ws(RAM+i,b)
# Bit rows, initialized once per glyph so no cross-glyph state is required.
for c in range(128):
    for row,n in enumerate(rows(c)):g.ws(BITMAP+c*7+row,n)
# GETVARIATION pushes normalized F2DOT14 coords from each axis (0..16384),
# each char axis is configured 0..128. Encoding n therefore yields n*128.
g.code.append(0x91)
for i in reversed(range(8)):
    # top is next axis coord; divide by 128 exactly (divisor=128*64).
    g.put(8192,'DIV',RAM+INPUT+i,'SWAP','WS')
g.ws(RAM+INPUT+8,0)
def default_input():
    for i,b in enumerate(b'sum 5\0'):g.ws(RAM+INPUT+i,b)
g.iff(read(RAM+INPUT).eq(0),default_input)
# Budgeted LOOPCALL: count, function number. Guest never controls the budget.
g.put(RUN_LIMIT,0,'LOOPCALL')
# Render explicit trap/budget indication, rather than claiming partial output valid.
def error_display():
    for i,c in enumerate(b'TRAP'):g.ws(OUT+i,c)
    for i in range(4,NOUT):g.ws(OUT+i,0)
g.iff(read(STATUS).ne(1),error_display)

# Eight 5x7 bitmap cells of preallocated rectangles. TT instructions collapse
# rectangles corresponding to zero bits; actual pixel pattern is guest output.
g.code.append(0x00) # SVTCA[y]
g.put(0,'SCANCTRL')
pen=TTGlyphPen(None)
p=0
for char in range(NOUT):
    for row in range(7):
        g.ws(ROW,read(BITMAP+read(OUT+char).mul(7)+row))
        for col in range(5):
            x=20+(char*6+col)*100;y=30+(6-row)*100
            pen.moveTo((x,y));pen.lineTo((x+80,y));pen.lineTo((x+80,y+80));pen.lineTo((x,y+80));pen.closePath()
            def hide(p=p):
                # Read bottom edge current coordinate; set top points to it.
                # Set entire contour to zero area. (Y movement works in FreeType v40.)
                g.put(p+3, p, Expr([0x46]), 'SCFS')
                g.put(p+2, p, Expr([0x46]), 'SCFS')
            g.iff(read(ROW).q(2**(4-col)).mod(2).eq(0),hide)
            p+=4
glyph=pen.glyph();glyph.program=g.program()
blank=TTGlyphPen(None).glyph()
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(['.notdef','screen'])
fb.setupCharacterMap({ord('A'):'screen'})
fb.setupGlyf({'.notdef':blank,'screen':glyph})
fb.setupHorizontalMetrics({'.notdef':(500,0),'screen':(4820,20)})
fb.setupHorizontalHeader(ascent=800,descent=-200)
fb.setupNameTable({'familyName':'RISC Font PoC','styleName':'Regular','uniqueFontIdentifier':'RISCFontPOC-0.1','fullName':'RISC Font PoC','psName':'RISCFontPOC'})
fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
fb.setupPost()
fb.setupMaxp()
fb.setupFvar([(f'C{i:03}',0,0,128,f'Input byte {i}') for i in range(8)],[])
fb.setupGvar({})
t=newTable('fpgm');t.program=fpgm;fb.font['fpgm']=t
# PREP initializes nothing; the glyph fully resets on each evaluation.
t=newTable('prep');t.program=Program();t.program.fromBytecode([]);fb.font['prep']=t
maxp=fb.font['maxp'];maxp.maxStorage=1920;maxp.maxFunctionDefs=1;maxp.maxStackElements=128;maxp.maxZones=2;maxp.maxTwilightPoints=0;maxp.maxInstructionDefs=0;maxp.maxSizeOfInstructions=len(g.code)
fb.save(args.output)
if not args.guest_bin:
    Path('guest.bin').write_bytes(GUEST);Path('guest.disasm.txt').write_text(LISTING)
print('fpgm bytecode',len(e.code),'glyph bytecode',len(g.code),'font',args.output.stat().st_size)
