"""RISC.ttf v1.0: compiler-generated RV32I guest, stock TT interpreter.

ROM instructions are mechanically predecoded at font-build time. Executable RAM
instructions are fetched and decoded at render time by TrueType bytecode. The VM alone branches,
updates registers and memory, and operates the virtual UART. No shell parsing,
guest execution, or output computation happens in the font builder or renderer.
"""
from repo_paths import ROOT
import argparse,struct,json,hashlib
from pathlib import Path
from collections import Counter
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from font.ttasm import *
from font.bits import rows

from cpu.isa import *
from cpu.execute import MemoryMap, emit_cpu

def elf_text_size(path):
    b=Path(path).read_bytes();assert b[:6]==b'\x7fELF\x01\x01'
    off=struct.unpack_from('<I',b,32)[0];sz,n,ns=struct.unpack_from('<3H',b,46)
    sec=[struct.unpack_from('<10I',b,off+i*sz) for i in range(n)]
    s=sec[ns];names=b[s[4]:s[4]+s[5]]
    return next(s[5] for s in sec if names[s[0]:].split(b'\0',1)[0]==b'.text')
parser=argparse.ArgumentParser()
parser.add_argument('--stream-workspace',action='store_true',help='map three private 2 KiB scratch areas after the guest files')
parser.add_argument('--path-port',action='store_true',help='Byte-wide guest pathname device at 0x24000')
parser.add_argument('--division',action='store_true',help='Wide stream windows and line storage')
parser.add_argument('--cabinet',action='store_true',help='v1.34 virtual file port')
parser.add_argument('--vm',action='store_true',help='v1.33 5 KiB virtual instruction ranges')
parser.add_argument('--paging',action='store_true',help='v1.32 PC-driven page faults within a stage')
parser.add_argument('--banks',action='store_true',help='v1.31 three banked executable windows')
parser.add_argument('--pool-report',type=Path,help='v1.25 share decoded ROM records and write storage statistics')
parser.add_argument('--contexts',action='store_true',help='v1.22 execute-only guest text above 0x7800')
parser.add_argument('--room',action='store_true',help='extended file RAM and 48-row UART for v1.18')
parser.add_argument('--compact',action='store_true',help='six-slot records and larger executable ROM for BusyType')
parser.add_argument('--guest',type=Path,default=ROOT/'terminal/rom.bin');parser.add_argument('--elf',type=Path,default=ROOT/'terminal/shell.elf')
parser.add_argument('--manifest',type=Path,help='ROM manifest with executable ranges (default rom-manifest.json for shipped ROM)')
parser.add_argument('--text-size',type=int)
parser.add_argument('--budget',type=int)
parser.add_argument('--no-cache',action='store_true',help='benchmark runtime decode without lazy cache')
parser.add_argument('--output')
parser.add_argument('--editor', action='store_true', help='build standalone v1.4 editor font')
args=parser.parse_args()
memory=MemoryMap()
# Allow per-byte guest transformations across 8 KiB. The glyph train
# still bounds the combined work of the pipeline and firmware.
if args.path_port:memory.DYN_BUDGET=262144
if args.vm and not args.paging:parser.error("--vm requires --paging")
if args.paging and not (args.banks and args.pool_report and args.compact):
    parser.error('--paging requires --banks --pool-report --compact')
if args.stream_workspace:assert args.pool_report
if args.pool_report:assert args.contexts
if args.contexts:assert args.room
if args.room:
    assert args.compact
    memory.FILE_BASE,memory.FILE_END,memory.FILE_POINTS=0x9000,0xc000,14000
    if args.stream_workspace:memory.FILE_END+=3*2048
    memory.UART_OUT,memory.UART_SIZE,memory.BULK_PTR=63872,1536,65408
