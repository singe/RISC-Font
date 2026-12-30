"""RISC.ttf v1.0: compiler-generated RV32I guest, stock TT interpreter.

ROM instructions are mechanically predecoded at font-build time. Executable RAM
instructions are fetched and decoded at render time by TrueType bytecode. The VM alone branches,
updates registers and memory, and operates the virtual UART. No shell parsing,
guest execution, or output computation happens in the font builder or renderer.
"""
import argparse,struct,json,hashlib
from pathlib import Path
from collections import Counter
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from ttasm import *
from bits import rows

COLS,ROWS=32,4
NOUT=COLS*ROWS
MAX_INPUT=128
ROM_END=0x2800; EXT_BASE=0x6000; EXT_END=0x7800; RAM_START=0x2800; RAM_END=0x5000
INPUT=0x5400; PAYLOAD=0x5600; UART=0x5c00; GATE=0x5c04; DMA=0x5c08; COMMIT=0x5c0c; ACTIVATE=0x5c10; STATE_FLAG=0x5500
EXEC_BASE=0x2800; EXEC_MAX=1024; PAYLOAD_MAX=16+EXEC_MAX; GROUPS=(PAYLOAD_MAX+6)//7; DYN_BUDGET=1536
STATE_BASE=0x2c00; STATE_SIZE=0x18c0; PREV_SIZE=0x1580; LEGACY_SIZE=0x900; STATE_GROUPS=(STATE_SIZE+6)//7
LEGACY_BANK=0x3100; NAMED_BANKS=0x3580; CATALOGUE_END=0x44c0
SCREEN_POINTS=NOUT*35*4
MEM=256; DECODE=24000; STRIDE=8; BITMAP=44500; LUT=45500; MAP=46300; CACHE=46400
OUT=128
# Two 16-bit limbs per 32-bit register. 0..31 low, 32..63 high.
PC,STOP,STATUS,CYCLES,NEXT,PTR,RD,R1,R2,IL,IH,OFF,AL,AH,BL,BH,VL,VH,ADR,ADH,T0,T1,T2,MODE,BITBASE,BITA,BITB,BITRES,BITMUL,CURSOR,CELL,ROWIDX,PIX,POINT,CHAR,ROWVAL,CLEARPTR,SHIFT=range(64,102)
OPID,D0,D1,D2,D3,F3,F7,OPCODE,EXEC_LEN,DYN_COUNT=range(102,112)
DYNAMIC_LEN,PACK_PTR,COPY_PTR,CACHE_PTR,CACHE_MISS=range(112,117)
PACK_BASE,PACK_MAX,STATE_MODE,COMMITTED,EXPORT_PTR=range(117,122)
COPY_SRC,COPY_DST,BANK_PTR=range(122,125)
EXT_MEM=48500; EXT_DECODE=51572; SLOT_MAX=63864
STEP=1; BLOCK=2; CLEAR64=3; PIXEL=4; PAINTCELL=5; BITS=6; SH_ONE=7; DYNDECODE=8; UNPACK=9; COPY4=10; CLEAR_CACHE=11; EXPORT16=12; INIT=13; INIT_ONE=14
OP_NAMES='ILLEGAL ADD SUB SLL SLT SLTU XOR SRL SRA OR AND LUI AUIPC JAL JALR BEQ BNE BLT BGE BLTU BGEU LB LH LW LBU LHU SB SH SW FENCE EBREAK'.split()
OPS={name:16+i for i,name in enumerate(OP_NAMES)}
F3_ALU={0:'ADD',1:'SLL',2:'SLT',3:'SLTU',4:'XOR',5:'SRL',6:'OR',7:'AND'}

