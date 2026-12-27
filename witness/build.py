"""RISC Font Witness. Build a standard GSUB/TrueType font from the v1.4 guest."""
from pathlib import Path
from copy import copy,deepcopy
import sys
from fontTools.ttLib import TTFont,newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otb
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from ttasm import Emitter,Expr,read

T,P,B,H=24,12,8,167
R=16
Q=127
stride=T+P+2+R
alphabet=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|')
base=TTFont(here.parent/'editor/RISC-Font-v1.4.ttf')
cmap={k:v for k,v in base.getBestCmap().items() if k<128}
def seq(s):return [cmap[ord(c)] for c in s]
keep=['.notdef',*cmap.values(),'row']
glyphs={k:base['glyf'][k] for k in keep}
metrics={k:base['hmtx'][k] for k in keep}
def put(name,model,code=None):
    g=glyphs[name]=copy(model)
    metrics[name]=(0,0)
    if code is not None:g.program=code.program()
    return name

# A second, independent rendering of the input in seven columns per slot.
# The writer paints one side of each bit, the reader paints the opposite
# side. A cached reader with different bytes will leave at least one hole.
def column(i,k):
    return 25+525*i+(150 if i>=T else 0)+75*k
def rect(p,x,y,height):
    p.moveTo((x,y));p.lineTo((x+75,y));p.lineTo((x+75,y+height));p.lineTo((x,y+height));p.closePath()
row=deepcopy(glyphs['row'])
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
for i in range(T+P):
    for k in range(7):
        x=column(i,k)
        row.coordinates.extend(GlyphCoordinates([(x,-100),(x+75,-100),(x+75,-100),(x,-100)]))
        row.flags.extend([1]*4)
        row.endPtsOfContours.append(len(row.coordinates)-1)
        row.numberOfContours+=1
glyphs['row']=row
# One shared entry for all reader glyphs. Registers are scratch until launch.
# Recompute the reverse fingerprint over unescaped bytes as we marshal them.
OFFSET,M,EXPECTED,SUM,TMP,BYTE,N=range(7)
entry=49
def run():
    g.code.append(0)
    g.put(32,0,'SZP2')
    def point(i):return Expr((read(OFFSET)+i).code+[0x46])
    # All scratch slots are released before the v1.4 launcher resets the guest.
    # D stores the actual bytes, A the sums still owed, Z the index of a
    # single erasure (or -1 for multiple), and OK a fresh parity flag.
    D,A,Z,OK=8,44,60,76
    def consume(i):
        g.ws(BYTE,point(i))
        g.put(read(OFFSET)+i,read(BYTE).mod(256)+256,'SCFS')
    g.ws(N,point(T+P))
    # A fresh auxiliary symbol supplies length independently of the delimiter.
    consume(T+P+1+R)
    def restore_length():
        v=read(BYTE)-1+2*Q-read(EXPECTED)
        g.ws(N,v-v.bin(Q*64,'DIV').mul(Q))
    g.iff(read(BYTE).gt(0).and_(read(BYTE).lt(256)),restore_length)
    # Decode the length-dependent reader class back to pattern length.
    v=read(M)+47-read(N).mul(2)
    g.ws(M,v-v.bin(12*64,'DIV').mul(12)+1)
    for j in range(R):
        consume(T+P+1+j)
        g.ws(OK+j,read(BYTE).gt(0).and_(read(BYTE).lt(256)))
        g.ws(A+j,read(BYTE).mod(256)-1+Q*5-read(EXPECTED))
        g.ws(Z+j,0)
    def collect(i,group):
        consume(i)
        g.ws(D+i,read(BYTE).mod(256))
        def missing():
            g.iff(read(Z+group).eq(0),lambda:g.ws(Z+group,D+i),lambda:g.ws(Z+group,-1))
        g.iff(read(BYTE).ge(256).or_(read(BYTE).eq(0)),missing,
              lambda:g.ws(A+group,read(A+group)-read(BYTE)))
    for i in range(T):
        g.iff(read(N).gt(i),lambda:collect(i,i%R))
    # A single zero-valued symbol separates text and pattern in the parity stream.
    for j in range(P):
        g.iff(read(M).gt(j),lambda:collect(T+j,(read(N)+1+j).mod(R)))
    for j in range(R):
        def recover():
            a=read(A+j)
            g.ws(read(Z+j),a-a.bin(Q*64,'DIV').mul(Q))
        g.iff(read(OK+j).and_(read(Z+j).gt(0)),recover)
    def update(value):
        g.ws(TMP,read(SUM).mul(17)+value)
        quotient=Expr(read(TMP).code)
        g.ws(SUM,read(TMP)-quotient.bin(H*64,'DIV').mul(H))
    def emit(i):
        g.ws(BYTE,read(D+i))
        b=read(BYTE)
        update(b)
        g.put(b)
        special=b.eq(32)
        for ch in "\\\"'$&<>":special=special.or_(b.eq(ord(ch)))
        g.iff(special,lambda:g.put(92))
    g.ws(SUM,0)
    for i in reversed(range(P)):g.iff(read(M).gt(i),lambda:emit(T+i))
    for c in b' perg | ':
        g.put(c)
        update(c)
    for i in reversed(range(T)):g.iff(read(N).gt(i),lambda:emit(i))
    g.put(*b' ohce','DEPTH',1,'SUB',1,'SZP2')
    def invalid():
        # Render a diagnostic through the original guest. Never run mixed bytes.
        msg=b'echo [STALE]'
        g.put('CLEAR',32,*msg[::-1],len(msg))
    def witness():
        # Use the already reconstructed, unescaped D vector. No extra guest.
        for i in range(T+P):
            def paint():
                g.ws(93,4480+28*i)
                g.ws(94,read(D+i))
                g.call(50)
            g.iff(read(N).gt(i) if i<T else read(M).gt(i-T),paint)
    g.iff(read(SUM).ne(read(EXPECTED)).or_(read(N).lt(1)).or_(read(N).gt(T)),invalid,witness)
    g.call(48)