memory.EXT_DATA_END=memory.EXT_END
if args.compact:
    memory.STRIDE=6
    memory.EXT_END=0x87c0
    memory.EXT_MEM=39400
    memory.EXT_DECODE=48500
    if args.contexts:
        # Resident filters and tasks only need decoded instructions. Keep
        # the byte-addressable extension through the old app catalogue.
        memory.EXT_END=0xc000 if args.pool_report else 0x8e80
        memory.BITMAP,memory.LUT,memory.MAP,memory.CACHE,memory.EXT_DECODE=42500,43400,44200,44400,46000
        assert memory.CACHE+EXEC_MAX//4*memory.STRIDE<=memory.EXT_DECODE
    assert DECODE+ROM_END//4*memory.STRIDE<=memory.EXT_MEM
    memory.EXT_DATA_END=0x7800 if args.contexts else memory.EXT_END
    assert memory.EXT_MEM+(memory.EXT_DATA_END-EXT_BASE)//2<=memory.BITMAP
    if not args.pool_report:assert memory.EXT_DECODE+(memory.EXT_END-EXT_BASE)//4*memory.STRIDE<=memory.SLOT_MAX
if args.budget is None:args.budget=8192 if args.editor else 4096
if not args.output:
    args.output = ROOT/('experiments/editor/RISC-Font-v1.4.ttf' if args.editor else 'terminal/RISC-Font-v10.ttf')
GUEST=Path(args.guest).read_bytes(); BUDGET=args.budget
assert 0<len(GUEST)<=memory.EXT_END and (len(GUEST)<ROM_END or len(GUEST)>EXT_BASE) and 1<=BUDGET<=8192
if args.pool_report:
    from cpu.rom_pool import pack
    assert len(GUEST)%4==0 and len(GUEST)>=memory.EXT_DATA_END
    if args.banks:memory.SLOT_MAX-=3600
    ceiling=memory.EXT_END
    memory.EXT_END=len(GUEST)
manifest=args.manifest
if manifest is None and args.guest.resolve()==ROOT/'terminal/rom.bin' and args.text_size is None:manifest=ROOT/'terminal/rom-manifest.json'
if manifest:
    m=json.loads(manifest.read_text())
    assert m['rom_size']==len(GUEST) and m['sha256']==hashlib.sha256(GUEST).hexdigest()
    regions=[(r['start'],r['size']) for r in m['exec_regions']]
else:
    regions=[(0,args.text_size or elf_text_size(args.elf))]
decoded={}
for start,size in regions:
    assert start>=0 and size>0 and start%4==size%4==0 and start+size<=len(GUEST)
    for addr in range(start,start+size,4):
        assert addr not in decoded
        decoded[addr]=decode(struct.unpack_from('<I',GUEST,addr)[0])
assert 0 in decoded
print('ROM',len(GUEST),'text',4*len(decoded),'regions',regions,'opcodes',dict(Counter(x[0] for x in decoded.values())))

e=Emitter()
def clear64():
    for i in range(64):e.ws(read(CLEARPTR)+i,0)
    e.ws(CLEARPTR,read(CLEARPTR)+64)
def clear_cache():
    for i in range(16):e.ws(read(CACHE_PTR)+i*memory.STRIDE,0)
    e.ws(CACHE_PTR,read(CACHE_PTR)+16*memory.STRIDE)
def copy4():
    for i in range(4):e.ws(read(COPY_DST)+i,read(read(COPY_SRC)+i))
    e.ws(COPY_DST,read(COPY_DST)+4);e.ws(COPY_SRC,read(COPY_SRC)+4)
def unpack():
    # Four 14-bit coordinates -> seven arbitrary bytes (little-endian).
    def used():
        # RAM/input were cleared first; skip decoding all-zero packed groups.
        def nonzero():
            for slot in (D3,D2,D1,D0):e.put(slot,'SWAP','WS')
            # Mask each coordinate to 14 bits, including externally set max axes.
            for slot in (D0,D1,D2,D3):e.ws(slot,read(slot).mod(16384))
            elems=(read(D0).mod(256),read(D0).q(256)+read(D1).mod(4).mul(64),
              read(D1).q(4).mod(256),read(D1).q(1024)+read(D2).mod(16).mul(16),
              read(D2).q(16).mod(256),read(D2).q(4096)+read(D3).mod(64).mul(4),read(D3).q(64))
            def full():
                for i,x in enumerate(elems):e.ws(read(PACK_BASE)+read(PACK_PTR)+i,x)
            def last():
                for i,x in enumerate(elems):e.iff((read(PACK_PTR)+i).lt(read(PACK_MAX)),lambda i=i,x=x:e.ws(read(PACK_BASE)+read(PACK_PTR)+i,x))
            e.iff((read(PACK_PTR)+6).lt(read(PACK_MAX)),full,last)
        e.put('DUP',3,'CINDEX','ADD',4,'CINDEX','ADD',5,'CINDEX','ADD','IF');nonzero();e.put('ELSE','POP','POP','POP','POP','EIF')
    e.iff(read(PACK_PTR).lt(read(DYNAMIC_LEN)),used,lambda:e.put('POP','POP','POP','POP'))
    e.ws(PACK_PTR,read(PACK_PTR)-7)
