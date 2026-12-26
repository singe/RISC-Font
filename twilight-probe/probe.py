from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from ttasm import Emitter
from pathlib import Path
from copy import deepcopy
f=TTFont('editor/RISC-Font-v1.4.ttf')
del f['GSUB']
f['maxp'].maxTwilightPoints=32
alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
cmap=f.getBestCmap()
def add(name,glyph,prog,width=(0,0)):
    f.setGlyphOrder(f.getGlyphOrder()+[name])
    f['glyf'][name]=glyph
    f['hmtx'][name]=width
    glyph.program=prog.program()
def names(s):return ' '.join(cmap[ord(c)] for c in s)
fea=['@alpha = ['+names(alphabet)+'];']
def wrap(tag,rules):
    fea.append('lookup '+tag+' { '+rules+' } '+tag+';')
lookups=[]
for bank in range(2):
    prev='start'+str(bank)
    layout='echo ?????? | grep ??'
    wrap(prev,'sub '+names('$' if bank==0 else '#')+"' "+' '.join('@alpha' if c=='?' else names(c) for c in layout+';')+' by '+prev+';')
    lookups.append(prev)
    add(prev,TTGlyphPen(None).glyph(),Emitter())
    for i,c in enumerate(layout):
        src=alphabet if c=='?' else c
        label='p%d_%d'%(bank,i)
        dest=[]
        for ch in src:
            name=label+'x'+str(ord(ch))
            pen=TTGlyphPen(None);pen.moveTo((0,0));pen.lineTo((0,50));pen.closePath()
            g=Emitter();g.code.append(0);g.put(0,'SZP2',i,ord(ch),'SCFS')
            add(name,pen.glyph(),g)
            dest.append(name)
        fea.append('@'+label+' = ['+' '.join(dest)+'];')
        wrap(label,'sub '+prev+' ['+names(src)+"]' by @"+label+';')
        prev='@'+label
        lookups.append(label)
    g=Emitter();g.code.append(0);g.put(32,0,'SZP2')
    for i in reversed(range(len(layout))):
        g.put(i);g.code.append(0x46)
    g.put(1,'SZP2',len(layout));g.call(48)
    out='run'+str(bank)
    add(out,deepcopy(f['glyf']['cmd0000']),g,f['hmtx']['cmd0000'])
    wrap(out,'sub '+prev+" uni003B' by "+out+';')
    lookups.append(out)
fea.append('feature rlig { '+' '.join('lookup '+x+';' for x in lookups)+' } rlig;')
addOpenTypeFeaturesFromString(f,'\n'.join(fea))
f.save(Path(__file__).with_name('RISC-Font-v1.4.ttf'))
