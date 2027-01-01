"""Can two independent hinted glyphs exchange a byte via WS/RS here?"""
import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from terminal.render import C,Session,load,FaceRec,Slot,check
from font.ttasm import Emitter,read
from fontTools.ttLib import TTFont
with tempfile.TemporaryDirectory() as tmp:
    f=TTFont(Path(__file__).with_name('RISC-Font-v1.4.ttf'))
    for ch in 'AB':
        g=Emitter()
        if ch=='A':g.ws(0,777)
        g.code.append(0)
        g.put(0,read(0),'SCFS')
        f['glyf'][f.getBestCmap()[ord(ch)]].program=g.program()
    file=Path(tmp)/'probe.ttf'
    f.save(file)
    with Session(file) as face:
        print('FreeType',face.version)
        for ch in 'BABAB':
            check(load(face.face,ord(ch),128))
            slot=C.cast(C.cast(face.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
            print(ch,slot.outline.points[0].y)
