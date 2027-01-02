"""Scriptorium. Input glyphs, shell checkpoint, and output journal all inside one TTF."""
from pathlib import Path
import sys,copy,json
from repo_paths import COPY as here
from fontTools.ttLib import TTFont,newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otb
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from font.ttasm import Emitter,Expr,read,ex
from font.alphabet import rows
from font.layout import EDITOR_EXTRA as EXTRA,POINTS,BLOCKS,N,W,H,LIMIT,PREFIX,STOP,markers,sheet,BULK
import tempfile
from font import guide
from kernel import firmware,upload,aout,bridge,foreground
from font.layout import BAND,CELLS,TILES
from font.codec128 import BOOK,packed,fold
from io import BytesIO
with tempfile.TemporaryDirectory() as tmp:
    firmware.build(Path(tmp),here.parent/'kernel/file_find.S')
    programs=json.loads((Path(tmp)/'banks.json').read_text())
    assert list(programs)==firmware.ctasks
    (here/'pool.json').write_bytes((Path(tmp)/'pool.json').read_bytes())
    base=TTFont(BytesIO((Path(tmp)/'base.ttf').read_bytes()))
from kernel.paging_plan import STRIDE as VIRTUAL,TABLE
apps=firmware.apps
MAXPAGES=max(v['pages'] for v in apps.values())
cmap={k:v for k,v in base.getBestCmap().items() if k<128}
glyphs={n:base['glyf'][n] for n in ['.notdef',*cmap.values(),'row']}
metrics={n:base['hmtx'][n] for n in glyphs}
# The input line uses fixed 24 px cells at the tested 40 ppem.
for n in cmap.values():
    outline=glyphs[n]
    if outline.numberOfContours:
        metrics[n]=(600,min(x for x,y in outline.coordinates))
# Lowercase draft outlines share the same cells as the guest display.
for c in range(97,123):
    pen=TTGlyphPen(None)
    for r,mask in enumerate(rows(c)):
        for col in range(5):
            if mask & (16 >> col):
                x,y=20+100*col,30+100*(6-r)
                pen.moveTo((x,y));pen.lineTo((x,y+80));pen.lineTo((x+80,y+80));pen.lineTo((x+80,y));pen.closePath()
    glyphs[cmap[c]]=pen.glyph()
    metrics[cmap[c]]=(600,min(x for x,y in glyphs[cmap[c]].coordinates))
prefix='prompt'
glyphs[prefix]=copy.copy(glyphs[cmap[36]])
metrics[prefix]=(1200,metrics[cmap[36]][1])
cmap[ord(PREFIX)]=prefix
# Same ABI as build_font.py. TT storage above the guest tables holds scratch.
MEM,OUT,STATE,INPUT,FLAG,PAYLOAD=256,128,256+0x2c00,256+0x5400,256+0x5500,256+0x5600
SIZE=6336
# Twilight 0 counts commands, 1 counts transcript rows. 2..88 hold
# slot-tagged input digits. A 256-row ring receives up to 53 rows per
# command. Its newest H rows are exposed by the display glyphs.
# Third spare coordinate after the two length fields. Small glyphs can
# only address low twilight points on FreeType.
LIVE_WAIT=10
ROWS=2+3*W
START=ROWS+16*256
STRIDE=W+1
S,L,J,X,Y,VALID,HI,LO=range(63864,63872)
def pt(i):return Expr(ex(i).code+[0x46])
def write(i,v):g.put(i,v,'SCFS')
g=Emitter()
g.code.extend(base['fpgm'].program.getBytecode())
def copypage(store):
    for i in range(16):
        if store:write(read(Y)+i,read(read(X)+i))
        else:g.ws(read(X)+i,pt(read(Y)+i))
    g.ws(X,read(X)+16);g.ws(Y,read(Y)+16)
