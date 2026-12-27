"""A bounded, contextual counter experiment using the original RV32I interpreter."""
from pathlib import Path
import sys,struct,copy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from ttasm import Emitter,Expr,read,ex
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--unguarded', action='store_true',help='build the double-commit control in a temporary directory')
parser.add_argument('--out',type=Path,default=here)
args=parser.parse_args()
if args.unguarded and args.out.resolve()==here:parser.error('specify a separate --out for the control')

# Guest x10 holds the delta. x1 points at 0x4800, x2 at UART.
# The only persistent state is a single byte. Display it in hexadecimal.
def immediate(rd,rs,val,f=0,op=0x13):
    return ((val&4095)<<20)|(rs<<15)|(f<<12)|(rd<<7)|op
def sb(rs,base):return (rs<<20)|(base<<15)|0x23
words=[
    0x50b7,immediate(1,1,-2048),       # lui x1,5 / addi x1,x1,-2048
    0x6137,immediate(2,2,-1024),       # UART 0x5c00
    immediate(3,1,0,4,3),              # lbu x3,0(x1)
    0x00a181b3,                        # add x3,x3,x10
    immediate(3,3,255,7),              # andi x3,x3,255
    sb(3,1)]                           # sb x3,0(x1)
for extract in [immediate(4,3,4,5),immediate(4,3,15,7)]:
    words.extend([extract,             # srli or andi
        immediate(5,4,10,3),           # sltiu x5,x4,10
        immediate(4,4,48),             # addi x4,x4,'0'
        0x00029463,                    # bne x5,x0,+8
        immediate(4,4,7),              # adjust for A-F
        sb(4,2)])
words.append(0x00100073)               # ebreak
guest=struct.pack('<%dI'%len(words),*words)
(args.out/'counter.bin').write_bytes(guest)
base=TTFont(here.parent/'editor/RISC-Font-v1.4.ttf')
cmap={k:v for k,v in base.getBestCmap().items() if k<128}
glyphs={n:base['glyf'][n] for n in ['.notdef',*cmap.values(),'row']}
metrics={n:base['hmtx'][n] for n in glyphs}
# Limit the UART outline to two 5x7 cells.
row=glyphs['row']
row.coordinates=row.coordinates.__class__(row.coordinates[:280])
row.flags=row.flags[:280]
row.endPtsOfContours=row.endPtsOfContours[:70]
row.numberOfContours=70
metrics['row']=(1200,20)
g=Emitter()
def launch():
    # As in build_font.py, clear volatile slots including registers and screen.
    for i in range(256):g.ws(i,0)
    g.put(125,'SWAP','WS',10,'SWAP','WS')  # slot and delta
    g.code.append(0)
    g.put(0,'SZP2')
    cell=256+0x4800
    def point(i):
        return Expr(ex(i).code+[0x46])
    # Point 0 stores current guest state. Point 1 is the next expected slot.
    # Journal each input state with its operation for idempotent re-rasterization.
    g.ws(126,point(1))
    g.ws(127,point(read(125)+2))
    g.ws(cell,point(0).mod(256))
    if not args.unguarded:
        g.iff(read(125).lt(read(126)),lambda:g.ws(cell,read(127).mod(256)))
    g.ws(124,read(cell)+read(10).mul(256)+256)
    for i,v in enumerate(guest):g.ws(256+0x2800+i,v)
    for i in range(len(words)):g.ws(46400+8*i,0)
    g.ws(64,0x2800)
    g.ws(110,len(guest))
    g.loop(32,1)
    def commit():
        g.put(read(125)+2,read(124),'SCFS',0,read(cell),'SCFS',1,read(126)+1,'SCFS')
    def invalid():
        g.ws(128,33)
        g.ws(129,33)
    def success():
        g.iff(read(125).eq(read(126)),commit,
              lambda:g.iff(read(125).gt(read(126)).or_(read(124).ne(read(127))),invalid))
    if args.unguarded:
        g.iff(read(66).eq(1),lambda:g.put(0,read(cell),'SCFS'),invalid)
    else:
        g.iff(read(66).eq(1),success,invalid)
    g.put(1,'SZP2',0,'SCANCTRL')
    g.put(96,'MPPEM',327680,'MUL',64000,'DIV','WS')
    g.loop(2,5)
g.code.extend(base['fpgm'].program.getBytecode())
g.fdef(49,launch)
ops={'get':0,'inc':1,'add7':7}
N=100
def name(op,i):return op+'slot'+str(i)
rules=['languagesystem DFLT dflt; languagesystem latn dflt;']
lig=[]
for i in range(N+1):
    names=[]
    for op,delta in ops.items():
        n=name(op,i)
        names.append(n)
        gly=glyphs[n]=copy.copy(base['glyf']['cmd0000'])
        e=Emitter()
        e.put(delta,i if i<N else N+1)
        e.call(49)
        gly.program=e.program()
        metrics[n]=(1800,20)
        if i==0:
            trigger=' '.join(cmap[ord(c)] for c in '$'+op+';')
            lig.append(f'sub {trigger} by {n};')
    rules.append(f'@s{i} = [{" ".join(names)}];')
rules+=['feature rlig {','lookup Commands {',*lig,'} Commands;','lookup Position {']
for i in range(1,N+1):rules.append(f"sub @s{i-1} @s0' by @s{i};")
rules.append(f"sub @s{N} @s0' by @s{N};")
rules+=['} Position;' ,'} rlig;']
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs))
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=900,descent=-200)
fb.setupNameTable(dict(familyName='RISC Font Pulse',styleName='Regular',
    fullName='RISC Font Pulse Regular',uniqueFontIdentifier='RISCFontPulse-v19',
    psName='RISCFontPulse-Regular',version='Version 1.900'))
fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
fb.setupPost()
fb.setupMaxp()
f=fb.font
f['prep']=base['prep']
f['fpgm']=base['fpgm']
f['fpgm'].program=g.program()
for attr in ['maxStorage','maxStackElements','maxZones']:
    setattr(f['maxp'],attr,getattr(base['maxp'],attr))
f['maxp'].maxFunctionDefs=50
f['maxp'].maxTwilightPoints=N+4
f['maxp'].maxSizeOfInstructions=16
addOpenTypeFeaturesFromString(f,'\n'.join(rules))
f.recalcTimestamp=False
f['head'].fontRevision=1.9
f['head'].created=f['head'].modified=base['head'].created
fb.save(args.out/'Pulse19.ttf')
