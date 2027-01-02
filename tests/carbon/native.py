"""Inspect actual glyph IDs from Qt and hinted outlines from system FreeType."""
from repo_paths import CARBON, TESTS
from pathlib import Path
import json,subprocess,sys,os
here=CARBON
# Carbon clips old input on submission. Copy clips only while drafting.
current_editor = os.environ.get('TEST_FAMILY') == 'RISC Font'
test_font = Path(os.environ['COMMON_FONT']) if current_editor else here/'Carbon136.ttf'
sys.path.insert(0,str(here.parent))
from terminal.render import C,P,Session,fn,check,FaceRec,Slot
from font.alphabet import rows
from font.layout import BAND,CELLS,TILES,PREFIX,STOP,markers,H,BULK,WINDOW,EXTRA,POINTS,W
if current_editor:from font.layout import EDITOR_EXTRA as EXTRA
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
def shape(*texts):
    raw=subprocess.check_output([TESTS/'carbon/with-font','/usr/bin/python3',TESTS/'carbon/shape.py',*texts],text=True)
    return [json.loads(line) for line in raw.splitlines()]
STEP=TILES+2
SLOTS=STEP*H
def parts(commands):
    # Ask Qt for every normal prefix as well as one unabridged import.
    texts=[]
    stream=''
    for c in commands:
        stream+=c+';'
        texts.append(PREFIX+stream+STOP+markers)
    results=shape(BULK+stream+STOP+markers,*texts)
    full=results[0]
    groups=[];pos=1;chunks=[]
    for i,(cmd,ids) in enumerate(zip(commands,results[1:],strict=True),1):
        length=5*len(cmd)+(len(cmd)+W-1)//W+5+EXTRA
        groups.append(full[pos:pos+length])
        pos+=length
        for j in range(0,len(cmd),W):
            k=j//W*(5*W+1)
            chunks.append(groups[-1][k:None if j+W>=len(cmd) else k+5*W+1])
        if current_editor:
            assert ids[1:-SLOTS-3]==full[1:pos],(i,cmd)
            continue
        start=1+int(len(chunks)>WINDOW)
        assert ids[start:-SLOTS-2]==sum(chunks[-WINDOW:],[]),(i,cmd)
    assert len(full)==pos+2+int(current_editor)+SLOTS and full[-SLOTS:]==results[-1][-SLOTS:]
    return groups,full[-SLOTS:]
def outline(session,gids):
    for gid in gids:check(load(session.face,gid,128))
    return C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents.outline
def run(session,group):
    for gid in group:
        o=outline(session,[gid])
        if o.n_points==POINTS and o.points[0].y!=1:return False
    assert o.n_points==POINTS
    return True
def tile(session,gid):
    o=outline(session,[gid])
    if o.n_points==0:return " "*(BAND*CELLS)
    assert o.n_points==140*BAND*CELLS
    pts=o.points
    bits=[len({pts[i+j].y for j in range(4)})>1 for i in range(0,140*BAND*CELLS,4)]
    return ''.join(abc.get(tuple(sum((16>>k)*bits[i+5*r+k] for k in range(5)) for r in range(7)),'?') for i in range(0,35*BAND*CELLS,35))

def display(session,screen):
    result=[]
    for i in range(0,SLOTS,STEP*BAND):
        group=screen[i+1:i+1+TILES]
        for k in range(i,min(i+STEP*BAND,SLOTS),STEP):
            assert screen[k+1:k+1+TILES]==group
        tiles=[tile(session,gid) for gid in group]
        result.extend(''.join(t[j:j+CELLS] for t in tiles).rstrip() for j in range(0,CELLS*BAND,CELLS))
    return result[:H]