g.fdef(48,lambda:copypage(False))
g.fdef(49,lambda:copypage(True))
def transfer(store,addr,start,size):
    assert size%16==0
    g.ws(X,addr);g.ws(Y,start);g.loop(size//16,49 if store else 48)
def checkpoint(store):
    # Keep the v1.16 checkpoint layout. The catalogue is restored first.
    # Inactive image banks and an empty job body are already zero in RAM.
    def copy_region(address,size):
        transfer(store,MEM+address,START+address-0x2c00,size)
    def partial(address,count,limit):
        def copy():
            g.ws(X,MEM+address)
            g.ws(Y,START+address-0x2c00)
            g.loop((count+15).q(16),49 if store else 48)
        g.iff(count.gt(0).and_(count.lt(limit+1)),copy)
    # Session header and variables. File contents now reside in the
    # block volume managed by disk.py outside the CPU checkpoint.
    copy_region(0x2c00,96)
    copy_region(0x3500,0x80)
    for i in range(4):
        addr=0x3100 if not i else 0x3580+(i-1)*1024
        size=MEM+0x3500+(0 if not i else 12+(i-1)*32)
        # Only load attachments can install new program bytes.
        def image():partial(addr,read(size)+read(size+1).mul(256),1024)
        if store:g.iff(read(PAYLOAD).or_(read(PAYLOAD+1)).or_(pt(aout.MODE).eq(aout.EXEC) if not i else 0),image)
        else:image()
    copy_region(0x4180,16)
    g.iff(read(MEM+0x4180).or_(read(MEM+0x4181)),lambda:copy_region(0x4190,0x330))
def bad():
    g.ws(LO,0)
    for i in range(128):g.ws(OUT+i,33 if i<2 else 0)
UART=63872
BASE,TOTAL,OFFSET,HEAD=65409,65410,65411,65412
PART=65413
# Save volatile state between complete RV32I instruction blocks. The
# original checkpoint covers the catalogue, named programs and job.
FRAME=32432
PENDING=38144
# Per-slot drain counters in the gap between the input journal and files.
DRAINS=14000-3*N
FULL,EMPTY=DRAINS+N,DRAINS+2*N
assert START+SIZE+N*STRIDE<=DRAINS and EMPTY+N<=14000
def context(store):
    at=FRAME
    for address,size in [(0,128),(MEM+0x44c0,2880),(UART,1536),(INPUT,144),(MEM+0x2800,1024)]:
        transfer(store,address,at,size)
        at+=size
    assert at==PENDING
# Active decode storage is volatile. Each stage has three persistent twilight
# frames. The MRU index identifies the frame of the most recent fetch.
CACHE=60264
WANT,TAG,MISS,ACTIVE,CHANGES,LOG=38300,38265,38309,38310,38311,38312
BACK=39000
MAIL=(10,13,16)
FAULTS,FAULTLOG=38299,42600
HEADKEY,MRU,PREV=38290,38293,38276
HITS,VICTIMS=38296,38297
HITLOG,EVICTLOG,SECOND=42710,42820,43000
assert PENDING+4+N<=TAG and TAG+9<=PREV and PREV+3<=HEADKEY and LOG+6*N<=BACK
assert BACK+3600<=FAULTLOG and EVICTLOG+N<=SECOND
def tag(i):
    return TAG+i+pt(MRU+i).mul(3)
def backing(i):
    return BACK+1200*i+pt(MRU+i).mul(SECOND-BACK)
def select(i,key,entry):
    # Select on a hit. Otherwise prefer an empty frame, then evict the
    # least recently used frame. A miss publishes the replacement tag only after loading.
    g.ws(X,key);write(WANT+i,read(X))
    def touch(way):
        # The third way is the complement of the two most recently used.
        g.ws(Y,way)
        g.iff(pt(MRU+i).ne(read(Y)),lambda:(
            write(PREV+i,pt(MRU+i)),write(MRU+i,read(Y))))
    def hit(way):
        touch(way)
        if not entry:write(HITS,pt(HITS)+1)
    def miss():
        def victim(way):
            if way==3:
                touch(3-pt(MRU+i)-pt(PREV+i))
                return
            g.iff(pt(TAG+i+3*way).eq(0),lambda:touch(way),lambda:victim(way+1))
        victim(0)
        write(MAIL[i],read(X))
        if entry:
            write(MISS,pt(MISS)+1)
            write(CHANGES,pt(CHANGES)+pt(tag(i)).ne(0))
        write(VICTIMS,pt(VICTIMS)+pt(tag(i)).ne(0))
    g.iff(pt(TAG+i).eq(read(X)),lambda:hit(0),
          lambda:g.iff(pt(TAG+3+i).eq(read(X)),lambda:hit(1),
          lambda:g.iff(pt(TAG+6+i).eq(read(X)),lambda:hit(2),miss)))
def mapframe(i):
    g.ws(65424+i,read(TABLE+pt(WANT+i)))
    g.ws(65414+i,read(TABLE+1+pt(WANT+i))-read(65424+i))
    g.ws(65427+i,read(TABLE-1+pt(HEADKEY+i)))
def copyframe(i,store):
    g.ws(X,CACHE+i*1200);g.ws(Y,backing(i))
    g.loop((read(65414+i).bin(96,'MUL')+15).q(16),49 if store else 48)
def pagefault(i,inline):
    # Fetch already checked the program length. Scan only on a fault.
    # A hit at the mid-slice checkpoint can retry without a glyph yield.
    g.ws(65,0);g.ws(66,0)
    g.ws(X,pt(HEADKEY+i))
    for _ in range(MAXPAGES-1):
        g.iff((read(64)-(0xc000+VIRTUAL*i)).ge(read(TABLE+1+read(X))),
              lambda:g.ws(X,read(X)+1))
    select(i,read(X),False)
    write(FAULTS,pt(FAULTS)+1)
    if inline:
        g.iff(pt(MAIL[i]).gt(0),lambda:g.ws(65423,1),
              lambda:(mapframe(i),copyframe(i,False)))
def relocate():
    g.iff(read(read(X)+3).eq(32),lambda:g.ws(read(X)+3,read(X)+4))
    g.ws(X,read(X)+6)
def fault():
    g.ws(65,0);g.ws(66,0)
    for i in range(3):
        write(HEADKEY+i,read(MEM+0x47dc+256*i))
        def observe():
            write(ACTIVE,pt(ACTIVE)+1)
            select(i,pt(HEADKEY+i),True)
        g.iff(pt(HEADKEY+i).gt(0),observe)
def restore():
    g.ws(65423,0)
    for i in range(3):
        g.ws(65414+i,0);g.ws(65427+i,0)
        def collect():
            def cache():
                g.ws(X,CACHE+i*1200)
                g.loop(read(65414+i).q(4),151)
                copyframe(i,True)
                write(tag(i),pt(WANT+i));write(MAIL[i],0)
            ready=read(65417+i).eq(pt(WANT+i)).and_(read(65420+i).eq(read(65414+i)))
            g.iff(ready,cache,lambda:g.ws(65423,1))
        def refill():
            mapframe(i)
            g.iff(pt(tag(i)).eq(pt(WANT+i)),lambda:copyframe(i,False),collect)
        g.iff(pt(WANT+i).gt(0),refill)
def trace():
    for dest,source in [(FAULTLOG,FAULTS),(HITLOG,HITS),(EVICTLOG,VICTIMS)]:
        write(dest+read(S),pt(source))
    for k,idx in enumerate([ACTIVE,MISS,CHANGES,HEADKEY,HEADKEY+1,HEADKEY+2]):
        write(LOG+read(S).mul(6)+k,pt(idx))
def dispatch(inline):
    for i in range(3):
        g.iff(read(65).eq(1).and_(read(66).eq(4+i)),lambda:pagefault(i,inline))
def prompt_code(wait):
    return ord('$')+pt(wait).mul(ord('>')-ord('$'))
def publish_response():
    write(LIVE_WAIT,pt(foreground.WAIT))
    # Share the terminal ring and command commit between disk and CPU paths.
    g.iff(pt(foreground.WAIT).eq(0),lambda:write(START+8,read(disk.STATUS)))
    write(PENDING,0)
    g.ws(HI,0);g.ws(OFFSET,0);g.loop(48,148)
    write(START+SIZE+read(S).mul(STRIDE)+W,read(L))
    g.ws(HEAD,(read(TOTAL)+33).q(32))
    def publish(index,offset):
        g.ws(X,ROWS+index.mod(256).mul(16))
        for k in range(16):
            a=offset+2*k
            write(read(X)+k,read(a)+read(a+1).mul(256))
    for r in range(48):
        g.iff(read(HI).gt(r),lambda:publish(pt(1)+read(HI)-1-r,UART+32*r))
    g.ws(OUT,pt(foreground.PROMPT));g.ws(OUT+1,32)
    for r in range(5):
        def header():
            for i in range(2 if not r else 0,32):
                j=32*r+i-2
                g.ws(OUT+i,0)
                if j<LIMIT:g.iff(read(TOTAL).gt(j),lambda:g.ws(OUT+i,read(INPUT+j)))
            publish(pt(1)+read(HI)+read(HEAD)-1-r,OUT)
        g.iff(read(HEAD).gt(r),header)
    write(1,pt(1)+read(HI)+read(HEAD))
    write(0,read(S)+1)

def schedule():
    g.ws(65423,0)
    # Slow down only when a slice performs packed disk I/O.
    g.ws(65529,0)
    # An aligned grep line can copy 32 bytes per 20 instructions.
    # Limit disk traffic even before the first page-fault checkpoint.
    def quantum():g.iff(read(65529).lt(320),lambda:g.call(2))
    for _ in range(7):quantum()
    dispatch(True)
    def more():
        for i in range(7,14):
            g.iff(read(65529).lt((14-i)*80),quantum)
        def resident():
            for i in range(14,BLOCKS):
                g.iff(read(65529).lt((BLOCKS-i)*80),quantum)
        # Dynamic RV32I decoding also needs the shorter 14-block slice.
        g.iff(pt(ACTIVE).eq(0).and_(pt(aout.LOADED).eq(0)),resident)
    g.iff(read(65423).eq(0),more)
    g.iff(read(64).eq(firmware.labels['mapped']).and_(read(65).eq(1)).and_(read(66).eq(1)),fault)
    dispatch(False)
    def finish():
        def commit():
            g.iff(pt(disk.DIRTY),lambda:g.call(163))
            g.call(176)
            g.call(193)
            g.call(196)
            g.call(220)
            g.call(200)
            tty_done()
            checkpoint(True)
            trace()
            write(PENDING,0)
            write(PENDING+4+read(S),read(PART)+1)
            # A loan clears the pointer at consumption. Each pipe now holds only drain counts.
            write(FULL+read(S),read(MEM+0x4664)+read(MEM+0x4a24).mul(256))
            write(EMPTY+read(S),read(MEM+0x4668)+read(MEM+0x4a28).mul(256))
            write(DRAINS+read(S),read(MEM+0x44d8)+read(MEM+0x4564))
            script_done()
        g.iff(read(66).eq(1).and_(read(120).gt(0)),commit,bad)
    def suspend():
        checkpoint(True)
        context(True)
        write(PENDING,read(S)+1)
        write(PENDING+1,read(PART)+1)
        write(PENDING+2,read(L))
        write(PENDING+3,read(TOTAL))
        g.iff(read(PART).eq(EXTRA),lambda:g.iff(pt(script_inner),lambda:g.call(script.LIMIT_HIT),bad))
    g.iff(read(65).eq(0),suspend,lambda:tty_halted(finish))
def resume():
    g.code.append(0);g.put(0,'SZP2')
    g.ws(LO,1)
    def execute():
        g.ws(L,pt(PENDING+2));g.ws(TOTAL,pt(PENDING+3))
        g.ws(100,MEM+0x2c00);g.loop(99,3)
        g.ws(100,PAYLOAD);g.loop(17,3)
        g.ws(115,44400);g.loop(16,11)
        context(False);checkpoint(False);restore()
        g.ws(FLAG,pt(START).ne(0))
        install()
        g.call(195)
        def waitbank():
            write(PENDING+1,read(PART)+1)
            g.iff(read(PART).eq(EXTRA),lambda:g.iff(pt(script_inner),lambda:g.call(script.LIMIT_HIT),bad))
        g.iff(read(65423),waitbank,lambda:g.call(149))
    def pending():
        ok=pt(PENDING).eq(read(S)+1).and_(pt(PENDING+1).eq(read(PART)))
        g.iff(ok,lambda:script_resume(lambda:bridge_resume(execute)),lambda:g.iff(pt(PENDING+1).lt(read(PART)),bad))
    g.iff(pt(0).eq(read(S)),pending,lambda:g.iff(pt(0).lt(read(S)),bad))
    # Expose the actual number of slices on the invisible second point.
    g.ws(X,pt(PENDING+4+read(S)))
    g.ws(Y,pt(DRAINS+read(S)))
    g.ws(J,pt(FULL+read(S)));g.ws(HI,pt(EMPTY+read(S)))
    g.put(1,'SZP2',0,read(LO),'SCFS',1,read(X),'SCFS',2,read(Y),'SCFS',3,read(J).mod(256),'SCFS',4,read(HI).mod(256),'SCFS',5,read(J).q(256),'SCFS',6,read(HI).q(256),'SCFS')
    for k in range(6):g.put(0,'SZP2',7+k,pt(LOG+read(S).mul(6)+k),1,'SZP2','SCFS')
    for k,idx in enumerate([FAULTLOG,HITLOG,EVICTLOG],13):g.put(0,'SZP2',k,pt(idx+read(S)),1,'SZP2','SCFS')
def reset_guest():
    g.ws(100,UART);g.loop(24,3)
    g.ws(100,MEM+0x2800);g.loop(160,3)
    g.ws(100,PAYLOAD);g.loop(17,3)
    g.ws(115,44400);g.loop(16,11)
    g.ws(FLAG,pt(START).ne(0))
    g.iff(read(S).gt(0),lambda:checkpoint(False))
def ordinary():
    tty_begin()
    install()
    for index in [HITS,VICTIMS,HEADKEY,HEADKEY+1,HEADKEY+2,FAULTS,ACTIVE,CHANGES,MISS,WANT,WANT+1,WANT+2]:write(index,0)
    for i in range(3):g.ws(65414+i,0);g.ws(65427+i,0)
    g.call(192)
    g.call(194)
    disk.hook(g,dirs)
    g.call(229)
    g.call(219)
    g.iff(pt(script_inner).not_(),tty_bind)
    g.call(149)
def launch():
    g.code.append(0)
    g.put(0,'SZP2')
    for i in range(256):g.ws(i,0)
    g.ws(J,START+SIZE+read(S).mul(STRIDE))
    saved=read(J)
    olen=saved+W
    g.ws(VALID,read(S).lt(pt(0)+1))
    # The first 256 cells are scratch before the guest starts. Store the
    # complete signature too, so unused orders cannot alias a valid byte.
    for char,order in BOOK.items():
        code=packed(order)
        g.ws(fold(code),code*128+char)
    # Use the two spare coordinates in the first two triplets for length.
    # On a cached replay without fresh writers consult the journal instead.
    def decode_length():
        word=pt(7)
        def fresh():
            g.ws(HI,read((word+word.q(128)).mod(256)))
            g.ws(L,read(HI).mod(128)-64)
            g.iff(read(HI).q(128).ne(word).or_(read(L).lt(1)).or_(read(L).gt(W)),lambda:g.ws(VALID,0))
        def cached():
            g.iff(read(S).lt(pt(0)),lambda:g.ws(L,pt(olen)),lambda:g.ws(VALID,0))
        g.iff(pt(4).eq(read(S).mul(8)+5),fresh,cached)
    g.iff(read(L).eq(0),decode_length)
    g.iff(read(S).lt(pt(0)).and_(pt(olen).ne(read(L))),lambda:g.ws(VALID,0))
    for i in range(W):
        tag=pt(2+3*i)
        word=pt(3+3*i)
        have=tag.eq(read(S).mul(8)+5)
        def collect():
            g.ws(HI,read((word+word.q(128)).mod(256)))
            g.ws(INPUT+i,read(HI).mod(128))
            g.iff(have.not_().or_(read(HI).q(128).ne(word)).or_(read(INPUT+i).lt(32)),lambda:g.ws(VALID,0))
            g.iff(read(S).lt(pt(0)),lambda:g.iff(pt(saved+i).ne(read(INPUT+i)),lambda:g.ws(VALID,0)),
                  lambda:write(saved+i,read(INPUT+i)))
        g.iff(read(L).gt(i).and_(read(S).eq(pt(0)).or_(have)),collect)
    for order in BOOK.values():g.ws(fold(packed(order)),0)
    def join():
        # A continuation owns a complete 29-byte part. Only the final
        # reader submits to the guest, including across the archive window.
        g.ws(BASE,saved);g.ws(TOTAL,read(L))
        for i in range(4):
            def previous():
                g.ws(BASE,read(BASE)-STRIDE)
                g.ws(TOTAL,read(TOTAL)+W)
            g.iff(read(BASE).gt(START+SIZE).and_(pt(read(BASE)-1).eq(STRIDE)),previous)
        def gather():
            for j in range(5):
                def part():
                    for i in range(W):
                        if j*W+i<LIMIT:g.ws(INPUT+j*W+i,pt(read(BASE)+STRIDE*j+i))
                g.iff(read(TOTAL).gt(j*W),part)
            g.ws(INPUT+read(TOTAL),0)
            run()
        g.iff(read(TOTAL).lt(LIMIT+1),gather,bad)
    def run():
        g.ws(PART,0)
        g.call(script.RESET)
        # Capture the owner before the submission can suspend or exit.
        write(foreground.PROMPT,prompt_code(foreground.WAIT))
        def dispatch_owner():
            g.iff(pt(foreground.WAIT),tty_submit,lambda:script_dispatch(lambda:bridge_dispatch(lambda:ed_dispatch(script_start))))
        g.iff(pt(fine.ACTIVE),lambda:g.call(fine.REPLY),dispatch_owner)
    # Repainting a committed command never appends or runs the guest again.
    g.ws(LO,1)
    def advance():
        def more():
            write(olen,STRIDE);write(0,read(S)+1)
        g.iff(read(L).eq(STRIDE),more,join)
    # A repaint during a yield cannot restart a partially written command.
    g.iff(read(VALID),lambda:g.iff(read(S).eq(pt(0)).and_(pt(PENDING).eq(0)),advance),bad)
    g.put(1,'SZP2',0,read(LO),'SCFS')
# The font supplies the optional file attachment a v1.0 host would send.
def install():
    for path in sorted(here.parent.glob('userland/*/*.rfx')):
        if path.parent.name not in ('named','utilities','payloads'):continue
        key=('load '+path.stem).encode()
        test=read(TOTAL).eq(len(key))
        for i,v in enumerate(key):test=test.and_(read(INPUT+i).eq(v))
        def provide():
            data=path.read_bytes()
            g.ws(PAYLOAD,len(data)%256);g.ws(PAYLOAD+1,len(data)//256)
            for j in range(0,len(data),200):
                part=data[j:j+200]
                g.code.extend([0x40,len(part),*part[::-1]])
                g.ws(X,PAYLOAD+4+j);g.loop(len(part),50)
        g.iff(test,provide)
def move():
    g.put(read(X),'SWAP','WS');g.ws(X,read(X)+1)
g.fdef(50,move)
def occupied():
    for i in range(32):
        v=read(UART+read(OFFSET)+i)
        g.iff(v.ne(0).and_(v.ne(32)),lambda:g.ws(HI,read(OFFSET).q(32)+1))
    g.ws(OFFSET,read(OFFSET)+32)
from kernel import disk,dirs,paths,pathport,fine,script
disk.emit(g,dirs,aout.permission)
disk.commands(g,aout.permission,dirs)
dirs.emit(g,aout.permission)
paths.emit(g)
pathport.emit(g,aout.permission)
aout.emit(g,TOTAL,firmware.labels)
guide.emit(g,INPUT,TOTAL,X)
upload.emit(g,INPUT,TOTAL,PAYLOAD,X,Y,J)
g.fdef(148,occupied)
g.fdef(bridge.PUBLISH,publish_response)
bridge_dispatch,bridge_resume=bridge.emit(g,FRAME,START+SIZE,STRIDE,S,TOTAL,L,PART,PENDING)
tty_begin,tty_bind,tty_halted,tty_done,tty_submit=foreground.emit(
    g,TOTAL,S,PART,context,checkpoint,transfer,firmware.labels['terminal_resume'])
ed_dispatch=fine.emit(g,FRAME,TOTAL,S)
script_inner,script_dispatch,script_start,script_resume,script_done=script.emit(
    g,START,S,TOTAL,L,PART,PENDING,transfer)
g.fdef(script.ORDINARY,ordinary)
g.fdef(script.RESET,reset_guest)
g.fdef(149,schedule)
g.fdef(150,resume)
g.fdef(151,relocate)
g.fdef(51,launch)
def draw_row():
    # Read-only path. No guest call, state transition or journal write.
    g.code.append(0)
    g.put(0,'SZP2')
    def paint():
        for r in range(BAND):
            def fetch():
                g.ws(J,ROWS+(pt(1)-1-read(X)-r).mod(256).mul(16)+read(Y))
                for i in range(CELLS//2):
                    v=pt(read(J)+i)
                    g.ws(OUT+CELLS*r+2*i,v.mod(256));g.ws(OUT+CELLS*r+2*i+1,v.q(256))
            def clear():
                for i in range(CELLS):g.ws(OUT+CELLS*r+i,0)
            g.iff((pt(1).gt(read(X)+r)).and_((read(X)+r).lt(H)),fetch,clear)
        g.put(1,'SZP2',0,'SCANCTRL',96,'MPPEM',327680,'MUL',64000,'DIV','WS')
        # Each character function shifts the two top vertices of every
        # lit dot as one vector operation, in the current cell's coordinates.
        for cell in range(BAND*CELLS):
            g.ws(97,cell*140)
            g.ws(98,read(OUT+cell))
            g.iff(read(98).gt(32),lambda:g.iff(read(98).lt(127),
                  lambda:g.call(read(98)+21),lambda:g.call(63+21)))
    g.iff(pt(1).gt(read(X)),paint)
g.fdef(52,draw_row)
def bitmap(c):
    lit=[(5*r+k)*4+b for r,v in enumerate(rows(c)) for k in range(5)
         if v & (16>>k) for b in (2,3)]
    for point in lit:g.put(read(97)+point)
    if lit:g.put(len(lit),'SLOOP',read(96),'SHPIX')
for code in range(32,127):g.fdef(code+21,lambda:bitmap(code))
# A zero-area simple contour keeps writer programs eligible for native hinting.
pen=TTGlyphPen(None);pen.moveTo((0,0));
for i in range(64):pen.lineTo((0,20 if i==63 else 0))
pen.closePath()
line=pen.glyph()
glyphs['stem']=line;metrics['stem']=(0,0)
pen=TTGlyphPen(glyphs);pen.addComponent('stem',(1,0,0,1,0,0))
stem=pen.glyph()
def put(name,model=line,e=None,metric=(0,0)):
    glyphs[name]=copy.copy(model)
    if e:glyphs[name].program=e.program()
    metrics[name]=metric
    return name
def writer(slot,j,value):
    e=Emitter();e.code.append(0)
    t,u=(4,7) if j==W else (2+3*j,3+3*j)
    e.put(0,'SZP2')
    # A sliding five-token register makes a complete retry self-synchronizing.
    # The count rejects a missing writer in a previously untouched column.
    e.put(u,pt(u).mod(4096).mul(8)+value,'SCFS')
    e.iff(pt(t).gt(slot*8).and_(pt(t).lt(slot*8+5)),
          lambda:e.put(t,pt(t)+1,'SCFS'),
          lambda:e.put(t,slot*8+1+pt(t).eq(slot*8+5).mul(4),'SCFS'))
    return put('w%d_%d_%d'%(slot,j,value),stem,e)
# A collinear command outline provides enough points for the full
# checkpoint reader, without painting the underlying input history.
pen=TTGlyphPen(None)
pen.moveTo((0,0))
for i in range(POINTS-1):pen.lineTo((0,20 if i==POINTS-2 else 0))
pen.closePath()
glyphs['command']=pen.glyph();metrics['command']=(0,0)
pen=TTGlyphPen(glyphs);pen.addComponent('command',(1,0,0,1,0,0))
command=pen.glyph()
# FreeType hints composite children before the parent. These collinear
# components carry predecoded RV32I records, with no cmap entries.
def component():
    # One catalogue is visited each slice. Each page is stored exactly once.
    e=Emitter();e.code.append(0);e.put(0,'SZP2')
    slot,tag=65430,65431
    e.ws(tag,0)
    for i in reversed(range(3)):
        request=pt(MAIL[i])
        e.iff(request.gt(0),
              lambda:(e.ws(slot,i),e.ws(tag,request)))
    def menu():
        for name,program in programs.items():
            app=apps[name]
            for page,(lo,hi) in enumerate(zip(app['bounds'],app['bounds'][1:])):
                records=program[lo//4:hi//4]
                def fill():
                    values=[]
                    for op,rd,r1,r2,lo,hi,imm in records:
                        values.extend((op,rd,r1,32 if imm else r2,lo,hi))
                    values+=[0]*(-len(values)%16)
                    assert len(values)<=1200
                    for j in range(0,len(values),240):
                        chunk=values[j:j+240]
                        # Registers and most immediate limbs fit in PUSHB.
                        # Group equal-width runs to stay below the glyf limit.
                        from itertools import groupby
                        for wide,run in groupby(reversed(chunk),lambda v:v>255):
                            values_run=list(run)
                            n=len(values_run)
                            if n<=8:e.code.append((0xb8 if wide else 0xb0)+n-1)
                            else:e.code.extend([0x41 if wide else 0x40,n])
                            for v in values_run:
                                if wide:e.code.append(v>>8)
                                e.code.append(v&255)
                        e.put(CACHE+j+read(slot).mul(1200));e.loop(len(chunk)//16,13);e.put('POP')
                    e.ws(65420+read(slot),len(records)*4)
                    e.ws(65417+read(slot),read(tag))
                e.iff(read(tag).eq(app['id']+page),fill)
    e.iff(read(tag).gt(0),menu)
    if len(e.code)>32767:raise ValueError("library glyph too large, split the catalogue")
    return put('library',glyphs['command'],e)
pages=[component()]
libraries=[]
for item in pages:
    pen=TTGlyphPen(glyphs);pen.addComponent(item,(1,0,0,1,0,0))
    libraries.append(pen.glyph())
(here/'banks.json').write_text(json.dumps(apps,indent=2)+'\n')
def continuation(slot,part):
    e=Emitter();e.ws(S,slot);e.ws(PART,part);e.call(150)
    return put(f'slice{slot}_{part}',libraries[0],e)
trains=[[continuation(s,i+1) for i in range(EXTRA)] for s in range(N)]
def reader(slot,length):
    e=Emitter();e.ws(S,slot);e.ws(L,length);e.call(51)
    return put('r%d_%d'%(slot,length),command,e)
# Distinct intermediate IDs number positions before five lanes collapse
# to the same writer set in each column. Every ID occurs once per byte.
# Keep legacy glyph IDs stable across the column lookup change.
_reserved_digits=[[put(f'd{i}_{k}') for k in range(5)] for i in range(5)]
cols=[[put(f'c{j}_{k}') for k in range(5)] for j in range(5*W)]
dead=put('discard')
sep=put('continue')
lengths=[put(f'len{k}') for k in range(5)]
ends=[put('submit'),sep]
writers=[[writer(s,j,k) for j in range(W+1) for k in range(5)] for s in range(N)]
readers=[[reader(s,n) for n in (0,W+1)] for s in range(N)]
# A zero-advance command collapses beside the prompt. The stop takes
# up the remainder of the draft line, followed by independent rows.
stop=put('stop')
draft=put('draftStop')
hidden=put('priorChunk')
cmap[ord(STOP)]=stop
pads=[put(f'pad{i}',metric=((35-(i+2)%35)*600-100,0)) for i in range(LIMIT+1)]
signals=[put(f'signal{i}') for i in range(N+1)]
empty=[put(f'blank{i}',TTGlyphPen(None).glyph(),metric=(20900,0)) for i in range(H)]
for c,gid in zip(markers,empty):cmap[ord(c)]=gid
# Build a row layer from the original dot matrix.
tile=copy.deepcopy(glyphs['row'])
tile.coordinates=tile.coordinates[:140*CELLS]
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
tile.coordinates=GlyphCoordinates(tile.coordinates)
tile.flags=tile.flags[:140*CELLS]
tile.numberOfContours=35*CELLS
tile.endPtsOfContours=tile.endPtsOfContours[:35*CELLS]
# A fresh glyph ID per completed slot keeps the live prompt cacheable
# while typing. Render after execution, before the first draft character.
cell=copy.deepcopy(tile)
cell.coordinates=cell.coordinates[:140]
cell.coordinates=GlyphCoordinates(cell.coordinates)
cell.flags=cell.flags[:140]
cell.numberOfContours=35
cell.endPtsOfContours=cell.endPtsOfContours[:35]
e=Emitter()
e.code.append(0)
e.put(0,'SZP2')
e.ws(98,prompt_code(LIVE_WAIT))
e.put(1,'SZP2',0,'SCANCTRL',96,'MPPEM',327680,'MUL',64000,'DIV','WS')
e.ws(97,0)
e.call(read(98)+21)
put('promptCell',cell,metric=(1200,20))
pen=TTGlyphPen(glyphs);pen.addComponent('promptCell',(1,0,0,1,0,0))
cell=pen.glyph()
live=[put(f'live{i}',cell,e,(1200,20)) for i in range(N)]
glyphs['tile']=tile;metrics['tile']=(CELLS*600,20)
gap=put('gap',TTGlyphPen(None).glyph(),metric=(1700,0))
space=put('spaceTile',TTGlyphPen(None).glyph(),metric=(CELLS*600,0))
anchors=[put(f'anchor{i}',TTGlyphPen(None).glyph()) for i in range(BAND)]
pen=TTGlyphPen(glyphs)
for r in range(BAND):pen.addComponent('tile',(1,0,0,1,0,-1000*r))
rowmodel=pen.glyph()
def display(s,j):
    e=Emitter();e.ws(X,BAND*(j//TILES));e.ws(Y,(CELLS//2)*(j%TILES));e.call(52)
    return put(f'view{s}_{j}',rowmodel,e,(CELLS*600,20))
banks=[[display(s,j) for j in range((H+BAND-1)//BAND*TILES)] for s in range(N)]
# Keep the legacy glyph slot stable. Both prompt characters now use the same path.
bulk=put('bulk',glyphs[prefix],metric=metrics[prefix])
cmap[ord(BULK)]=prefix
archived=[put(f'ordinal{i}',TTGlyphPen(None).glyph()) for i in range(N)]
from kernel import checkpoint
pen=TTGlyphPen(None);pen.moveTo((0,0))
for i in range(2799):pen.lineTo((0,20 if i==2798 else 0))
pen.closePath();put("buffer",pen.glyph())
pen=TTGlyphPen(glyphs);pen.addComponent("buffer",(1,0,0,1,0,0))
checkpoint.attach(g,put,cmap,command,pen.glyph())
# Reserve intermediate row IDs after all permanent glyphs. Each group
# selects a dozen screens before the exact bank lookup runs.
GROUP=12
groups=[list(range(i,min(i+GROUP,N))) for i in range(0,N,GROUP)]
rows_by_group=[[put(f'group{k}_{j}',TTGlyphPen(None).glyph()) for j in range(H)]
               for k in range(len(groups))]
complete={c:put(f'complete{c}',TTGlyphPen(None).glyph()) for c in BOOK}
tags=[put(f'tag{i}',TTGlyphPen(None).glyph()) for i in range(N)]
lanes=[[put(f'lane{k}_{j}',TTGlyphPen(None).glyph()) for j in range(5*(W+1))]
       for k in range(len(groups))]
positioned=[[put(f'pos{j}_{c}',TTGlyphPen(None).glyph()) for c in BOOK] for j in range(W)]
assert len(glyphs)<65536
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap)
# Thousands of identical, collinear components share one geometry.
fb.setupGlyf(glyphs,calcGlyphBounds=False)
bounds={}
for glyph in glyphs.values():
    key=id(glyph.components) if glyph.isComposite() else id(glyph.coordinates) if glyph.numberOfContours else None
    if key is None:continue
    if key not in bounds:
        glyph.recalcBounds(fb.font['glyf'])
        bounds[key]=glyph.xMin,glyph.yMin,glyph.xMax,glyph.yMax
    else:glyph.xMin,glyph.yMin,glyph.xMax,glyph.yMax=bounds[key]
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=800,descent=-200)
fb.setupNameTable(dict(familyName='RISC Font',styleName='Regular',fullName='RISC Font Regular',
    uniqueFontIdentifier='RISCFont-v1.51',psName='RISCFont-Regular',version='Version 1.51 Scriptorium'))
fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
fb.setupPost(keepGlyphNames=False);fb.setupMaxp()
f=fb.font
# Override only the v1.0 lowercase bitmap slots after its normal initialization.
prep=Emitter()
prep.code.extend(base['prep'].program.getBytecode())
for c in range(97,123):
    for r,mask in enumerate(rows(c)):prep.ws(42500+c*7+r,mask)
for j,value in enumerate(firmware.table):prep.ws(TABLE+j,value)
f['prep']=newTable('prep')
f['prep'].program=prep.program()
f['fpgm']=newTable('fpgm');f['fpgm'].program=g.program()
m=f['maxp'];m.maxStorage=65534;m.maxStackElements=4608;m.maxZones=2
m.maxFunctionDefs=max(fine.LAST,aout.tinycc.SCAN,script.LAST)+1;m.maxTwilightPoints=aout.LIMIT
m.maxSizeOfInstructions=max(len(x.program.getBytecode()) for x in glyphs.values() if hasattr(x,'program'))

# Repeat the same cached tiles on each intersecting physical line.
# If the editor clips the first line, the next one still paints the band.
positioning="@Left = [ "+" ".join([g for bank in banks for g in bank[::TILES]])+" ]; @Tiles = [ "+" ".join(sum(banks,[]))+" ]; feature kern { "
for r in range(1,BAND):
    positioning+=f"pos anchor{r} "+" ".join(f"@{name}' <0 {r*1000} 0 0>" for name in (["Left"]+["Tiles"]*(TILES-1)))+"; "
positioning+="} kern;"
addOpenTypeFeaturesFromString(f,"languagesystem DFLT dflt; languagesystem latn dflt; feature rlig {sub uni0020 by prompt;} rlig;"+positioning)
table=f['GSUB'].table
lookups=table.LookupList.Lookup=[]
active=table.FeatureList.FeatureRecord[0].Feature.LookupListIndex=[]
def lookup(subtables,use=False):
    idx=len(lookups)
    lookups.append(otb.buildLookup(subtables,table='GSUB',extension=True))
    if use:active.append(idx)
    return idx
def single(a,b,use=False):
    return lookup([otb.buildSingleSubstSubtable(dict(zip(a,b,strict=True)))],use)
order=f.getReverseGlyphMap()
covcache={}
def cover(names):
    if isinstance(names,str):names=[names]
    k=tuple(names)
    if k not in covcache:covcache[k]=otb.buildCoverage(names,order)
    return covcache[k]
def rule(prev,target,after,idx):
    a=ot.ChainContextSubst()
    a.Format=3
    a.BacktrackCoverage=list(map(cover,prev)) # closest first
    a.InputCoverage=[cover(target)]
    a.LookAheadCoverage=list(map(cover,after))
    r=ot.SubstLookupRecord()
    r.SequenceIndex=0
    r.LookupListIndex=idx
    a.SubstLookupRecord=[r]
    return a
def chain(rules):lookup(rules,True)
end=cmap[59]
raw=[cmap[c] for c in range(32,127) if c!=59]
# Chunk completed commands. A provisional separator in the draft is
# removed by skipping raw glyphs and looking ahead to the stop.
split=lookup([otb.buildMultipleSubstSubtable({c:[c,sep] for c in raw})])
chain([rule([raw]*(W-1),raw,[raw],split)])
drop=lookup([otb.buildMultipleSubstSubtable({sep:[]})])
chain([rule([],sep,[sep]*i+[stop],drop) for i in range(5)])
lookups[active[-1]].LookupFlag=4
terminators=[end,sep]
# A document ending at a submission must rebuild every writer on cold
# open. During typing, walk back from a pending draft over the boundaries
# only. A finished sheet needs no special import prompt.
chain([rule([raw],stop,[],single([stop],[draft]))])
prior=ot.ReverseChainSingleSubst()
prior.Format=1
prior.Coverage=cover(terminators)
prior.BacktrackCoverage=[]
prior.LookAheadCoverage=[cover([draft,hidden])]
prior.Substitute=[hidden]*len(terminators)
lookup([prior],True)
lookups[active[-1]].LookupFlag=4
# Remove archived text from the glyph buffer only. The document is intact.
# One backward pass marks the bodies of archived chunks. Each glyph
# needs only its immediate successor. Delete the marked glyphs in one pass.
reverse=ot.ReverseChainSingleSubst()
reverse.Format=1
reverse.Coverage=cover(raw)
reverse.BacktrackCoverage=[]
reverse.LookAheadCoverage=[cover([dead,hidden])]
reverse.Substitute=[dead]*len(raw)
lookup([reverse],True)
erase=lookup([otb.buildMultipleSubstSubtable({dead:[]})])
chain([rule([],dead,[],erase)])
# Number only the surviving separators. Numbering before deletion
# repeatedly searched through a whole chunk for each candidate slot.
chain([rule([[prev]],hidden,[],single([hidden],[archived[i]]))
       for i,prev in enumerate([prefix,*archived[:-1]])])
erase_old=lookup([otb.buildMultipleSubstSubtable({c:[] for c in archived})])
chain([rule([],archived,[archived],erase_old)])
# Mark the slot of each submitted chunk before writer expansion.
# IgnoreLigatures steps over the raw text. Temporary tags delimit
# groups of slots so the hot writer lookup stays small.
def tag(i):
    sub=lookup([otb.buildMultipleSubstSubtable({c:[c,tags[i]] for c in terminators})])
    return rule([[tags[i-1]] if i else [prefix,bulk]],terminators,[],sub)
chain([tag(i) for i in range(N)])
lookups[active[-1]].LookupFlag=4
# Only completed input expands into writers. Incomplete text keeps its
# normal advances so the editor's own insertion point follows the draft.
# Propagate completion backwards in one pass. A draft character
# no longer tries every distance to a possible chunk terminator.
marked=ot.ReverseChainSingleSubst()
marked.Format=1
chars=sorted(BOOK,key=lambda c:order[cmap[c]])
marked.Coverage=cover([cmap[c] for c in chars])
marked.BacktrackCoverage=[]
marked.LookAheadCoverage=[cover(terminators+list(complete.values()))]
marked.Substitute=[complete[c] for c in chars]
lookup([marked],True)
# Assign the column once per source byte, then expand directly
# into the appropriate five lanes instead of numbering each lane.
chain([rule([positioned[j-1] if j else [prefix,bulk]+tags+archived],
            list(complete.values()),[],single(list(complete.values()),row))
       for j,row in enumerate(positioned)])
lookup([otb.buildMultipleSubstSubtable({
    gid:[cols[j*5+i][k] for i,k in enumerate(seq)]
    for j,row in enumerate(positioned) for gid,seq in zip(row,BOOK.values())})],True)
# Encode final chunk lengths as orders for A through ]. A split
# inside a long command still costs only one continuation marker.
chain([rule([cols[5*i+4]],end,[],lookup([otb.buildMultipleSubstSubtable(
    {end:[lengths[k] for k in BOOK[65+i]]+[ends[0]]})])) for i in range(W)])
allcols=sum(cols,[])+lengths
# Collapse five order-specific alphabets per byte to the five
# per-column writer identities. Propagate the group from the last tag.
def assign_group(ids,lane):
    previous=[prefix,bulk] if ids[0]==0 else [tags[ids[0]-1]]
    previous+=tags[ids[0]:ids[-1]]
    targets=[lane[j//5*5+k] for j in range(5*W) for k in range(5)]+lane[-5:]
    return rule([previous+lane],allcols,[],single(allcols,targets))
chain([assign_group(ids,lane) for ids,lane in zip(groups,lanes)])
def number(i,lane):
    previous=[prefix,bulk] if i==0 else [tags[i-1]]
    return rule([previous+writers[i]],lane,[],single(lane,writers[i]))
for ids,lane in zip(groups,lanes):
    chain([number(i,lane) for i in ids])
chain([rule([],ends,[tags[i]],single(ends,readers[i])) for i in range(N)])
lookup([otb.buildMultipleSubstSubtable({c:[] for c in tags})],True)
# Ignore draft glyphs only while locating the last completed command.
# The context lookup skips the draft class. Its inner substitution still targets stop.
gdef=newTable('GDEF');gdef.table=ot.GDEF();gdef.table.Version=0x10000
for attr in ('AttachList','LigCaretList','MarkAttachClassDef'):setattr(gdef.table,attr,None)
gdef.table.GlyphClassDef=ot.ClassDef()
gdef.table.GlyphClassDef.classDefs={n:2 for n in raw}
f['GDEF']=gdef
chain([rule([],draft,[],single([draft],[stop]))])
def emit(n):return lookup([otb.buildMultipleSubstSubtable({stop:[pads[0],signals[n]]})])
chain([rule([prev],stop,[],emit(i)) for i,prev in enumerate([[prefix,bulk],*[group+[archived[i]] for i,group in enumerate(readers)]])])
lookups[active[-1]].LookupFlag=4
# Count draft length a bit at a time. The partial count selects
# the next threshold, so only one backtrack per bit can match.
for bit in reversed(range(LIMIT.bit_length())):
    step=1<<bit
    chain([rule([raw]*(base+step),pads[base],[],single([pads[base]],[pads[base+step]]))
           for base in range(0,LIMIT-step+1,2*step)])
# Allow up to 48 output rows and five heading rows. Leave all later
# placeholders unhinted until they can possibly contain output.
def spread(mapping):
    return rule([],list(mapping),[],lookup([otb.buildMultipleSubstSubtable(mapping)]))
# Propagate a group through adjacent row markers, preserving their
# individual clusters. Then expand only that group's rows. Each final
# row still names its exact screen via the previous row's last tile.
def select_group(ids,rows):
    convert=single(empty,rows)
    return [rule([[signals[i+1] for i in ids]],empty[0],[],convert),
            rule([rows],empty[1:],[],convert)]
chain([r for ids,rows in zip(groups,rows_by_group) for r in select_group(ids,rows)])
def publish(i,rows):
    bank=banks[i]
    n=min(((i+1)*53+BAND-1)//BAND*BAND,H)
    mapping={c:[anchors[j%BAND]]+bank[j//BAND*TILES:(j//BAND+1)*TILES]+[gap] for j,c in enumerate(rows[:n])}
    sub=lookup([otb.buildMultipleSubstSubtable(mapping)])
    return [rule([signals[i+1]],rows[0],[],sub),rule([gap,bank[TILES-1::TILES]],rows[1:n],[],sub)]
for ids,rows in zip(groups,rows_by_group):
    chain([r for i in ids for r in publish(i,rows)])
# Only the first screens may have unused placeholders.
single(rows_by_group[0],empty,True)
chain([spread({c:[anchors[j%BAND]]+[space]*TILES+[gap] for j,c in enumerate(empty)})])
# Move the two-cell advance from the prefix to the last execution
# boundary. During drafting the archived marker carries the same prompt.
chain([rule([],prefix,[writers[0]+archived],single([prefix],[dead]))])
chain([rule([], [gid], [pads], lookup([otb.buildMultipleSubstSubtable(
    {gid:[gid,live[i]]})])) for i,group in enumerate(readers)
    for gid in [group[0],archived[i]]])
lookups[active[-1]].LookupFlag=4
# Expand after numbering and screen selection. Input continuation
# markers (reader length W+1) do not execute a command.
for start in range(0,N,64):
    lookup([otb.buildMultipleSubstSubtable({readers[i][0]:[readers[i][0]]+trains[i]
            for i in range(start,min(start+64,N))})],True)
f.recalcTimestamp=False;f['head'].fontRevision=1.510
f['head'].created=f['head'].modified=base['head'].created
path=here/'RISCFont-v1.51.ttf'
f['maxp'].recalc(f)
f.recalcBBoxes=False
fb.save(path.with_suffix(".tmp"))
path.with_suffix(".tmp").replace(path)
(here/'Prompts.txt').write_text(sheet, encoding='utf-8')
(here/'Import.txt').write_text(BULK+sheet[1:],encoding='utf-8')
print(len(glyphs),len(g.code),path.stat().st_size)
