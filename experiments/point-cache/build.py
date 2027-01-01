from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from font.ttasm import Emitter
f=TTFont('experiments/editor/RISC-Font-v1.4.ttf')
f['maxp'].maxTwilightPoints=8
del f['GSUB']
for ch in 'ABCDEFGHI':
    g=Emitter();g.code.append(0)
    g.put(0,'SZP2')
    if ch in 'AC':
        g.put(0,640 if ch=='A' else 1280,'SCFS')
    for i in range(4):
        g.put(i,0,'SZP2',0);g.code.append(0x46);g.put(1,'SZP2',256 if i in [1,2] else 0,'ADD','SCFS')
    p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((0,100));p.lineTo((200,100));p.lineTo((200,0));p.closePath()
    n=f.getBestCmap()[ord(ch)]
    f['glyf'][n]=p.glyph();f['glyf'][n].program=g.program()
f.save('/tmp/tw/RISC-Font-v1.4.ttf')