def export16():
    # Keep byte on the TT stack, rather than round-tripping through storage.
    # IF consumes the duplicated nonzero value. Zero bytes leave points flat.
    for i in range(16):
        e.put(read(MEM+STATE_BASE+read(EXPORT_PTR)+i),'DUP','IF',
              SCREEN_POINTS+2+read(EXPORT_PTR)+i,'SWAP','SCFS','ELSE','POP','EIF')
    e.ws(EXPORT_PTR,read(EXPORT_PTR)+16)
def pixel():
    def light():
        e.ws(ROWVAL,read(ROWVAL)-16)
        for i in (2,3):e.put(read(POINT)+i,read(POINT),Expr([0x46]),read(PIX),'ADD','SCFS')
    e.iff(read(ROWVAL).ge(16),light)
    e.ws(ROWVAL,read(ROWVAL).mul(2));e.ws(POINT,read(POINT)+4)
def paintcell():
    e.ws(CHAR,read(OUT+read(CELL)))
    e.iff(read(CHAR).ge(128),lambda:e.ws(CHAR,ord('?')))
    def paint():
        for row in range(7):
            e.ws(ROWVAL,read(memory.BITMAP+read(CHAR).mul(7)+row))
            def dots():
                for col in range(5):e.call(PIXEL)
            e.iff(read(ROWVAL).ne(0),dots,lambda:e.ws(POINT,read(POINT)+20))
    # Blank points are already collapsed. Do no per-dot work for empty cells.
    e.iff(read(CHAR).ne(0).and_(read(CHAR).ne(32)),paint,lambda:e.ws(POINT,read(POINT)+140))
    e.ws(CELL,read(CELL)+1)

emit_cpu(e, args, memory, clear64, pixel, paintcell, unpack, copy4, clear_cache, export16)

# Compact prep initialization. Values are pushed in reverse, then the
# function writes each value and increments the contiguous storage pointer.
# All prepared values are unsigned 16-bit except the final power-of-two.
def init_word():
    e.put('DUP','ROLL','DUP',0,'LT','IF',65536,'ADD','EIF','WS',1,'ADD')