g=Emitter()
def bitbar():
    for k in range(7):
        # y = -25 if zero, -175 if one, in 1000 UPEM design units.
        g.iff(read(94).q(1<<k).mod(2),lambda:g.put(95,'MPPEM',-716800,'MUL',64000,'DIV','WS'),lambda:g.put(95,'MPPEM',-102400,'MUL',64000,'DIV','WS'))
        for q in (2,3):g.put(read(93)+4*k+q,read(95),'SCFS')
g.fdef(50,bitbar)
g.fdef(entry,run)
functions=newTable('fpgm')
functions.program=g.program()
functions.program.fromBytecode(bytes(base['fpgm'].program.getBytecode())+bytes(g.code))
blank=TTGlyphPen(None).glyph()
states=[put('bank%d'%b,blank) for b in range(B)]
hashes=[put('key%d'%h,blank) for h in range(H)]
sep=put('sep',glyphs[cmap[32]])
metrics[sep]=metrics[cmap[32]]
# Zero-ink collinear contours. Each writer has enough points for its zone index.
pen=TTGlyphPen(None)
pen.moveTo((0,0))
for i in range(1,B*stride+2):pen.lineTo((0,0 if i<B*stride else 20))
pen.closePath()
line=pen.glyph()
def writer_shape(i,c):
    p=TTGlyphPen(None)
    for k in range(7):
        x=column(i,k)
        rect(p,x,-100 if c&(1<<k) else -175,75)
    # Keep the original zero-ink geometry for twilight point access.
    p.moveTo((0,0))
    for j in range(1,B*stride+2):p.lineTo((0,0 if j<B*stride else 20))
    p.closePath()
    return p.glyph()
shapes={(i,ord(c)):writer_shape(i,ord(c)) for i in range(T+P) for c in alphabet}
def writer(b,i,c):
    e=Emitter()
    e.code.append(0)
    e.put(0,'SZP2',b*stride+i,c,'SCFS')
    return put('w%ds%dx%d'%(b,i,c),shapes.get((i,c),line),e)
def reader(b,m,h):
    e=Emitter()
    e.ws(OFFSET,b*stride)
    e.ws(M,m)
    e.ws(EXPECTED,h)
    e.call(entry)
    name=put('run%dm%dh%d'%(b,m,h),base['glyf']['cmd0000'],e)
    metrics[name]=base['hmtx']['cmd0000']
    return name
