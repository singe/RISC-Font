"""Force repeated rasterizer loads even for glyphs the widget could cache."""
from pathlib import Path
import sys,json,subprocess
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from bits import rows
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
def shape(s):
    return json.loads(subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',s]))
ids=shape('$inc;'*99+'$get;')
conflict=shape('$add7;')[0]
assert len(ids)==len(set(ids))==100
with Session(here/'Pulse19.ttf') as session:
    print('FreeType',session.version)
    def verify(gid,text):
        check(load(session.face,gid,128))
        slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
        pts=slot.outline.points
        assert slot.outline.n_points==280
        actual=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,280,4)]
        expected=[bool(row & (16>>c)) for ch in text for row in rows(ord(ch)) for c in range(5)]
        assert actual==expected,(gid,text)
    verify(ids[1],'!!')
    for i,gid in enumerate(ids[:-1]):
        for _ in range(3):verify(gid,'%02X'%(i+1))
    for i in reversed(range(99)):verify(ids[i],'%02X'%(i+1))
    verify(conflict,'!!')
    verify(ids[-1],'63')
    print('PASS 99 increments loaded three times each, reverse replay, conflict and out-of-order checks, final read 63 hex')