def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def decode(w):
    op=w&127;rd=(w>>7)&31;f3=(w>>12)&7;r1=(w>>15)&31;r2=(w>>20)&31;f7=w>>25
    name='ILLEGAL';imm=0;isimm=0
    if op in (0x13,0x33):
        name=F3_ALU[f3]
        if op==0x13:
            isimm=1;imm=sx(w>>20,12)
            if f3 in (1,5):
                imm=r2
                if f7==32 and f3==5:name='SRA'
                elif f7!=0:name='ILLEGAL'
        else:
            if f3==0 and f7==32:name='SUB'
            elif f3==5 and f7==32:name='SRA'
            elif f7!=0:name='ILLEGAL'
    elif op==0x37:name='LUI';imm=w&0xfffff000
    elif op==0x17:name='AUIPC';imm=w&0xfffff000
    elif op==0x6f:name='JAL';imm=sx(((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(w&0xff000),21)
    elif op==0x67 and f3==0:name='JALR';imm=sx(w>>20,12)
    elif op==0x63:
        name={0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'}.get(f3,'ILLEGAL')
        imm=sx(((w>>31)<<12)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)|(((w>>7)&1)<<11),13)
    elif op==3:name={0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'}.get(f3,'ILLEGAL');imm=sx(w>>20,12)
    elif op==35:name={0:'SB',1:'SH',2:'SW'}.get(f3,'ILLEGAL');imm=sx(((w>>25)<<5)|rd,12)
    elif op==0x0f and f3==0:name='FENCE'
    elif w==0x00100073:name='EBREAK'
    # Record: dispatch function, rd, rs1, rs2, two immediate limbs, operand mode.
    return name,(OPS[name],rd,r1,r2,imm&65535,(imm>>16)&65535,isimm)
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
parser.add_argument('--guest',default='rom.bin');parser.add_argument('--elf',default='shell.elf')
parser.add_argument('--manifest',type=Path,help='ROM manifest with executable ranges (default rom-manifest.json for shipped ROM)')
parser.add_argument('--text-size',type=int)
parser.add_argument('--budget',type=int)
parser.add_argument('--no-cache',action='store_true',help='benchmark runtime decode without lazy cache')
parser.add_argument('--output')
parser.add_argument('--editor', action='store_true', help='build standalone v1.4 editor font')
args=parser.parse_args()
# Allow per-byte guest transformations across 8 KiB. The glyph train
# still bounds the combined work of the pipeline and firmware.
if args.path_port:DYN_BUDGET=262144
if args.vm and not args.paging:parser.error("--vm requires --paging")
if args.paging and not (args.banks and args.pool_report and args.compact):
    parser.error('--paging requires --banks --pool-report --compact')
if args.stream_workspace:assert args.pool_report
if args.pool_report:assert args.contexts
if args.contexts:assert args.room
if args.room:
    assert args.compact
    FILE_BASE,FILE_END,FILE_POINTS=0x9000,0xc000,14000
    if args.stream_workspace:FILE_END+=3*2048
    UART_OUT,UART_SIZE,BULK_PTR=63872,1536,65408
EXT_DATA_END=EXT_END
if args.compact:
    STRIDE=6
    EXT_END=0x87c0
    EXT_MEM=39400
    EXT_DECODE=48500
    if args.contexts:
        # Resident filters and tasks only need decoded instructions. Keep
        # the byte-addressable extension through the old app catalogue.
        EXT_END=0xc000 if args.pool_report else 0x8e80
        BITMAP,LUT,MAP,CACHE,EXT_DECODE=42500,43400,44200,44400,46000
        assert CACHE+EXEC_MAX//4*STRIDE<=EXT_DECODE
    assert DECODE+ROM_END//4*STRIDE<=EXT_MEM
    EXT_DATA_END=0x7800 if args.contexts else EXT_END
    assert EXT_MEM+(EXT_DATA_END-EXT_BASE)//2<=BITMAP
    if not args.pool_report:assert EXT_DECODE+(EXT_END-EXT_BASE)//4*STRIDE<=SLOT_MAX
if args.budget is None:args.budget=8192 if args.editor else 4096
if not args.output:
    args.output = 'editor/RISC-Font-v1.4.ttf' if args.editor else 'RISC-Font-v10.ttf'
GUEST=Path(args.guest).read_bytes(); BUDGET=args.budget
assert 0<len(GUEST)<=EXT_END and (len(GUEST)<ROM_END or len(GUEST)>EXT_BASE) and 1<=BUDGET<=8192
if args.pool_report:
    from grow.rom_pool import pack
    assert len(GUEST)%4==0 and len(GUEST)>=EXT_DATA_END
    if args.banks:SLOT_MAX-=3600
    ceiling=EXT_END
    EXT_END=len(GUEST)
manifest=args.manifest
if manifest is None and args.guest=='rom.bin' and args.text_size is None:manifest=Path('rom-manifest.json')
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
def field(i):
    if args.compact:
        # High register limbs are 32 slots away. An immediate pair is contiguous.
        if i==3:return field(2)+32
        if i==5:return field(4)+1+field(4).lt(32).mul(31)
        i=(0,1,2,None,3,None,4,5)[i]
    return read(read(PTR)+i)
def record(offset):
    return offset.bin(STRIDE*16,"MUL") if args.compact else offset.mul(2)
def operand(i):return read(field(i))
def stop(code=2):e.ws(STOP,1);e.ws(STATUS,code)
def wb():
    e.ws(RD,field(1))
    e.iff(read(RD).ne(0),lambda:(e.ws(read(RD),read(VL)),e.ws(32+read(RD),read(VH))))
def norm_add(lo,hi):
    def carry():e.ws(lo,read(lo)-65536);e.ws(hi,read(hi)+1)
    e.iff(read(lo).ge(65536),carry)
    e.iff(read(hi).ge(65536),lambda:e.ws(hi,read(hi)-65536))
def norm_sub(lo,hi):
    def borrow():e.ws(lo,read(lo)+65536);e.ws(hi,read(hi)-1)
    e.iff(read(lo).lt(0),borrow)
    e.iff(read(hi).lt(0),lambda:e.ws(hi,read(hi)+65536))
def add():e.ws(VL,read(AL)+read(BL));e.ws(VH,read(AH)+read(BH));norm_add(VL,VH);wb()
def sub():e.ws(VL,read(AL)-read(BL));e.ws(VH,read(AH)-read(BH));norm_sub(VL,VH);wb()
def ult():return read(AH).lt(read(BH)).or_(read(AH).eq(read(BH)).and_(read(AL).lt(read(BL))))
def slt():
    # For same sign, unsigned comparison is sufficient; differing signs need signed ordering.
    return read(AH).ge(32768).and_(read(BH).lt(32768)).or_(read(AH).ge(32768).eq(read(BH).ge(32768)).and_(ult()))
def equal():return read(AL).eq(read(BL)).and_(read(AH).eq(read(BH)))
def cmp(cond):e.ws(VL,cond());e.ws(VH,0);wb()
def bit_chunk():
    # nibble lookup; update coefficient exactly as an integer
    e.ws(T0,read(BITA).mod(16).mul(16)+read(BITB).mod(16))
    # BITMUL is 1, 16, 256, 4096; TT MUL divides by 64.
    e.ws(BITRES,read(BITRES)+read(read(BITBASE)+read(T0)).bin(read(BITMUL).mul(64),'MUL'))
    e.ws(BITA,read(BITA).q(16));e.ws(BITB,read(BITB).q(16));e.ws(BITMUL,read(BITMUL).mul(16))
def bitop(idx):
    e.ws(BITBASE,LUT+idx*256)
    for a,b,v in [(AL,BL,VL),(AH,BH,VH)]:
        e.ws(BITA,read(a));e.ws(BITB,read(b));e.ws(BITRES,0);e.ws(BITMUL,1)
        for _ in range(4):e.call(BITS)
        e.ws(v,read(BITRES))
    wb()
def shift_one():
    pass # retained FDEF number; direct shift below uses no per-bit loop
POW2=MAP+40
def shift(mode):
    e.ws(SHIFT,read(BL).mod(32));e.ws(VL,read(AL));e.ws(VH,read(AH))
    def run():
        e.ws(T0,read(SHIFT).mod(16));e.ws(T1,read(POW2+read(T0)));e.ws(T2,read(POW2+16-read(T0)))
        def div(x,p):return read(x).bin(read(p).mul(64),'DIV')
        def mul(x,p):return read(x).bin(read(p).mul(64),'MUL')
        def mod(x,p):return read(x)-div(x,p).bin(read(p).mul(64),'MUL')
        if mode==0:
            def wide():
                e.ws(VH,mul(AL,T1).mod(65536));e.ws(VL,0)
            def narrow():
                e.ws(VH,(mul(AH,T1)+div(AL,T2)).mod(65536));e.ws(VL,mul(AL,T1).mod(65536))
            e.iff(read(SHIFT).ge(16),wide,narrow)
        else:
            def sign_fill(dst):
                if mode==2:e.iff(read(AH).ge(32768),lambda:e.ws(dst,read(dst)+65536-read(T2)))
            def wide():
                e.ws(VL,div(AH,T1));sign_fill(VL);e.ws(VH,0)
                if mode==2:e.iff(read(AH).ge(32768),lambda:e.ws(VH,65535))
            def narrow():
                e.ws(VL,div(AL,T1)+mod(AH,T1).bin(read(T2).mul(64),'MUL'));e.ws(VH,div(AH,T1));sign_fill(VH)
            e.iff(read(SHIFT).ge(16),wide,narrow)
    e.iff(read(SHIFT).ne(0),run);wb()
def lui():e.ws(VL,field(6));e.ws(VH,field(7));wb()
def auipc():e.ws(VL,field(6)+read(PC));e.ws(VH,field(7));norm_add(VL,VH);wb()
def address():
    e.ws(ADR,read(AL)+field(6));e.ws(ADH,read(AH)+field(7));norm_add(ADR,ADH)
def signed_off():
    e.ws(OFF,field(6));e.iff(field(7).eq(65535),lambda:e.ws(OFF,read(OFF)-65536))
def link():
    e.ws(VL,read(PC)+4);e.ws(VH,0);wb()
def check_target():e.iff(read(NEXT).mod(4).ne(0),stop)
def jal():
    # JAL offsets used in this ROM fit within signed 16-bit. Reject others
    # explicitly rather than truncating a 21-bit offset.
    e.iff(field(7).eq(0).or_(field(7).eq(65535)),lambda:(signed_off(),e.ws(NEXT,read(PC)+read(OFF)),link(),check_target()),stop)
def jalr():
    address()
    e.iff(read(ADH).eq(0),lambda:(e.ws(NEXT,read(ADR)-read(ADR).mod(2)),link(),check_target()),stop)
def branch(cond):
    def take():signed_off();e.ws(NEXT,read(PC)+read(OFF));check_target()
    e.iff(cond(),take)
# v1.44 packs the three 2 KiB stage workspaces in twilight points
# 29360..32431. This keeps them disjoint from path state and code banks.
def workspace_word(i):
    return 29360+(read(ADR)-0xc000).q(2)+i

def loadop(n,signed=False):
    address()
    # Contiguous read-only ROM and writable RAM; all multi-byte accesses
    # are aligned, so none can straddle the aligned ROM/RAM boundary.
    regions=read(ADR).ge(INPUT).and_(read(ADR).lt(INPUT+MAX_INPUT+2-n)).or_(read(ADR).ge(PAYLOAD).and_(read(ADR).lt(PAYLOAD+4+PAYLOAD_MAX-n+1)))
    if n==1:regions=regions.or_(read(ADR).eq(STATE_FLAG))
    valid=read(ADH).eq(0)
    if n>1:valid=valid.and_(read(ADR).mod(n).eq(0))
    def extend():
        if signed and n==1:e.iff(read(VL).ge(128),lambda:(e.ws(VL,read(VL)+65280),e.ws(VH,65535)))
        if signed and n==2:e.iff(read(VL).ge(32768),lambda:e.ws(VH,65535))
        wb()
    def body():
        e.ws(VL,read(MEM+read(ADR)));e.ws(VH,0)
        if n>=2:e.ws(VL,read(VL)+read(MEM+read(ADR)+1).mul(256))
        if n==4:e.ws(VH,read(MEM+read(ADR)+2)+read(MEM+read(ADR)+3).mul(256))
        extend()
    def wordrom(base,origin):
        ptr=base+(read(ADR)-origin).q(2)
        e.ws(VL,read(ptr));e.ws(VH,0)
        if n==1:
            e.iff(read(ADR).mod(2).eq(0),lambda:e.ws(VL,read(VL).mod(256)),lambda:e.ws(VL,read(VL).q(256)))
        if n==4:e.ws(VH,read(ptr+1))
        extend()
    def memory():
        e.iff(read(ADR).lt(RAM_END-n+1),body,
              lambda:e.iff(regions,body,
              lambda:e.iff(read(ADR).ge(EXT_BASE).and_(read(ADR).lt(EXT_DATA_END-n+1)),lambda:wordrom(EXT_MEM,EXT_BASE),stop)))
    def external():
        # The command reader keeps zone 2 on persistent twilight points.
        if args.path_port:
            lo=Expr(workspace_word(0).code+[0x46])
            if n==1:
                e.iff(read(ADR).mod(2),lambda:e.ws(VL,lo.q(256)),lambda:e.ws(VL,lo.mod(256)))
            else:e.ws(VL,lo)
            e.ws(VH,Expr(workspace_word(1).code+[0x46]) if n==4 else 0)
            extend()
            return
        def byte(i):return Expr(ex(FILE_POINTS+read(ADR)-FILE_BASE+i).code+[0x46])
        e.ws(VL,byte(0) if n==1 else byte(0)+byte(1).mul(256))
        e.ws(VH,byte(2)+byte(3).mul(256) if n==4 else 0)
        extend()
    def mapped():
        e.iff(read(ADR).ge(0xc000 if args.cabinet else FILE_BASE).and_(read(ADR).lt(FILE_END-n+1)),external,memory)
    if args.cabinet:
        def volume():
            e.ws(65512,read(ADR)+(read(ADH)-1).mul(65536) if args.division else read(ADR))
            for i in range(n):
                e.call(152)
                if i==0:e.ws(VH,0)
                limb=VL if i<2 else VH
                e.ws(limb,read(limb)+read(65513).mul(256) if i%2 else read(65513))
                if i+1<n:e.ws(65512,read(65512)+1)
            extend()
        ok=read(ADH).eq(1).and_(read(ADR).lt(49153-n))
        if args.division:
            # Two 8 KiB file apertures, plus private line buffers in evictable frames.
            ok=ok.or_(read(ADH).eq(2).and_(read(ADR).lt(16385-n))).or_(read(ADH).eq(3).and_(read(ADR).lt(49153-n)))
        if n>1:ok=ok.and_(read(ADR).mod(n).eq(0))
        def other_bank():
            if args.path_port and n==1:
                def path_access():
                    e.call(225)
                    e.ws(VH,0);extend()
                port=read(ADH).eq(2).and_(read(ADR).ge(0x4000)).and_(read(ADR).lt(0x4000+2))
                e.iff(port,path_access,lambda:e.iff(ok,volume,stop))
            else:e.iff(ok,volume,stop)
        e.iff(valid,mapped,other_bank)
    else:e.iff(valid,mapped if args.room else memory,stop)

def uart():
    output,count=(UART_OUT,UART_SIZE) if args.room else (OUT,NOUT)
    # newline advances to the beginning of the next row. Outside the display
    # the VM continues (screen output is clipped, not executed by host).
    e.ws(T0,read(BL).mod(256))
    def nl():e.ws(CURSOR,read(CURSOR).q(COLS).mul(COLS)+COLS)
    def char():
        e.iff(read(CURSOR).lt(count),lambda:(e.ws(output+read(CURSOR),read(T0)),e.ws(CURSOR,read(CURSOR)+1)))
    e.iff(read(T0).eq(10),nl,char)
if args.room:
    def block_byte():
        if args.cabinet:
            e.ws(65512,read(BULK_PTR));e.call(152);e.ws(BL,read(65513))
        else:e.ws(BL,Expr(ex(read(BULK_PTR)).code+[0x46]))
        uart()
        e.ws(BULK_PTR,read(BULK_PTR)+1)
    e.fdef(47,block_byte)
def storeop(n):
    address()
    aligned=read(ADH).eq(0)
    if n>1:aligned=aligned.and_(read(ADR).mod(n).eq(0))
    valid=read(ADR).ge(RAM_START).and_(read(ADR).lt(RAM_END-n+1))
    valid=valid.and_(read(EXEC_LEN).eq(0).or_(read(ADR).lt(EXEC_BASE-n+1)).or_(read(ADR).ge(EXEC_BASE+EXEC_MAX)))
    # Dynamic applications cannot modify installed image banks or metadata.
    valid=valid.and_(read(PC).lt(ROM_END).or_(read(PC).ge(EXT_BASE)).or_(read(ADR).lt(LEGACY_BANK-n+1)).or_(read(ADR).ge(CATALOGUE_END)))
    def body():
        e.ws(MEM+read(ADR),read(BL).mod(256))
        if n>=2:e.ws(MEM+read(ADR)+1,read(BL).q(256))
        if n==4:
            e.ws(MEM+read(ADR)+2,read(BH).mod(256));e.ws(MEM+read(ADR)+3,read(BH).q(256))
    def notram():
        if n==1:e.iff(read(ADH).eq(0).and_(read(ADR).eq(UART)),uart,stop)
        elif n==4:
            def gate():
                def seal():
                    e.ws(EXEC_LEN,read(BL))
                    # No instruction fetch while open; invalidate the lazy
                    # decoder when sealing the next overlay, before fetch.
                    e.iff(read(BL).ne(0),lambda:(e.ws(CACHE_PTR,CACHE),e.loop(EXEC_MAX//64,CLEAR_CACHE)))
                e.iff(read(BH).eq(0).and_(read(BL).lt(EXEC_MAX+1)).and_(read(BL).mod(4).eq(0)),seal,stop)
            def transfer(install):
                def copy():
                    # Slot zero is the legacy image. Slots 1–3 are named banks.
                    e.ws(BANK_PTR,MEM+LEGACY_BANK)
                    e.iff(read(BH).ne(0),lambda:e.ws(BANK_PTR,MEM+NAMED_BANKS+(read(BH)-1).mul(1024)))
                    if install:
                        e.ws(COPY_SRC,MEM+PAYLOAD+20);e.ws(COPY_DST,read(BANK_PTR))
                    else:
                        e.ws(COPY_SRC,read(BANK_PTR));e.ws(COPY_DST,MEM+EXEC_BASE)
                    e.ws(COPY_PTR,0);e.loop(read(BL).q(4),COPY4)
                valid=read(EXEC_LEN).eq(0).and_(read(BH).lt(4)).and_(read(BL).ge(4)).and_(read(BL).lt(EXEC_MAX+1)).and_(read(BL).mod(4).eq(0))
                if install:
                    count=read(MEM+PAYLOAD)+read(MEM+PAYLOAD+1).mul(256)
                    valid=valid.and_(count.eq(read(BL)+16))
                e.iff(valid,copy,stop)
            def control():
                e.cases(read(ADR),[(GATE,gate),(DMA,lambda:transfer(True)),(ACTIVATE,lambda:transfer(False)),(COMMIT,lambda:e.iff(read(BH).eq(0).and_(read(BL).ge(1).and_(read(BL).lt(4))),lambda:e.ws(COMMITTED,read(BL)),stop))],stop)
            e.iff(read(ADH).eq(0).and_(read(PC).lt(ROM_END)),control,stop)
        else:stop()
    def ordinary():
        e.iff(read(ADR).ge(CATALOGUE_END).and_(read(ADR).lt(RAM_END-n+1)),body,lambda:e.iff(valid,body,notram))
    def file_write():
        if args.path_port:
            at=workspace_word(0)
            if n==1:
                old=Expr(at.code+[0x46])
                b=read(BL).mod(256)
                e.iff(read(ADR).mod(2),lambda:e.put(at,old.mod(256)+b.mul(256),'SCFS'),
                      lambda:e.put(at,old.q(256).mul(256)+b,'SCFS'))
            else:
                e.put(at,read(BL),'SCFS')
                if n==4:e.put(workspace_word(1),read(BH),'SCFS')
            return
        for i in range(n):
            limb=read(BL if i<2 else BH)
            e.put(FILE_POINTS+read(ADR)-FILE_BASE+i,limb.q(256) if i%2 else limb.mod(256),'SCFS')
    def ports():
        if args.cabinet:
            def send():
                valid=(read(BULK_PTR)+read(BL)).lt(49153).and_(read(BL).lt(1525))
                e.iff(valid,lambda:e.iff(read(BL).gt(0),lambda:e.loop(read(BL),47)),stop)
            e.iff(read(ADR).eq(0x5c14),lambda:e.ws(BULK_PTR,read(BL)),send)
            return
        # Only the guest ROM's stdout fast path uses the bounded block port.
        def copy():
            ptr=read(BULK_PTR)
            ok=ptr.ge(FILE_POINTS).and_((ptr+read(BL)).lt(FILE_POINTS+FILE_END-FILE_BASE+1))
            e.iff(ok.and_(read(BL).lt(1525)),lambda:e.iff(read(BL).gt(0),lambda:e.loop(read(BL),47)),stop)
        e.iff(read(ADR).eq(0x5c14),lambda:e.ws(BULK_PTR,FILE_POINTS+read(BL)-FILE_BASE),copy)
    def extended():
        def other():
            if n==4:
                port=read(ADR).eq(0x5c14).or_(read(ADR).eq(0x5c18))
                e.iff(port.and_(read(PC).ge(EXT_BASE)).and_(read(BH).eq(read(ADR).eq(0x5c14) if args.cabinet else 0)),ports,ordinary)
            else:ordinary()
        e.iff(read(ADR).ge(0xc000 if args.cabinet else FILE_BASE).and_(read(ADR).lt(FILE_END-n+1)),file_write,other)
    if args.cabinet:
        def volume():
            e.ws(65512,read(ADR)+(read(ADH)-1).mul(65536) if args.division else read(ADR))
            for i in range(n):
                limb=read(BL if i<2 else BH)
                e.ws(65513,limb.q(256) if i%2 else limb.mod(256))
                e.call(153)
                if i+1<n:e.ws(65512,read(65512)+1)
        ok=read(ADH).eq(1).and_(read(ADR).lt(49153-n))
        if args.division:
            # Two 8 KiB file apertures, plus private line buffers in evictable frames.
            ok=ok.or_(read(ADH).eq(2).and_(read(ADR).lt(16385-n))).or_(read(ADH).eq(3).and_(read(ADR).lt(49153-n)))
        if n>1:ok=ok.and_(read(ADR).mod(n).eq(0))
        def other_bank():
            if args.path_port and n==1:
                port=read(ADH).eq(2).and_(read(ADR).ge(0x4000)).and_(read(ADR).lt(0x4000+129))
                bank=read(ADH).eq(2).and_(read(ADR).eq(0x4081)).and_(read(PC).ge(EXT_BASE))
                e.iff(bank,lambda:e.call(232),lambda:e.iff(port,lambda:e.call(226),lambda:e.iff(ok,volume,stop)))
            else:e.iff(ok,volume,stop)
        e.iff(aligned,extended,other_bank)
    else:e.iff(aligned,extended if args.room else ordinary,stop)
# Runtime decoder. Fetch four *guest RAM bytes*, extract instruction fields
# with standard TT integer arithmetic, and dispatch only fixed FDEF handlers.
# Lazy cache records are populated only by this TT decoder, never by the host.
def dyn_decode():
    for i,slot in enumerate((D0,D1,D2,D3)):
        e.ws(slot,read(MEM+read(PC)+i))
    e.ws(OPCODE,read(D0).mod(128))
    e.ws(RD,read(D0).q(128)+read(D1).mod(16).mul(2))
    e.ws(F3,read(D1).q(16).mod(8))
    e.ws(R1,read(D1).q(128)+read(D2).mod(16).mul(2))
    e.ws(R2,read(D2).q(16)+read(D3).mod(2).mul(16))
    e.ws(F7,read(D3).q(2))
    e.ws(OPID,OPS['ILLEGAL']);e.ws(IL,0);e.ws(IH,0);e.ws(MODE,0)
    def op(name):e.ws(OPID,OPS[name])
    def table(n):e.ws(OPID,read(MAP+n*8+read(F3)))
    def sign(bits):
        e.iff(read(IL).ge(1<<(bits-1)),lambda:(e.ws(IL,read(IL)+65536-(1<<bits)),e.ws(IH,65535)))
    def itype():
        e.ws(IL,read(D2).q(16)+read(D3).mul(16));sign(12)
    def alu_imm():
        e.ws(MODE,1);table(0)
        def shiftimm():
            e.ws(IL,read(R2))
            e.iff(read(F7).eq(32).and_(read(F3).eq(5)),lambda:op('SRA'),
                  lambda:e.iff(read(F7).ne(0),lambda:op('ILLEGAL')))
        e.iff(read(F3).eq(1).or_(read(F3).eq(5)),shiftimm,itype)
    def alu_reg():
        table(0)
        def alt():
            e.cases(read(F3),[(0,lambda:op('SUB')),(5,lambda:op('SRA'))],lambda:op('ILLEGAL'))
        e.iff(read(F7).eq(32),alt,lambda:e.iff(read(F7).ne(0),lambda:op('ILLEGAL')))
    def upper(name):
        op(name);e.ws(IL,read(D1).q(16).mul(4096));e.ws(IH,read(D2)+read(D3).mul(256))
    def jtype():
        op('JAL')
        e.ws(IL,read(D1).q(16).mul(4096)+read(D2).q(4*4).mod(2).mul(2048)
             +read(D2).q(32).mul(2)+read(D3).mod(128).mul(16))
        e.ws(IH,read(D2).mod(16)+read(D3).q(128).mul(16))
        e.iff(read(IH).ge(16),lambda:e.ws(IH,read(IH)+65504))
    def jalrtype():e.iff(read(F3).eq(0),lambda:(op('JALR'),itype()))
    def btype():
        table(1)
        e.ws(IL,read(D0).q(128).mul(2048)+read(D1).mod(16).mul(2)
             +read(F7).mod(64).mul(32)+read(D3).q(128).mul(4096));sign(13)
    def loads():table(2);itype()
    def stores():
        table(3);e.ws(IL,read(RD)+read(F7).mul(32));sign(12)
    def fence():e.iff(read(F3).eq(0),lambda:op('FENCE'))
    def system():
        e.iff(read(D0).eq(0x73).and_(read(D1).eq(0)).and_(read(D2).eq(0x10)).and_(read(D3).eq(0)),lambda:op('EBREAK'))
    e.cases(read(OPCODE),[(0x13,alu_imm),(0x33,alu_reg),(0x37,lambda:upper('LUI')),
      (0x17,lambda:upper('AUIPC')),(0x6f,jtype),(0x67,jalrtype),(0x63,btype),
      (3,loads),(35,stores),(15,fence),(0x73,system)],lambda:None)

def execute():
    e.ws(NEXT,read(PC)+4);e.call(read(OPID));e.ws(PC,read(NEXT))
def step():
    def fetch_rom(base,offset):
        if args.pool_report:
            # PCs are aligned. TrueType MUL scales by 1/64, so 16 gives PC/4.
            e.ws(PTR,read(base+offset.bin(16,"MUL")))
        else:e.ws(PTR,base+record(offset))
    def rom():fetch_rom(DECODE,read(PC))
    def ram():
        def fetch():
            def decode_cached():
                e.ws(DYN_COUNT,read(DYN_COUNT)+1)
                e.ws(PTR,CACHE+record(read(PC)-EXEC_BASE))
                def miss():
                    e.call(DYNDECODE)
                    for i,v in enumerate((read(OPID),read(RD),read(R1),32+read(R1))):e.ws(read(PTR)+i,v)
                    tail=read(PTR)+STRIDE-2 if args.compact else read(PTR)+6
                    def imm():
                        e.ws(tail-1 if args.compact else read(PTR)+4,tail)
                        if not args.compact:e.ws(read(PTR)+5,read(PTR)+7)
                    def reg():
                        e.ws(tail-1 if args.compact else read(PTR)+4,read(R2))
                        if not args.compact:e.ws(read(PTR)+5,32+read(R2))
                    e.iff(read(MODE).eq(1),imm,reg)
                    e.ws(tail,read(IL));e.ws(tail+1 if args.compact else read(PTR)+7,read(IH))
                if args.no_cache:miss()
                else:e.iff(field(0).eq(0),miss)
            e.iff(read(DYN_COUNT).lt(DYN_BUDGET),decode_cached,lambda:stop(3))
        e.iff((read(PC)+4).lt(EXEC_BASE+read(EXEC_LEN)+1),fetch,stop)
    def high():
        if not args.banks:return stop()
        if args.paging:
            stride=5120 if args.vm else 1600
            def paged(i):
                # The virtual offset never changes when its page is evicted.
                # Yield before dispatch, leaving the faulting PC unchanged.
                off=read(PC)-(0xc000+stride*i)
                local=off-read(65424+i)
                def inside():
                    e.iff(local.ge(0).and_(local.lt(read(65414+i))),
                          lambda:e.ws(PTR,SLOT_MAX+1200*i+record(local)),
                          lambda:stop(4+i))
                e.iff(off.lt(read(65427+i)),inside,stop)
            e.iff(read(PC).ge(0xc000).and_(read(PC).lt(0xc000+3*stride)),
                  lambda:e.iff(read(PC).lt(0xc000+stride),lambda:paged(0),
                     lambda:e.iff(read(PC).lt(0xc000+2*stride),lambda:paged(1),lambda:paged(2))),stop)
            return
        def window(i):
            offset=read(PC)-(0xc000+800*i)
            e.iff(offset.lt(read(65414+i)),lambda:e.ws(PTR,SLOT_MAX+1200*i+record(offset)),stop)
        e.iff(read(PC).ge(0xc000).and_(read(PC).lt(0xc000+2400)),
              lambda:e.iff(read(PC).lt(0xc000+800),lambda:window(0),
                         lambda:e.iff(read(PC).lt(0xc000+1600),lambda:window(1),lambda:window(2))),stop)
    def aligned():
        e.iff(read(PC).lt(ROM_END),rom,lambda:e.iff(read(PC).lt(EXEC_BASE+EXEC_MAX),ram,
              lambda:e.iff(read(PC).ge(EXT_BASE).and_(read(PC).lt(EXT_END)),
              lambda:fetch_rom(DECODE+ROM_END//4 if args.pool_report else EXT_DECODE,read(PC)-EXT_BASE),high)))
        def decoded():
            # Only the generator and the fixed TT decoder can populate these
            # storage records: zero is the sole non-executable sentinel.
            # Every nonzero record is one of OPS; ILLEGAL is a trapping FDEF.
            e.ws(OPID,field(0));e.iff(read(OPID).ne(0),execute,stop)
        e.iff(read(STOP).eq(0),decoded)
    e.iff(read(STOP).eq(0),lambda:e.iff(read(PC).ge(0),aligned,stop))
def block():e.iff(read(STOP).eq(0),lambda:e.loop(128,STEP))
def clear64():
    for i in range(64):e.ws(read(CLEARPTR)+i,0)
    e.ws(CLEARPTR,read(CLEARPTR)+64)
def clear_cache():
    for i in range(16):e.ws(read(CACHE_PTR)+i*STRIDE,0)
    e.ws(CACHE_PTR,read(CACHE_PTR)+16*STRIDE)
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
            e.ws(ROWVAL,read(BITMAP+read(CHAR).mul(7)+row))
            def dots():
                for col in range(5):e.call(PIXEL)
            e.iff(read(ROWVAL).ne(0),dots,lambda:e.ws(POINT,read(POINT)+20))
    # Blank points are already collapsed. Do no per-dot work for empty cells.
    e.iff(read(CHAR).ne(0).and_(read(CHAR).ne(32)),paint,lambda:e.ws(POINT,read(POINT)+140))
    e.ws(CELL,read(CELL)+1)

for n,func in [(STEP,step),(BLOCK,block),(CLEAR64,clear64),(PIXEL,pixel),(PAINTCELL,paintcell),(BITS,bit_chunk),(SH_ONE,shift_one),(DYNDECODE,dyn_decode),(UNPACK,unpack),(COPY4,copy4),(CLEAR_CACHE,clear_cache),(EXPORT16,export16)]:
    e.fdef(n,func)
funcs={'ILLEGAL':stop,'ADD':add,'SUB':sub,'SLL':lambda:shift(0),'SLT':lambda:cmp(slt),'SLTU':lambda:cmp(ult),'XOR':lambda:bitop(1),
'SRL':lambda:shift(1),'SRA':lambda:shift(2),'OR':lambda:bitop(2),'AND':lambda:bitop(0),'LUI':lui,'AUIPC':auipc,'JAL':jal,'JALR':jalr,
'BEQ':lambda:branch(equal),'BNE':lambda:branch(lambda:equal().not_()),'BLT':lambda:branch(slt),'BGE':lambda:branch(lambda:slt().not_()),
'BLTU':lambda:branch(ult),'BGEU':lambda:branch(lambda:ult().not_()),'LB':lambda:loadop(1,True),'LH':lambda:loadop(2,True),
'LW':lambda:loadop(4),'LBU':lambda:loadop(1),'LHU':lambda:loadop(2),'SB':lambda:storeop(1),'SH':lambda:storeop(2),
'SW':lambda:storeop(4),'FENCE':lambda:None,'EBREAK':lambda:stop(1)}
# Fetch only the operands actually used by the chosen handler.
# Loads/JALR need rs1, not rs2; LUI/AUIPC/JAL and terminal instructions
# need neither. Saves stock TT opcodes on every instruction of those kinds.
no_operands={'ILLEGAL','LUI','AUIPC','JAL','FENCE','EBREAK'}
one_operand={'JALR','LB','LH','LW','LBU','LHU'}
def handler(op):
    if op not in no_operands:
        e.ws(AL,operand(2));e.ws(AH,operand(3))
    if op not in no_operands|one_operand:
        e.ws(BL,operand(4));e.ws(BH,operand(5))
    funcs[op]()
for op,n in OPS.items():e.fdef(n,lambda op=op:handler(op))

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
if len(GUEST)>EXT_BASE:init_bulk(EXT_MEM,packed_words(GUEST[EXT_BASE:EXT_DATA_END]))
def init_decode(base,lo,hi):
    recs=[]
    for addr in range(lo,hi,4):
        slot=base+(addr-lo)//4*STRIDE
        if addr in decoded:
            op,rd,r1,r2,il,ih,mode=decoded[addr][1]
            if args.compact:recs.extend((op,rd,r1,slot+4 if mode else r2,il,ih))
            else:recs.extend((op,rd,r1,32+r1,slot+6 if mode else r2,slot+7 if mode else 32+r2,il,ih))
        else:recs.extend((0,)*STRIDE)
    init_bulk(base,recs)
if args.pool_report:
    blocks,stats=pack(decoded,EXT_END,DECODE,EXT_MEM,EXT_DECODE,SLOT_MAX,ROM_END,EXT_BASE,ceiling)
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
    if len(GUEST)>EXT_BASE:init_decode(EXT_DECODE,EXT_BASE,EXT_END)
# Custom test ROMs have no extension; fresh FreeType storage is zero.
init_bulk(BITMAP,(x for c in range(128) for x in rows(c)))
for j,fn in enumerate([lambda a,b:a&b,lambda a,b:a^b,lambda a,b:a|b]):
    init_bulk(LUT+j*256,(fn(a,b) for a in range(16) for b in range(16)))
init_bulk(POW2,(1<<i for i in range(16)));prep.ws(POW2+16,65536)
maps=[F3_ALU,{0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'},
      {0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'},{0:'SB',1:'SH',2:'SW'}]
for i,m in enumerate(maps):
    init_bulk(MAP+i*8,(OPS[m.get(j,'ILLEGAL')] for j in range(8)))
g=Emitter()
for i in range(128+NOUT):g.ws(i,0)
g.ws(CLEARPTR,MEM+RAM_START);g.loop((RAM_END-RAM_START)//64,CLEAR64)
# 32 normalized F2DOT14 coordinates, each containing two seven-bit ASCII bytes.
# Axes have range 0..16384, so packed coordinate is literally the 14-bit integer.
g.ws(CLEARPTR,MEM+PAYLOAD);g.loop((4+GROUPS*7+63)//64,CLEAR64)
g.ws(CACHE_PTR,CACHE);g.loop(EXEC_MAX//64,CLEAR_CACHE)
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
    from editor_font import build_editor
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
maxp=fb.font['maxp'];maxp.maxStorage=SLOT_MAX;maxp.maxFunctionDefs=max(OPS.values())+1
maxp.maxStackElements=4608;maxp.maxZones=2;maxp.maxTwilightPoints=0;maxp.maxInstructionDefs=0;maxp.maxSizeOfInstructions=len(g.code)
fb.font.recalcTimestamp=False
fb.font['head'].created=fb.font['head'].modified=3860000000
fb.save(args.output)
print('bytecode fpgm/prep/glyph',len(e.code),len(prep.code),len(g.code),'file',Path(args.output).stat().st_size,'budget',BUDGET)