fields=[[[writer(b,i,ord(c)) for c in alphabet] for i in range(T+P)] for b in range(B)]
seeds=[put('seed%d'%h,blank) for h in range(H)]
par=[put('par%d'%i,blank) for i in range(Q)]
markers=[put('marker%d'%i,blank) for i in range(2*P)]
def length_writer(b,n,k):
    # Multiple independent glyph IDs can convey the same length.
    e=Emitter()
    e.code.append(0)
    e.put(0,'SZP2',b*stride+T+P,n,'SCFS')
    return put('length%dn%dk%d'%(b,n,k),line,e)
divs=[[[length_writer(b,n,k) for k in range(2*P)] for n in range(1,T+1)] for b in range(B)]
parities=[[[writer(b,T+P+1+j,c+1) for c in range(Q)] for j in range(R+1)] for b in range(B)]
readers=[[[reader(b,m,h) for h in range(H)] for m in range(1,P+1)] for b in range(B)]
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs))
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs,calcGlyphBounds=False)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=900,descent=-200)
fb.setupNameTable(dict(familyName='RISC Font Witness',styleName='Regular',
    fullName='RISC Font Witness Regular',uniqueFontIdentifier='RISCFontWitness-v18',
    psName='RISCFontWitness-Regular',version='Version 1.800'))
fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
fb.setupPost(keepGlyphNames=False)
fb.setupMaxp()
f=fb.font
f['prep']=base['prep']
f['fpgm']=functions
for attr in ['maxStorage','maxStackElements','maxZones']:
    setattr(f['maxp'],attr,getattr(base['maxp'],attr))
f['maxp'].maxFunctionDefs=51
f['maxp'].maxTwilightPoints=B*stride
f['maxp'].maxSizeOfInstructions=max(len(x.program.getBytecode()) for x in glyphs.values() if hasattr(x,'program'))
# Construct chaining lookup records directly so shared coverages and transition
# tables do not have to be expanded as thousands of feature language rules.
addOpenTypeFeaturesFromString(f,"languagesystem DFLT dflt; languagesystem latn dflt; feature rlig {sub uni0020 by sep;} rlig;")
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
arg=seq(alphabet)
space,end=seq(' ;')
raw=arg+seq('|')+[sep]
mark=single([space],[sep])
chain([rule([],space,seq('| grep ')+[arg]*m+[end],mark) for m in range(1,P+1)])
head=liga(seq('$echo '),states[0])
chain([rule([],seq('$'),seq('echo ')+[arg]*n+[sep],head) for n in range(1,T+1)])
finish=single([end],[hashes[0]])
chain([rule([raw]*i+[states[0]],end,[],finish) for i in range(10,T+P+9)])
# Independent fingerprints. Prefix walks forward, semicolon walks backward.
steps={}
PERM=[6,3,0,4,5,1,7,2]
for symbols,modulus,multiplier,reverse in [(states,B,5,False),(hashes,H,17,True)]:
    if reverse:
        for i in range(T+P+8):
            for scale in (10,1):
                transitions=[]
                for j in range(13 if scale==10 else 10):
                    part=lambda ch:ord(ch)//10 if scale==10 else ord(ch)%10
                    group=seq("".join(c for c in alphabet+"|" if part(c)==j))
                    if j==part(" "):group.append(sep)
                    if group:
                        key=(scale,j)
                        if key not in steps:
                            steps[key]=single(symbols,[symbols[((multiplier if scale==10 else 1)*k+scale*j)%modulus] for k in range(modulus)])
                        transitions.append((group,steps[key]))
                chain([rule([raw]*i+[group],symbols,[],idx) for group,idx in transitions])
        continue
    transitions=[]
    for j in range(modulus):
        group=seq(''.join(c for c in alphabet+'|' if (ord(c) ^ (ord(c)>>3))%modulus==j))
        if j==(32 ^ 4)%modulus:group.append(sep)
        if group:
            idx=single(symbols,[symbols[PERM[k]^j] for k in range(modulus)])
            transitions.append((group,idx))
    for i in range(T+P+8):
        ctx=[raw]*i
        chain([rule(ctx+[group] if reverse else [],symbols,[] if reverse else ctx+[group],idx)
               for group,idx in transitions])
