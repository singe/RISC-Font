"""Controlled first-load replay. Directly inspect the RAM supplied to the guest."""
from pathlib import Path
import sys,tempfile,json,subprocess,collections,random
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from render import C,P,Session,fn,check,FaceRec,Slot
from fontTools.ttLib import TTFont
from ttasm import Emitter,read
load=fn('FT_Load_Glyph',C.c_int,P,C.c_uint,C.c_int32)
font=TTFont(here/'Witness18.ttf',recalcBBoxes=False,recalcTimestamp=False)
prog=font['fpgm'].program
src=bytes(prog.getBytecode())
assert src[-4:]==bytes([176,48,43,45])
# Save pre-correction bytes in unused storage in this diagnostic copy.
base=font['maxp'].maxStorage
font['maxp'].maxStorage+=36
pre=Emitter()
for i in range(36):pre.ws(base+i,read(8+i))
tag=Emitter()
tag.put(read(76).and_(read(60).gt(0)),'IF')
needle=bytes(tag.code)
assert src.count(needle)==1
src=src.replace(needle,bytes(pre.code)+needle)
g=Emitter()
g.code.append(0)
for i in range(86):g.put(i,read(256+0x5400+i),'SCFS')
g.put(86,read(65),'SCFS',87,1234,'SCFS')
for i in range(36):g.put(100+i,read(base+i),'SCFS')
prog.fromBytecode(src[:-1]+bytes(g.code)+src[-1:])
def quote(s):return ''.join(('\\' if c in " \\\"'$&<>" else '')+c for c in s)
def replay(path,seed):
    cases=json.loads((here/'cases.json').read_text())
    if seed:random.Random(seed).shuffle(cases)
    lines=['$echo '+s+' | grep '+p+';' for s,p in cases]
    shapes=subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',*lines],text=True).splitlines()
    assert len(shapes)==len(cases)
    counts=collections.Counter()
    seen=set()
    with Session(path) as session:
        for (s,p),ids in zip(cases,shapes):
            ids=json.loads(ids)
            assert len(ids)==len(s)+len(p)+21
            cached=ids[-1] in seen
            for gid in ids:
                if gid not in seen:check(load(session.face,gid,128))
                seen.add(gid)
            if cached:
                counts['cached reader']+=1
                continue
            slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
            points=slot.outline.points
            assert (points[86].y,points[87].y)==(1,1234),(s,p,points[86].y,points[87].y)
            expected=('echo '+quote(s)+' | grep '+quote(p)).encode()
            data=bytes(points[i].y for i in range(86)).split(b'\0')[0]
            before=bytes(points[100+i].y for i in [*range(len(s)),*range(24,24+len(p))])
            if data==b'echo [STALE]':counts['rejected']+=1
            elif data!=expected:
                counts['wrong bytes']+=1
                print('MISMATCH',expected,data)
            else:
                changed=sum(x!=y for x,y in zip(before,(s+p).encode()))
                counts['repaired' if changed else 'intact']+=1
                counts['bytes corrected']+=changed
    print('order',seed,dict(counts))
def inject(path):
    """Fresh faces isolate one deliberately omitted set of glyph loads each."""
    s,p='abcdefghijklmnopqrstuvwx','mnopqrstuvwx'
    expected=('echo '+s+' | grep '+p).encode()
    ids=json.loads(subprocess.check_output([here/'with-font','/usr/bin/python3',here/'shape.py',
                                           '$'+expected.decode()+';'],text=True))
    assert len(ids)==57
    # 16 parity glyphs, length mirror, seed, bank, 24 text writers, length, 12 pattern writers, reader.
    data=[*range(19,43),*range(44,56)]
    def try_skipping(skip):
        with Session(path) as session:
            for j,gid in enumerate(ids):
                if j not in skip:check(load(session.face,gid,128))
            slot=C.cast(C.cast(session.face,C.POINTER(FaceRec)).contents.glyph,C.POINTER(Slot)).contents
            points=slot.outline.points
            assert (points[86].y,points[87].y)==(1,1234)
            return bytes(points[i].y for i in range(86)).split(b'\0')[0]
    assert try_skipping({43})==expected
    for i in data:assert try_skipping({i})==expected,i
    assert try_skipping(set(data[:16]))==expected
    assert try_skipping({19,35})==b'echo [STALE]'
    assert try_skipping({0,19})==b'echo [STALE]'
    print('PASS length mirror, 36 individual omissions, 16 simultaneous omissions in distinct stripes and two rejection controls')
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'trace.ttf'
    font.save(path)
    for seed in range(4):replay(path,seed)
    inject(path)
