"""Carbon Copy. Input glyphs, shell checkpoint, and output journal all inside one TTF."""
from pathlib import Path
import sys,copy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from fontTools.ttLib import TTFont,newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otb
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from ttasm import Emitter,Expr,read,ex
from layout import N,W,FIRST,prompts,STOP,sheet
base=TTFont(here.parent/'RISC-Font-v10.ttf')
cmap={k:v for k,v in base.getBestCmap().items() if k<128}
glyphs={n:base['glyf'][n] for n in ['.notdef',*cmap.values(),'row']}
metrics={n:base['hmtx'][n] for n in glyphs}
# Keep incomplete lines on the same baseline as the command in the reader.
for n in cmap.values():
    outline=glyphs[n]
    if outline.numberOfContours:
        outline.coordinates.translate((0,0))
        metrics[n]=(600,min(x for x,y in outline.coordinates))
idle=[]
tokens=[]
for i in range(N):
    token=f'prompt{i}'
    glyphs[token]=copy.copy(glyphs[cmap[46]])
    metrics[token]=(1200,metrics[cmap[36]][1])
    blank=f'idle{i}'
    glyphs[blank]=copy.copy(glyphs[token])
    metrics[blank]=(1200,metrics[token][1])
    cmap[FIRST+i]=blank
    idle.append(blank)
    tokens.append(token)
# Same ABI as build_font.py. TT storage above the guest tables holds scratch.
MEM,OUT,STATE,INPUT,FLAG,PAYLOAD=256,128,256+0x2c00,256+0x5400,256+0x5500,256+0x5600
SIZE=6336
# Twilight 0 is next position, 1..60 hold slot-tagged decimal digits.
# Then the live checkpoint followed by journal records (text, length and packed UART).
# Independent row glyphs can only access a small twilight range. Keep
# one owner address and sixteen packed UART cells per physical output row.
ROWS=2*W+1
START=ROWS+17*N
STRIDE=W+1+64
S,L,J,X,Y,VALID,HI,LO=range(63864,63872)
def pt(i):return Expr(ex(i).code+[0x46])
def write(i,v):g.put(i,v,'SCFS')
g=Emitter()
g.code.extend(base['fpgm'].program.getBytecode())
def copypage(store):
    for i in range(16):
        if store:write(read(Y)+i,read(read(X)+i))
        else:g.ws(read(X)+i,pt(read(Y)+i))
    g.ws(X,read(X)+16);g.ws(Y,read(Y)+16)
