"""Chrome Type. Reuse the v1.36.1 guest, disk and character routines verbatim."""
from pathlib import Path
import copy, sys
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'carbon'),str(here.parent)]
from codec128 import BOOK,packed
from ttasm import Emitter,read,ex
from disk import pt
from layout import W,POINTS

source=here.parent/'copy'/'Copy1361.ttf'
release=here/'ChromeType1362.ttf'
# These are input spellings only. Every submission goes through FDEF 51.
commands=('fsck','df','ls','true','false','status','fsck x','stat a','echo hi')
S,L=63864,63865
ROWS=2+3*W
COLS,HEIGHT=24,3
DOTS=140
TILE=8

def program(word,initial):
    g=Emitter()
    g.code.append(0) # SVTCA y
    g.put(0,'SZP2')
    # Distinct glyphs can share one FreeType face. This edition is a
    # single submission on a fresh disk, with no previous journal rows.
    g.put(0,0,'SCFS',1,0,'SCFS')
    for index,value in initial:
        g.put(index,value,'SCFS')
    for i,c in enumerate(word.encode('ascii')):
        g.put(2+3*i,5,'SCFS',3+3*i,packed(BOOK[c]),'SCFS')
    g.ws(S,0)
    g.ws(L,len(word))
    g.call(51)
    # Point zero carried the reader's acknowledgement. Restore its
    # original height from the adjacent bottom vertex of the first dot.
    g.put(1,'SZP2',0,pt(1),'SCFS')
    # Gather the actual journal words before switching back to glyph
    # coordinates. The most recent header is followed by the output.
    g.put(0,'SZP2')
    def fetch(r):
        for i in range(COLS//2):
            v=pt(ROWS+(pt(1)-1-r).mod(256).mul(16)+i)
            g.ws(128+r*COLS+2*i,v.mod(256))
            g.ws(129+r*COLS+2*i,v.q(256))
    for r in range(HEIGHT):
        g.iff(pt(1).gt(r),lambda:fetch(r),
              lambda:[g.ws(128+r*COLS+j,0) for j in range(COLS)])
    g.put(1,'SZP2',0,'SCANCTRL',96,'MPPEM',327680,'MUL',64000,'DIV','WS')
    for i in range(COLS*HEIGHT):
        g.ws(97,i*DOTS)
        g.ws(98,read(128+i))
        g.iff(read(98).gt(32).and_(read(98).lt(127)),lambda:g.call(read(98)+21))
    return g.program()

def build(path=release,initial=()):
    base=TTFont(source)
    cmap=base.getBestCmap()
    glyphs={}
    metrics={}
    def take(name,old):
        glyphs[name]=copy.copy(base['glyf'][old])
        metrics[name]=base['hmtx'][old]
        return name
    take('.notdef','.notdef')
    chars={c:take(f'uni{c:04X}',cmap[c]) for c in range(32,127)}
    # The only 8-cell simple tile in the source. Selecting by geometry
    # avoids depending on numerical glyph IDs in the compiled Qt font.
    candidates=[name for name,(width,lsb) in base['hmtx'].metrics.items()
                if width==TILE*600 and lsb==20 and not base['glyf'][name].isComposite()]
    tile,=candidates
    take('cells',tile)
    assert len(glyphs['cells'].coordinates)==TILE*DOTS
    # Preserve the input reader's native point budget for the twilight
    # block store. The extra contour has zero area.
    n=POINTS-COLS*HEIGHT*DOTS
    p=TTGlyphPen(None)
    p.moveTo((20,0))
    for i in range(1,n):p.lineTo((20,20 if i==n-1 else 0))
    p.closePath()
    glyphs['reserve']=p.glyph()
    metrics['reserve']=(0,20)
    p=TTGlyphPen(glyphs)
    for r in range(HEIGHT):
        for t in range(COLS//TILE):
            p.addComponent('cells',(1,0,0,1,t*TILE*600,-r*1000))
    p.addComponent('reserve',(1,0,0,1,0,0))
    screen=p.glyph()
    # Fold one character at a time. Blink can retain shaped text to the
    # left of an edit. Keep each live prefix together in a single cluster.
    # A suffix (e.g. ls inside false) must not start a second command.
    letters=sorted({word[0] for word in commands})
    prefixes={c:take('lead'+str(ord(c)),cmap[ord(c)]) for c in letters}
    all_chars=' '.join(list(chars.values())+list(prefixes.values()))
    start=' '.join(chars[ord(c)] for c in letters)
    lead=' '.join(prefixes[c] for c in letters)
    anchor=(f'@any=[{all_chars}]; @start=[{start}]; @lead=[{lead}]; '
            "lookup anchorStart { ignore sub @any @start'; sub @start' by @lead; } anchorStart;")
    stages={}
    for k,word in enumerate(commands):
        for i in range(2,len(word)+2):
            prefix=(word+';')[:i]
            if prefix in prefixes:continue
            if prefix.endswith(';'):
                name=f'run{k}'
                glyphs[name]=copy.copy(screen)
                glyphs[name].program=program(word,initial)
                metrics[name]=(COLS*600,20)
            else:
                name=f'draft{len(prefixes)}'
                p=TTGlyphPen(glyphs)
                for j,c in enumerate(prefix):
                    if c!=' ':p.addComponent(chars[ord(c)],(1,0,0,1,600*j,0))
                glyphs[name]=p.glyph()
                metrics[name]=(600*i,20)
            prefixes[prefix]=name
            stages.setdefault(i,[]).append(f'sub {prefixes[prefix[:-1]]} {chars[ord(prefix[-1])]} by {name};')
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(chars)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=800,descent=-200)
    fb.setupNameTable(dict(familyName='RISC Font Chrome Type',styleName='Regular',
        fullName='RISC Font Chrome Type Regular',psName='RISCFontChromeType-Regular',
        uniqueFontIdentifier='RISCFontChromeType-1362',version='Version 1.362'))
    fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
    fb.setupPost()
    fb.setupMaxp()
    f=fb.font
    # Keep GSUB byte-identical whether or not uharfbuzz is installed.
    f.cfg["fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER"]=False
    for tag in ('maxp','prep','fpgm'):f[tag]=base[tag]
    f['maxp'].maxSizeOfInstructions=max(len(g.program.getBytecode()) for g in glyphs.values() if hasattr(g,'program'))
    rules='\n'.join(f'lookup step{i} {{ ' + ' '.join(stages[i]) + f' }} step{i};' for i in sorted(stages))
    addOpenTypeFeaturesFromString(f,'languagesystem DFLT dflt; languagesystem latn dflt; feature rlig {\n'+anchor+'\n'+rules+'\n} rlig;')
    f.recalcTimestamp=False
    f['head'].fontRevision=1.362
    f['head'].created=f['head'].modified=base['head'].created
    fb.save(path)
    check=TTFont(path)
    for tag in ('fpgm','prep'):
        assert check.getTableData(tag)==base.getTableData(tag)
    print(path.name,len(glyphs),path.stat().st_size)

if __name__=='__main__':build()
