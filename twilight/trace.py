"""Read the guest input after launch via extra outline points in a temporary test copy."""
import sys,tempfile,subprocess,os,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from fontTools.ttLib import TTFont
from ttasm import Emitter,read
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
font=TTFont(here/'RISC-Font-v1.5-Twilight.ttf')
assert 'fvar' not in font and 'Wasm' not in font
for name in font.getGlyphOrder():
    if not name.startswith('run'):continue
    g=Emitter()
    g.code=list(font['glyf'][name].program.getBytecode())
    assert g.code[-3:]==[176,48,43]
    # Export actual bytes at MEM + INPUT, plus STOP and a completion sentinel.
    g.code.append(0)
    for i in range(86):g.put(i,read(256+0x5400+i),'SCFS')
    g.put(86,read(65),'SCFS',87,1234,'SCFS')
    font['glyf'][name].program=g.program()
    font['maxp'].maxSizeOfInstructions=max(font['maxp'].maxSizeOfInstructions,len(g.code))
cases=[('abc def','bc'),('acb def','bc'),('banana','an'),('AbCd','bC'),
       ('something completely new','completely'),('a   b','  '),
       ('abcdefghijklmnopqrstuvwx','mnopqrstuvwx'),('C++ $5 & >',' $5')]
alphabet=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|')
cases.extend(('x'+c+'y',c) for c in alphabet)
def quote(s):return ''.join(('\\' if c in " \\\"'$&<>" else '')+c for c in s)
lines=['$echo '+s+' | grep '+p+';' for s,p in cases]
shapes=subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',*lines],text=True).splitlines()
assert len(shapes)==len(cases)
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'trace.ttf'
    font.save(path)
    with Session(path) as session:
        print('FreeType',session.version)
        for (s,p),ids in zip(cases,shapes):
            ids=json.loads(ids)
            names=[font.getGlyphName(i) for i in ids]
            assert sum(n.startswith('run') for n in names)==1 and names[-1].startswith('run')
            for gid in ids:check(load(session.face,gid,128))
            slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
            points=slot.outline.points
            assert (points[86].y,points[87].y)==(1,1234),(s,p,points[86].y,points[87].y)
            expected='echo '+quote(s)+' | grep '+quote(p)
            data=bytes(points[i].y for i in range(len(expected)+1))
            assert data==expected.encode()+b'\0',(s,p,data)
            if len(s)>3: print(repr(data))
    print('PASS',len(cases),'single-reader runs with exact shell-escaped guest input, NUL and EBREAK')