e.fdef(INIT,lambda:[init_word() for _ in range(16)])
e.fdef(INIT_ONE,init_word)
# Prep installs only immutable ROM/cache/tables. Glyph resets all writable state.
prep=Emitter()
def init_bulk(start,values):
    values=list(values)
    for offset in range(0,len(values),240):
        chunk=values[offset:offset+240]
        assert all(0<=v<=65535 for v in chunk)
        if max(chunk)<=255:
            prep.code.extend([0x40,len(chunk),*reversed(chunk)])
        else:
            prep.code.extend([0x41,len(chunk)])
            for v in reversed(chunk):prep.code.extend([(v>>8)&255,v&255])
        prep.put(start+offset)
        for _ in range(len(chunk)//16):prep.call(INIT)
        for _ in range(len(chunk)%16):prep.call(INIT_ONE)
        prep.put('POP')
def packed_words(data):
    data=data+b'\0'*(len(data)%2)
    return (int.from_bytes(data[i:i+2],'little') for i in range(0,len(data),2))
init_bulk(MEM,GUEST[:ROM_END])
if len(GUEST)>EXT_BASE:init_bulk(memory.EXT_MEM,packed_words(GUEST[EXT_BASE:memory.EXT_DATA_END]))
def init_decode(base,lo,hi):
    recs=[]
    for addr in range(lo,hi,4):
        slot=base+(addr-lo)//4*memory.STRIDE
        if addr in decoded:
            op,rd,r1,r2,il,ih,mode=decoded[addr][1]
            if args.compact:recs.extend((op,rd,r1,slot+4 if mode else r2,il,ih))
            else:recs.extend((op,rd,r1,32+r1,slot+6 if mode else r2,slot+7 if mode else 32+r2,il,ih))
        else:recs.extend((0,)*memory.STRIDE)
    init_bulk(base,recs)
if args.pool_report:
    blocks,stats=pack(decoded,memory.EXT_END,DECODE,memory.EXT_MEM,memory.EXT_DECODE,memory.SLOT_MAX,ROM_END,EXT_BASE,ceiling)
    for start,values in blocks:init_bulk(start,values)
    if args.banks:
        banks={}
        for src in sorted(Path(args.guest).parent.glob('*.bank')):
            raw=src.read_bytes()
            if not (0<len(raw)<=(5120 if args.vm else 1600 if args.paging else 800) and len(raw)%4==0):
                raise ValueError(f'{src.name} has an invalid image size of {len(raw)}')
            fields=[]
            for w, in struct.iter_unpack('<I',raw):
                name,row=decode(w)
                assert name!='ILLEGAL',(src,hex(w))
                fields.append(row)
            banks[src.stem]=fields
        (Path(args.guest).parent/'banks.json').write_text(json.dumps(banks))
    args.pool_report.write_text(json.dumps(stats,indent=2)+'\n')
else:
    init_decode(DECODE,0,ROM_END)
    if len(GUEST)>EXT_BASE:init_decode(memory.EXT_DECODE,EXT_BASE,memory.EXT_END)
# Custom test ROMs have no extension; fresh FreeType storage is zero.
init_bulk(memory.BITMAP,(x for c in range(128) for x in rows(c)))
for j,fn in enumerate([lambda a,b:a&b,lambda a,b:a^b,lambda a,b:a|b]):
    init_bulk(memory.LUT+j*256,(fn(a,b) for a in range(16) for b in range(16)))
init_bulk((memory.MAP+40),(1<<i for i in range(16)));prep.ws((memory.MAP+40)+16,65536)
maps=[F3_ALU,{0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'},
      {0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'},{0:'SB',1:'SH',2:'SW'}]
for i,m in enumerate(maps):
    init_bulk(memory.MAP+i*8,(OPS[m.get(j,'ILLEGAL')] for j in range(8)))
g=Emitter()
for i in range(128+NOUT):g.ws(i,0)
g.ws(CLEARPTR,MEM+RAM_START);g.loop((RAM_END-RAM_START)//64,CLEAR64)
# 32 normalized F2DOT14 coordinates, each containing two seven-bit ASCII bytes.
# Axes have range 0..16384, so packed coordinate is literally the 14-bit integer.
g.ws(CLEARPTR,MEM+PAYLOAD);g.loop((4+GROUPS*7+63)//64,CLEAR64)
g.ws(CACHE_PTR,memory.CACHE);g.loop(EXEC_MAX//64,CLEAR_CACHE)
if args.editor:
    # Save the common VM reset prefix before the v1.0 axis transport.
    editor_reset = g.code.copy()
g.code.append(0x91)
# Checkpoint input follows the payload coordinates. Mode and length are
# popped first. The snapshot is copied directly into a bounded RAM region.
g.put(T0,'SWAP','WS');g.ws(STATE_MODE,read(T0).eq(1))
g.put(T0,'SWAP','WS');g.ws(DYNAMIC_LEN,0);g.ws(MEM+STATE_FLAG,0)
def state_input():
    def present():
        g.iff(read(T0).eq(STATE_SIZE),lambda:(g.ws(DYNAMIC_LEN,STATE_SIZE),g.ws(MEM+STATE_FLAG,1)),lambda:g.iff(read(T0).eq(PREV_SIZE),lambda:(g.ws(DYNAMIC_LEN,PREV_SIZE),g.ws(MEM+STATE_FLAG,4)),lambda:g.iff(read(T0).eq(LEGACY_SIZE),lambda:(g.ws(DYNAMIC_LEN,LEGACY_SIZE),g.ws(MEM+STATE_FLAG,3)),lambda:g.ws(MEM+STATE_FLAG,2))))
    g.iff(read(T0).ne(0),present)
g.iff(read(STATE_MODE).eq(1),state_input)
g.ws(PACK_BASE,MEM+STATE_BASE);g.ws(PACK_MAX,read(DYNAMIC_LEN))
g.ws(PACK_PTR,(STATE_GROUPS-1)*7);g.loop(STATE_GROUPS,UNPACK)
# Payload length, then packed binary groups.
g.put(T0,'SWAP','WS')
g.ws(DYNAMIC_LEN,0)
g.iff(read(T0).lt(PAYLOAD_MAX+1),lambda:g.ws(DYNAMIC_LEN,read(T0)))
g.ws(MEM+PAYLOAD,read(DYNAMIC_LEN).mod(256));g.ws(MEM+PAYLOAD+1,read(DYNAMIC_LEN).q(256))
g.ws(PACK_BASE,MEM+PAYLOAD+4);g.ws(PACK_MAX,PAYLOAD_MAX)
g.ws(PACK_PTR,(GROUPS-1)*7);g.loop(GROUPS,UNPACK)
for i in reversed(range(MAX_INPUT//2)):
    g.put(T0,'SWAP','WS')
    g.ws(T1,read(T0).q(128))
    g.ws(MEM+INPUT+2*i,read(T1));g.ws(MEM+INPUT+2*i+1,read(T0)-read(T1).mul(128))
g.ws(MEM+INPUT+MAX_INPUT,0)
if args.editor:
    editor_entry = len(g.code)
for _ in range(BUDGET//128):g.call(BLOCK)
if BUDGET%128:g.iff(read(STOP).eq(0),lambda:g.loop(BUDGET%128,STEP))

# Display clear diagnostic on fault/timeout; include PC as four hex digits.
def diagnostic():
    for i in range(NOUT):g.ws(OUT+i,0)
    def prefix(s):
        for i,c in enumerate(s.encode()):g.ws(OUT+i,c)
    g.iff(read(STATUS).eq(2),lambda:prefix('FAULT '),lambda:prefix('LIMIT '))
    g.ws(T2,read(PC));g.iff(read(T2).lt(0),lambda:g.ws(T2,read(T2)+65536))
    for i,d in enumerate([4096,256,16,1]):
        g.ws(T0,read(T2).q(d).mod(16))
        g.iff(read(T0).lt(10),lambda i=i:g.ws(OUT+6+i,read(T0)+48),lambda i=i:g.ws(OUT+6+i,read(T0)+55))
g.iff(read(STATUS).ne(1),diagnostic)
if args.editor:
    editor_execute = g.code[editor_entry:]
g.code.append(0x00) # SVTCA[y]; hint movement along vertical axis is supported.
g.put(0,'SCANCTRL');g.put(PIX,'MPPEM',327680,'MUL',64000,'DIV','WS');g.ws(CELL,0);g.ws(POINT,0);g.loop(NOUT,PAINTCELL)
# Two exact-coordinate commit markers, then one y-coordinate per opaque byte.
# Checkpoint contours are vertical zero-area lines, not visible screen pixels.
def export_state():
    g.put(SCREEN_POINTS,173,'SCFS');g.put(SCREEN_POINTS+1,82+read(COMMITTED).eq(2),'SCFS')
    g.ws(EXPORT_PTR,0);g.loop(PREV_SIZE//16,EXPORT16)
    g.iff(read(COMMITTED).ne(3),lambda:g.loop((STATE_SIZE-PREV_SIZE)//16,EXPORT16))
g.iff(read(STATE_MODE).eq(1).and_(read(COMMITTED).ne(0)).and_(read(STATUS).eq(1)),export_state)

def rect(p,x,y,w=80,h=80):
    p.moveTo((x,y));p.lineTo((x+w,y));p.lineTo((x+w,y+h));p.lineTo((x,y+h));p.closePath()
def make_row():
    p=TTGlyphPen(None)
    for i in range(COLS):
        for row in range(7):
            for col in range(5):
                x=20+(i*6+col)*100;y=30+(6-row)*100
                rect(p,x,y)
    return p.glyph()
rowglyph=make_row()
# Retain four points per contour, but begin with zero vertical extent.
# Hinting lights only required dots, instead of erasing all 4,480 dots.
for i in range(0,len(rowglyph.coordinates),4):
    y=rowglyph.coordinates[i][1]
    for j in (2,3):rowglyph.coordinates[i+j]=(rowglyph.coordinates[i+j][0],y)
def make_state():
    p=TTGlyphPen(None)
    for i in range((STATE_SIZE+2)//2):
        p.moveTo((0,0));p.lineTo((0,10));p.closePath()
    return p.glyph()
stateglyph=make_state()
for i,(x,y) in enumerate(stateglyph.coordinates):stateglyph.coordinates[i]=(x,0)
def make_screen():
    # Composite of four genuine row outlines. FreeType limits a simple outline
    # to <4095 contours; separate components are the ordinary TrueType way to
    # assemble repeated artwork. Parent instructions apply to all row points.
    p=TTGlyphPen({'row':rowglyph,'state':stateglyph})
    for i in range(ROWS):p.addComponent('row',(1,0,0,1,0,(ROWS-1-i)*800))
    p.addComponent('state',(1,0,0,1,0,0))
    glyph=p.glyph();glyph.program=g.program();return glyph
# Real printable ASCII glyphs provide a normal bitmap font alphabet alongside
# the dedicated PUA screen glyph, not placeholder glyphs.
glyphs={'.notdef':TTGlyphPen(None).glyph(),'row':rowglyph,'state':stateglyph,'screen':make_screen()}
cmap={0xe000:'screen'}
metrics={'.notdef':(600,0),'row':(COLS*600+20,20),'state':(0,0),'screen':(COLS*600+20,20)}
for c in range(32,127):
    pen=TTGlyphPen(None)
    for r,mask in enumerate(rows(c)):
        for col in range(5):
            if mask&(1<<(4-col)):rect(pen,20+col*100,30+(6-r)*100)
    n=f'uni{c:04X}';glyphs[n]=pen.glyph();metrics[n]=(600,20);cmap[c]=n
if args.editor:
    from experiments.editor.editor_font import build_editor
    build_editor(args.output, globals(), editor_reset, editor_execute)
    raise SystemExit
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap);fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=3300,descent=-200)
fb.setupNameTable({'familyName':'RISC Font v10','styleName':'Regular','uniqueFontIdentifier':'RISCFont-v10','fullName':'RISC Font v10','psName':'RISCFont-v10'})
fb.setupOS2(sTypoAscender=3300,sTypoDescender=-200,usWinAscent=3300,usWinDescent=200)
fb.setupPost();fb.setupMaxp()
fb.setupFvar([(f'C{i:03}',0,0,16384,'Input pair') for i in range(MAX_INPUT//2)]+[(f'B{i:03}',0,0,16384,'Packed payload') for i in range(GROUPS*4)]+[('PLEN',0,0,16384,'Payload length')]+[(f'S{i:03X}',0,0,16384,'Checkpoint data') for i in range(STATE_GROUPS*4)]+[('SLEN',0,0,16384,'Checkpoint length'),('SENA',0,0,16384,'Checkpoint enable')],[])
fb.setupGvar({})
for tag,em in [('fpgm',e),('prep',prep)]:
    t=newTable(tag);t.program=em.program();fb.font[tag]=t
maxp=fb.font['maxp'];maxp.maxStorage=memory.SLOT_MAX;maxp.maxFunctionDefs=max(OPS.values())+1
maxp.maxStackElements=4608;maxp.maxZones=2;maxp.maxTwilightPoints=0;maxp.maxInstructionDefs=0;maxp.maxSizeOfInstructions=len(g.code)
fb.font.recalcTimestamp=False
fb.font['head'].created=fb.font['head'].modified=3860000000
fb.save(args.output)
print('bytecode fpgm/prep/glyph',len(e.code),len(prep.code),len(g.code),'file',Path(args.output).stat().st_size,'budget',BUDGET)