g.fdef(48,lambda:copypage(False))
g.fdef(49,lambda:copypage(True))
def transfer(store,addr,start,size):
    assert size%16==0
    g.ws(X,addr);g.ws(Y,start);g.loop(size//16,49 if store else 48)
def bad():
    g.ws(LO,0)
    for i in range(128):g.ws(OUT+i,33 if i<2 else 0)
def launch():
    g.code.append(0)
    g.put(0,'SZP2')
    for i in range(256):g.ws(i,0)
    g.ws(J,START+SIZE+read(S).mul(STRIDE))
    saved=read(J)
    olen=saved+W
    g.ws(VALID,read(S).eq(pt(0)).or_(read(S).lt(pt(0)).and_(pt(olen).eq(read(L)))))
    for i in range(W):
        def collect():
            g.ws(HI,pt(1+2*i)-read(S).mul(16));g.ws(LO,pt(2+2*i)-read(S).mul(16))
            g.ws(INPUT+i,read(HI).mul(10)+read(LO)+21)
            g.iff(read(HI).lt(1).or_(read(LO).lt(1)).or_(read(HI).gt(10)).or_(read(LO).gt(10)).or_(read(INPUT+i).gt(126)),lambda:g.ws(VALID,0))
            g.iff(read(S).lt(pt(0)),lambda:g.iff(pt(saved+i).ne(read(INPUT+i)),lambda:g.ws(VALID,0)),
                  lambda:write(saved+i,read(INPUT+i)))
        # A cached writer need not run during a repaint. Check bytes if both
        # digits for this slot are present, otherwise use its existing record.
        have=pt(1+2*i).q(16).eq(read(S)).and_(pt(2+2*i).q(16).eq(read(S)))
        g.iff(read(L).gt(i).and_(read(S).eq(pt(0)).or_(have)),collect)
    g.ws(INPUT+read(L),0)
    def output(store):
        for i in range(64):
            a=OUT+2*i
            if store:write(olen+1+i,read(a)+read(a+1).mul(256))
            else:
                g.ws(a,pt(olen+1+i).mod(256))
                g.ws(a+1,pt(olen+1+i).q(256))
    def run():
        g.ws(100,MEM+0x2800);g.loop(160,3)
        g.ws(100,PAYLOAD);g.loop(17,3)
        g.ws(115,46400);g.loop(16,11)
        g.ws(FLAG,read(S).gt(0))
        g.iff(read(S).gt(0),lambda:transfer(False,STATE,START,SIZE))
        install()
        for _ in range(64):g.call(2)
        def commit():
            g.ws(X,0)
            for i in range(128):
                g.iff(read(OUT+i).ne(0).and_(read(OUT+i).ne(32)),lambda:g.ws(X,i//32+1))
            def fits():
                transfer(True,STATE,START,SIZE)
                output(True)
                write(olen,read(L))
                # Distribute only occupied output, preserving internal blank lines.
                for r in range(4):
                    def publish():
                        row=ROWS+(read(S)+r+1).mul(17)
                        write(row,read(S)+1)
                        for k in range(16):
                            a=OUT+r*32+2*k
                            write(row+1+k,read(a)+read(a+1).mul(256))
                    g.iff(read(HI).gt(r),publish)
                write(0,read(S)+1+read(HI))
            g.ws(HI,read(X))
            g.iff((read(S)+read(HI)).lt(N),fits,bad)
        g.iff(read(66).eq(1).and_(read(120).gt(0)),commit,bad)
    g.ws(LO,1)
    def valid():
        g.iff(read(S).lt(pt(0)),lambda:output(False),run)
    g.iff(read(VALID),valid,bad)
    g.put(1,'SZP2',0,'SCANCTRL',96,'MPPEM',327680,'MUL',64000,'DIV','WS')
    g.ws(94,0);g.ws(97,0);g.loop(128,5)
    # After painting UART, reuse its first 32 cells for the journalled input.
    # The saved bytes precede guest parsing, expansion and execution.
    g.put(0,'SZP2')
    g.ws(OUT,36);g.ws(OUT+1,32)
    for i in range(W):
        g.ws(OUT+2+i,0)
        g.iff(read(L).gt(i),lambda:g.ws(OUT+2+i,pt(saved+i)))
    g.put(1,'SZP2')
    g.ws(94,0);g.loop(32,5)
    g.put(22400,read(LO),'SCFS')
# The font supplies the optional file attachment a v1.0 host would send.
def install():
    for path in sorted(here.parent.glob('*/*.rfx')):
        if path.parent.name not in ('named','utilities','payloads'):continue
        key=('load '+path.stem).encode()
        test=read(L).eq(len(key))
        for i,v in enumerate(key):test=test.and_(read(INPUT+i).eq(v))
        def provide():
            data=path.read_bytes()
            g.ws(PAYLOAD,len(data)%256);g.ws(PAYLOAD+1,len(data)//256)
            for j in range(0,len(data),200):
                part=data[j:j+200]
                g.code.extend([0x40,len(part),*part[::-1]])
                g.ws(X,PAYLOAD+4+j);g.loop(len(part),50)
        g.iff(test,provide)
def move():
    g.put(read(X),'SWAP','WS');g.ws(X,read(X)+1)
g.fdef(50,move)
g.fdef(51,launch)
def draw_row():
    # Read-only path. No guest call, state transition or journal write.
    g.code.append(0)
    g.put(0,'SZP2')
    def paint():
        for i in range(16):
            v=pt(read(X)+1+i)
            g.ws(OUT+2*i,v.mod(256));g.ws(OUT+2*i+1,v.q(256))
        g.put(1,'SZP2',0,'SCANCTRL',96,'MPPEM',327680,'MUL',64000,'DIV','WS')
        g.ws(94,0);g.ws(97,0);g.loop(32,5)
    # Unassigned candidate rows have owner zero and remain blank.
    g.iff(pt(read(X)).gt(0).and_(pt(read(X)).eq(pt(read(Y)))),paint)
g.fdef(52,draw_row)
# A zero-area simple contour keeps writer programs eligible for native hinting.
pen=TTGlyphPen(None);pen.moveTo((0,0));
for i in range(64):pen.lineTo((0,20 if i==63 else 0))
pen.closePath()
line=pen.glyph()
glyphs['stem']=line;metrics['stem']=(0,0)
pen=TTGlyphPen(glyphs);pen.addComponent('stem',(1,0,0,1,0,0))
stem=pen.glyph()
pen=TTGlyphPen(glyphs)
# Preserve the UART point stream for diagnostics, with zero horizontal area.
# Only the heading has ink. Each output row must be painted by its own glyph.
trace=copy.deepcopy(glyphs['row'])
for i,(_,y) in enumerate(trace.coordinates):trace.coordinates[i]=(20,y)
glyphs['trace']=trace;metrics['trace']=(0,20)
for _ in range(4):pen.addComponent('trace',(1,0,0,1,0,0))
pen.addComponent('row',(1,0,0,1,0,0))
pen.addComponent('stem',(1,0,0,1,0,0))
screen=pen.glyph()
def put(name,model=line,e=None):
    glyphs[name]=copy.copy(model)
    if e:glyphs[name].program=e.program()
    metrics[name]=(19600,-1180) if model is screen else (0,0)
    return name
def writer(slot,j,value):
    e=Emitter();e.code.append(0)
    e.put(0,'SZP2',1+j,slot*16+value+1,'SCFS')
    return put('w%d_%d_%d'%(slot,j,value),stem,e)
def reader(slot,length):
    e=Emitter();e.ws(S,slot);e.ws(L,length);e.call(51)
    return put('r%d_%d'%(slot,length),screen,e)
heads=[put('h%d'%s) for s in range(N)]
for h in heads:metrics[h]=(1200,0)
digits=[[put('d%d_%d'%(i,k)) for k in range(10)] for i in range(2)]
cols=[[put('c%d_%d'%(j,k)) for k in range(10)] for j in range(2*W)]
ends=[put('len%d'%n) for n in range(1,W+1)]
lit=put('literalDollar',glyphs[cmap[36]])
metrics[lit]=metrics[cmap[36]]
writers=[];readers=[]
for s in range(N):
    writers.append([writer(s,j,k) for j in range(2*W) for k in range(10)])
    readers.append([reader(s,n) for n in range(1,W+1)])
# Each candidate needs a distinct cache key for each possible preceding
# command. A previous short answer may have left this address blank.
def auto(s,d):
    p=TTGlyphPen(glyphs)
    p.addComponent('row',(1,0,0,1,0,0))
    e=Emitter()
    e.ws(X,ROWS+s*17)
    e.ws(Y,ROWS+s*17)
    e.call(52)
    name=put(f'auto{s}_{d}',p.glyph(),e)
    metrics[name]=(19700,20)
    return name
banks=[[auto(i,d) for i in range(N)] for d in range(4)]
# The stop takes all remaining space on an idle or partially typed line.
stop=put('stop')
metrics[stop]=(19700,0)
pads=[put(f'pad{i}') for i in range(W+1)]
for i,pad in enumerate(pads):metrics[pad]=(19700-600*i if i else 100,0)
cmap[ord(STOP)]=stop
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=800,descent=-200)
fb.setupNameTable(dict(familyName='RISC Font Carbon Copy',styleName='Regular',fullName='RISC Font Carbon Copy Regular',
    uniqueFontIdentifier='RISCFontCarbonCopy-v113',psName='RISCFontCarbonCopy-Regular',version='Version 1.130'))
fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
fb.setupPost(keepGlyphNames=False);fb.setupMaxp()
f=fb.font
f['prep']=base['prep'];f['fpgm']=newTable('fpgm');f['fpgm'].program=g.program()
m=f['maxp'];m.maxStorage=63872;m.maxStackElements=4608;m.maxZones=2
m.maxFunctionDefs=53;m.maxTwilightPoints=SIZE+START+STRIDE*N
m.maxSizeOfInstructions=max(len(x.program.getBytecode()) for x in glyphs.values() if hasattr(x,'program'))
def seq(s):return [cmap[ord(c)] for c in s]
sep=lit
addOpenTypeFeaturesFromString(f,"languagesystem DFLT dflt; languagesystem latn dflt; feature rlig {sub uni0020 by literalDollar;} rlig;")
table=f['GSUB'].table
lookups=table.LookupList.Lookup=[]
active=table.FeatureList.FeatureRecord[0].Feature.LookupListIndex=[]
def lookup(subtables,use=False):
    idx=len(lookups)
    lookups.append(otb.buildLookup(subtables,table='GSUB',extension=True))
    if use:active.append(idx)
    return idx
def single(a,b,use=False):
    return lookup([otb.buildSingleSubstSubtable(dict(zip(a,b,strict=True)))],use)
def liga(seq,name):return lookup([otb.buildLigatureSubstSubtable({tuple(seq):name})])
order=f.getReverseGlyphMap()
covcache={}
def cover(names):
    if isinstance(names,str):names=[names]
    k=tuple(names)
    if k not in covcache:covcache[k]=otb.buildCoverage(names,order)
    return covcache[k]
def rule(prev,target,after,idx):
    a=ot.ChainContextSubst()
    a.Format=3
    a.BacktrackCoverage=list(map(cover,prev)) # closest first
    a.InputCoverage=[cover(target)]
    a.LookAheadCoverage=list(map(cover,after))
    r=ot.SubstLookupRecord()
    r.SequenceIndex=0
    r.LookupListIndex=idx
    a.SubstLookupRecord=[r]
    return a
def chain(rules):lookup(rules,True)
dollar,end=seq('$;')
plain=[cmap[c] for c in range(32,127) if c not in (36,59)]
raw=plain+[lit]
chain([rule([raw+[dollar]],dollar,[],single([dollar],[lit]))])
chain([rule([],idle,[raw+[dollar]],single(idle,tokens))])
activate=single(tokens,heads)
chain([rule([],tokens,[raw]*n+[end],activate) for n in range(1,W+1)])
mark=single([dollar],[heads[0]])
chain([rule([],dollar,[raw]*n+[end],mark) for n in range(1,W+1)])
expand=lookup([otb.buildMultipleSubstSubtable({(lit if c==36 else cmap[c]):[digits[0][(c-32)//10],digits[1][(c-32)%10]] for c in range(32,127) if c!=59})])
chain([rule([heads+digits[1]],raw,[],expand)])
chain([rule([cols[j-1] if j else heads],digits[j%2],[],single(digits[j%2],col)) for j,col in enumerate(cols)])
chain([rule([cols[2*i+1]],end,[],single([end],[name])) for i,name in enumerate(ends)])
allcols=sum(cols,[])
pos=[]
for s in range(N):
    if s:pos.append(rule([readers[s-1]],heads[0],[],single([heads[0]],[heads[s]])))
    pos.append(rule([[heads[s]]+writers[s]],allcols+ends,[],single(allcols+ends,writers[s]+readers[s])))
# Refuse an overflow position instead of allowing a wrap to slot zero.
overflow=single([heads[0]],[lit])
pos.insert(0,rule([readers[-1]],heads[0],[],overflow))
chain(pos)
# A stop following a command or partial draft takes just the remaining width.
chain([rule([sum(readers,[])],stop,[],single([stop],[pads[0]]))]+[
    rule([raw]*n+[tokens],stop,[],single([stop],[pads[n]])) for n in range(1,W+1)])
# Remember the prompt's physical address in its stop. The nearest completed
# command determines the bank. Process distant stops before replacing nearer ones.
for d in reversed(range(4)):
    chain([rule([[token]]+[stop,idle]*d+[pads[0]],stop,[],single([stop],[banks[d][i]]))
           for i,token in enumerate(idle) if i>d])
f.recalcTimestamp=False;f['head'].fontRevision=1.13
f['head'].created=f['head'].modified=base['head'].created
path=here/'CarbonCopy113.ttf'
fb.save(path)
(here/'Prompts.txt').write_text(''.join(sheet), encoding='utf-8')
print(len(glyphs),len(g.code),path.stat().st_size)
