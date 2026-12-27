from pathlib import Path
import sys,subprocess,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from bits import rows
from layout import prompts,sheet,STOP
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
abc={tuple(rows(c)):chr(c).upper() for c in range(126,31,-1)}
def shape(cmds,positions=None,full=False):
    if positions is None:positions=list(range(len(cmds)))
    lines=[prompts[i]+cmd+';'+STOP+''.join(sheet[i+1:i+5]) for i,cmd in zip(positions,cmds,strict=True)]
    raw=subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',*lines],text=True)
    out=[json.loads(line) for line in raw.splitlines()]
    assert len(out)==len(cmds) and all(len(a)==len(c)*2+3+2*min(4,99-i) for a,c,i in zip(out,cmds,positions))
    if full:return out
    return [g[:len(c)*2+2] for c,g in zip(cmds,out)]
def run(session,group,command=None):
    for gid in group:check(load(session.face,gid,128))
    slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
    pts=slot.outline.points
    assert slot.outline.n_points==22465,slot.outline.n_points
    bits=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,22400,4)]
    t=''.join(abc.get(tuple(sum((16>>k)*bits[i+5*r+k] for k in range(5)) for r in range(7)),'?') for i in range(0,5600,35))
    if command is not None:
        assert t[128:]==('$ '+command.upper()).ljust(32),(command,t[128:])
        assert pts[22400].y==1
    return '\n'.join(t[i:i+32].rstrip() for i in range(0,128,32)).rstrip()
def row(session,gid):
    check(load(session.face,gid,128))
    outline=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents.outline
    assert outline.n_points==4480
    pts=outline.points
    bits=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,4480,4)]
    return ''.join(abc.get(tuple(sum((16>>k)*bits[i+5*r+k] for k in range(5)) for r in range(7)),'?') for i in range(0,1120,35)).rstrip()
