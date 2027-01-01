"""Compare GSUB-selected static composite components and child-to-parent points."""
import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from terminal.render import C,Session,load,FaceRec,Slot,check
from font.ttasm import Emitter,Expr
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
with tempfile.TemporaryDirectory() as tmp:
    f=TTFont(sys.argv[1])
    glyf=f['glyf']
    for ch in 'AB':
        pen=TTGlyphPen(None);pen.moveTo((0,0));pen.lineTo((0,50));pen.closePath()
        g=Emitter();g.code.append(0);g.put(0,ord(ch),'SCFS')
        name=f.getBestCmap()[ord(ch)]
        glyf[name]=pen.glyph();glyf[name].program=g.program()
    for ch,pair in [('X','AB'),('Y','BA')]:
        pen=TTGlyphPen(glyf)
        for c in pair:pen.addComponent(f.getBestCmap()[ord(c)],(1,0,0,1,0,0))
        g=Emitter();g.code.append(0)
        for i in (0,2):g.put(i+1,i,Expr([0x46]),100,'ADD','SCFS')
        name=f.getBestCmap()[ord(ch)]
        glyf[name]=pen.glyph();glyf[name].program=g.program()
    file=Path(tmp)/'test.ttf';f.save(file)
    with Session(file) as face:
        print('FreeType',face.version)
        for ch in 'XY':
            check(load(face.face,ord(ch),128))
            slot=C.cast(C.cast(face.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
            print(ch,[slot.outline.points[i].y for i in range(4)])
