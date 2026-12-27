"""Replay Qt glyph IDs directly through FreeType, without a glyph cache."""
from pathlib import Path
import sys,json,subprocess
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from bits import rows
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
cases=json.loads((here/'cases.json').read_text())
lines=['$echo '+s+' | grep '+p+';' for s,p in cases]
shapes=subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',*lines],text=True).splitlines()
assert len(shapes)==len(cases)
with Session(here/'Witness18.ttf') as session:
    print('FreeType',session.version)
    for (s,p),ids in zip(cases,shapes):
        ids=json.loads(ids)
        assert len(ids)==len(s)+len(p)+21
        for gid in ids:check(load(session.face,gid,128))
        slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
        pts=slot.outline.points
        assert slot.outline.n_points==32*35*4+36*7*4
        actual=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,4480,4)]
        expected=[bool(row & (16>>c)) for ch in (s if p in s else '').ljust(32) for row in rows(ord(ch)) for c in range(5)]
        assert actual==expected,(s,p)
    print('PASS',len(cases),'uncached glyph sequences and output contours')