# Make an independent copy of the reverse state at the front of the run.
# It seeds every parity writer. The semicolon already knows this value.
multiple=otb.buildMultipleSubstSubtable
lookup([multiple({x:[seeds[0],x] for x in states})],True)
seed_steps={}
for i in reversed(range(T+P+8)):
    for scale in (10,1):
        transitions=[]
        for k in range(13 if scale==10 else 10):
            part=lambda ch:ord(ch)//10 if scale==10 else ord(ch)%10
            group=seq(''.join(c for c in alphabet+'|' if part(c)==k))
            if k==part(' '):group.append(sep)
            if group:
                key=(scale,k)
                if key not in seed_steps:
                    seed_steps[key]=single(seeds,[seeds[((17 if scale==10 else 1)*v+scale*k)%H] for v in range(H)])
                transitions.append(rule([],seeds,[states]+[raw]*i+[group],seed_steps[key]))
        chain(transitions)
# A second semicolon requests a different partition and a different reader.
# Consume it before field assignment. The pipeline bytes stay unchanged.
alternate=single(states,[states[b^4] for b in range(B)])
chain([rule([],states,[raw]*i+[hashes,end],alternate) for i in range(10,T+P+9)])
lookup([otb.buildLigatureSubstSubtable({(h,end):h for h in hashes})],True)
# Compress the separator before striping so adjacent payloads rarely share slots.
chain([rule([],sep,seq('| grep ')+[arg]*m+[hashes[k::2]],
            liga([sep]+seq('| grep '),markers[2*(m-1)+k]))
       for m in range(1,P+1) for k in range(2)])
payload=arg+markers
adds={}
for j in range(R):
    lookup([multiple({x:[par[h%Q],x] for h,x in enumerate(seeds)})],True)
    for i in range(j,T+P+1,R):
        for scale in (10,1):
            transitions=[]
            for k in range(13 if scale==10 else 10):
                part=lambda ch:ord(ch)//10 if scale==10 else ord(ch)%10
                group=seq(''.join(c for c in alphabet if part(c)==k))
                if group:
                    delta=scale*k
                    if delta not in adds:
                        adds[delta]=single(par,[par[(v+delta)%Q] for v in range(Q)])
                    transitions.append(rule([],par,[seeds,states]+[payload]*i+[group],adds[delta]))
            chain(transitions)
    chain([rule([],par,[seeds,states[b]],single(par,parities[b][j])) for b in range(B)])
# Mirror the text length, offset by the reader key modulo 127.
lookup([multiple({x:[par[h%Q],x] for h,x in enumerate(seeds)})],True)
for n in range(1,T+1):
    if n not in adds:adds[n]=single(par,[par[(v+n)%Q] for v in range(Q)])
chain([rule([],par,[seeds,states]+[arg]*n+[markers],adds[n]) for n in range(1,T+1)])
chain([rule([],par,[seeds,states[b]],single(par,parities[b][R])) for b in range(B)])
for b in range(B):
    prev=states[b]
    for dest in fields[b][:T]:
        chain([rule([prev],arg,[],single(arg,dest))])
        prev=dest
    chain([rule([cls],markers,[],single(markers,names))
        for cls,names in zip(fields[b][:T],divs[b])])
    prev=sum(divs[b],[])
    for dest in fields[b][T:]:
        chain([rule([prev],arg,[],single(arg,dest))])
        prev=dest
    # Spread readers even for workloads with a fixed query length. The
    # modulo-12 shift depends on the length of the actual text argument.
    final=[single(hashes,rs) for rs in readers[b]]
    for m in range(1,P+1):
        chain([rule(fields[b][T:T+m][::-1]+[sum(divs[b][r::6],[])],hashes,[],
                    final[(m-1+2*(r+1))%P]) for r in range(6)])
single([sep],[space],True)
f.recalcTimestamp=False
f['head'].fontRevision=1.8
f['head'].created=f['head'].modified=base['head'].created
path=here/'Witness18.ttf'
fb.save(path)
print(len(glyphs),'glyphs,',path.stat().st_size,'bytes',len(lookups),'lookups')
