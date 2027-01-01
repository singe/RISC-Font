"""Build the Twilight experiment from v1.4's ROM, hint functions and outlines."""
from pathlib import Path
import sys
from copy import deepcopy
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent))
from font.ttasm import Emitter, Expr

TEXT,PAT=24,12
BANKS=range(7)
ALPHABET=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|')
base=TTFont(HERE.parent.parent/'editor/RISC-Font-v1.4.ttf')
launch=base['maxp'].maxFunctionDefs-1
assert launch==48
cmap={k:v for k,v in base.getBestCmap().items() if k<128}
keep=['.notdef',*cmap.values(),'row']
glyphs={k:base['glyf'][k] for k in keep}
metrics={k:base['hmtx'][k] for k in keep}
def seq(s):return ' '.join(cmap[ord(c)] for c in s)

def writer(name,slot,value):
    # Zero advance and zero ink, but a real contour to invoke the hinter.
    pen=TTGlyphPen(None)
    pen.moveTo((0,0))
    # Two-point contours lost writes to high slots in the tested renderer.
    # Keep enough collinear points for the highest slot used here.
    for y in range(1,41): pen.lineTo((0,y))
    pen.closePath()
    g=Emitter()
    g.code.append(0)  # SVTCA[y]
    g.put(0,'SZP2',slot,value,'SCFS')
    glyphs[name]=pen.glyph()
    glyphs[name].program=g.program()
    metrics[name]=(0,0)

def reader(name,m):
    # v1.4 launch ABI is column count, reversed command, byte count.
    g=Emitter()
    g.code.append(0)
    g.put(32,0,'SZP2')
    def point(i):return Expr([0xb0,i,0x46])  # PUSHB, GC[0]
    def emit(i):
        byte=point(i)
        g.put(byte)
        special=byte.eq(32)
        for ch in "\\\"'$&<>":
            special=special.or_(byte.eq(ord(ch)))
        g.iff(special,lambda:g.put(92))
    for j in reversed(range(m)):
        emit(TEXT+j)
    g.put(*b' perg | ')
    length=point(TEXT+PAT)
    for i in reversed(range(TEXT)):
        g.iff(length.gt(i),lambda:emit(i))
    g.put(*b' ohce','DEPTH',1,'SUB',1,'SZP2')
    g.call(launch)
    glyphs[name]=deepcopy(base['glyf']['cmd0000'])
    glyphs[name].program=g.program()
    metrics[name]=base['hmtx']['cmd0000']

fea=['languagesystem DFLT dflt; languagesystem latn dflt;',
     '@arg = ['+seq(ALPHABET)+'];']
calls=[]
def lookup(name,rules,active=True):
    fea.append('lookup '+name+' { '+' '.join(rules)+' } '+name+';')
    if active:calls.append('lookup '+name+';')

# Mark a possible separator without consuming any text. Restore if unused.
glyphs['sep']=deepcopy(glyphs[cmap[32]])
metrics['sep']=metrics[cmap[32]]
lookup('suffix',["sub uni0020' "+seq('| grep ')+' '+'@arg '*m+"uni003B by sep;" for m in range(1,PAT+1)])

for bank in BANKS:
    name='start%d'%bank
    glyphs[name]=TTGlyphPen(None).glyph()
    metrics[name]=(0,0)
fea.append('@states = ['+' '.join('start%d'%x for x in BANKS)+'];')
lookup('head',['sub '+seq('$echo ')+' by start0;'],False)
lookup('accept',["sub uni0024' lookup head "+seq('echo ')+' '+'@arg '*n+'sep;' for n in range(1,TEXT+1)])
raw=ALPHABET+'|'
fea.append('@raw = ['+seq(raw)+' sep];')
for k in BANKS:
    group=seq(''.join(x for x in raw if ord(x)%7==k))+(' sep' if k==32%7 else '')
    fea.append('@class%d = ['%k+group+'];')
    lookup('step%d'%k,['sub start%d by start%d;'%(j,(3*j+k)%7) for j in BANKS],False)
for i in range(TEXT+8+PAT):
    lookup('digit%d'%i,["sub @states' lookup step%d "%k+'@raw '*i+'@class%d;'%k for k in BANKS])
for bank in BANKS:
    start='start%d'%bank
    def field(tag,limit,offset,prev):
        for i in range(limit):
            label=tag+str(bank)+'s'+str(i)
            names=[]
            for c in ALPHABET:
                n=label+'x'+str(ord(c))
                writer(n,offset+i,ord(c))
                names.append(n)
            fea.append('@'+label+' = ['+' '.join(names)+'];')
            lookup(label,["sub "+prev+" @arg' by @"+label+";"])
            prev='@'+label
            yield prev
    texts=list(field('txt',TEXT,0,start))
    dividers=[]
    for n,cls in enumerate(texts,1):
        label='split%dn%d'%(bank,n)
        writer(label,TEXT+PAT,n)
        lookup(label,['sub sep '+seq('| grep ')+' by '+label+';'],False)
        dividers.append(label)
    lookup('divide%d'%bank,["sub "+cls+" sep' lookup "+name+";" for cls,name in zip(texts,dividers)])
    fea.append('@div%d = ['%bank+' '.join(dividers)+'];')
    pats=list(field('pat',PAT,TEXT,'@div%d'%bank))
    ends=[]
    for m,cls in enumerate(pats,1):
        name='run%dn%d'%(bank,m)
        reader(name,m)
        ends.append("sub "+cls+" uni003B' by "+name+";")
    lookup('finish%d'%bank,ends)
lookup('restore',['sub sep by uni0020;'])
fea.append('feature rlig { '+' '.join(calls)+' } rlig;')

fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs))
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=900,descent=-200)
fb.setupNameTable(dict(familyName='RISC Font AutoBank',styleName='Regular',
    fullName='RISC Font AutoBank Regular',uniqueFontIdentifier='RISCFontAutoBank-v15',
    psName='RISCFontAutoBank-Regular',version='Version 1.500'))
fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
fb.setupPost()
fb.setupMaxp()
f=fb.font
for tag in ['fpgm','prep']: f[tag]=base[tag]
for attr in ['maxStorage','maxFunctionDefs','maxStackElements','maxZones']:
    setattr(f['maxp'],attr,getattr(base['maxp'],attr))
f['maxp'].maxTwilightPoints=TEXT+PAT+1
f['maxp'].maxSizeOfInstructions=max(len(g.program.getBytecode()) for g in glyphs.values() if hasattr(g,'program'))
addOpenTypeFeaturesFromString(f,'\n'.join(fea))
f.recalcTimestamp=False
f['head'].fontRevision=1.5
f['head'].created=f['head'].modified=base['head'].created
path=HERE/'AutoBank.ttf'
fb.save(path)
print(len(glyphs),'glyphs,',path.stat().st_size,'bytes')
