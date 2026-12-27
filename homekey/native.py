"""Inspect actual glyph IDs from Qt and hinted outlines from system FreeType."""
from pathlib import Path
import json,subprocess,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from bits import rows
from layout import PREFIX,STOP,markers,H
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
def shape(*texts):
    raw=subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',*texts],text=True)
    return [json.loads(line) for line in raw.splitlines()]
def parts(commands):
    text=PREFIX+''.join(c+';' for c in commands)+STOP+markers
    ids=shape(text)[0]
    a=1;groups=[]
    for c in commands:
        b=a+3*len(c)+1
        groups.append(ids[a:b])
        a=b
    assert len(ids)==a+2+H,(len(ids),a+2+H)
    return groups,ids[-H:]
def outline(session,gids):
    for gid in gids:check(load(session.face,gid,128))
    return C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents.outline
def run(session,group):
    o=outline(session,group)
    assert o.n_points==16384
    return o.points[0].y==1
def row(session,gid):
    o=outline(session,[gid])
    assert o.n_points==4480
    pts=o.points
    bits=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,4480,4)]
    return ''.join(abc.get(tuple(sum((16>>k)*bits[i+5*r+k] for k in range(5)) for r in range(7)),'?') for i in range(0,1120,35)).rstrip()
