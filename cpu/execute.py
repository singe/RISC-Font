"""Emit the RV32I execution loop, RAM decoder and instruction handlers."""
from dataclasses import dataclass
from font.ttasm import Expr, ex, read
from cpu.isa import *


@dataclass
class MemoryMap:
    """Storage addresses shared by the CPU emitter and font initializers."""
    EXT_END: int = 0x7800
    DYN_BUDGET: int = 1536
    STRIDE: int = 8
    BITMAP: int = 44500
    LUT: int = 45500
    MAP: int = 46300
    CACHE: int = 46400
    EXT_MEM: int = 48500
    EXT_DECODE: int = 51572
    SLOT_MAX: int = 63864
    EXT_DATA_END: int = 0x7800
    FILE_BASE: int = 0
    FILE_END: int = 0
    FILE_POINTS: int = 0
    UART_OUT: int = 0
    UART_SIZE: int = 0
    BULK_PTR: int = 0


def emit_cpu(e, args, slots, clear64, pixel, paintcell, unpack, copy4, clear_cache, export16):
    """Register CPU and host functions in the release bytecode order."""
    def field(i):
        if args.compact:
            # High register limbs are 32 slots away. An immediate pair is contiguous.
            if i==3:return field(2)+32
            if i==5:return field(4)+1+field(4).lt(32).mul(31)
            i=(0,1,2,None,3,None,4,5)[i]
        return read(read(PTR)+i)
    def record(offset):
        return offset.bin(slots.STRIDE*16,"MUL") if args.compact else offset.mul(2)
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
        e.ws(BITBASE,slots.LUT+idx*256)
        for a,b,v in [(AL,BL,VL),(AH,BH,VH)]:
            e.ws(BITA,read(a));e.ws(BITB,read(b));e.ws(BITRES,0);e.ws(BITMUL,1)
            for _ in range(4):e.call(BITS)
            e.ws(v,read(BITRES))
        wb()
    def shift_one():
        pass # retained FDEF number; direct shift below uses no per-bit loop
    def shift(mode):
        e.ws(SHIFT,read(BL).mod(32));e.ws(VL,read(AL));e.ws(VH,read(AH))
        def run():
            e.ws(T0,read(SHIFT).mod(16));e.ws(T1,read((slots.MAP+40)+read(T0)));e.ws(T2,read((slots.MAP+40)+16-read(T0)))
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
                  lambda:e.iff(read(ADR).ge(EXT_BASE).and_(read(ADR).lt(slots.EXT_DATA_END-n+1)),lambda:wordrom(slots.EXT_MEM,EXT_BASE),stop)))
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
            def byte(i):return Expr(ex(slots.FILE_POINTS+read(ADR)-slots.FILE_BASE+i).code+[0x46])
            e.ws(VL,byte(0) if n==1 else byte(0)+byte(1).mul(256))
            e.ws(VH,byte(2)+byte(3).mul(256) if n==4 else 0)
            extend()
        def mapped():
            e.iff(read(ADR).ge(0xc000 if args.cabinet else slots.FILE_BASE).and_(read(ADR).lt(slots.FILE_END-n+1)),external,memory)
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
                    def terminal():
                        e.call(265)
                        e.ws(VH,0);extend()
                    console=read(ADH).eq(2).and_(read(ADR).q(2).eq(0x2041)).and_(read(PC).ge(EXT_BASE))
                    e.iff(port,path_access,lambda:e.iff(console,terminal,lambda:e.iff(ok,volume,stop)))
                else:e.iff(ok,volume,stop)
            e.iff(valid,mapped,other_bank)
        else:e.iff(valid,mapped if args.room else memory,stop)

    def uart():
        output,count=(slots.UART_OUT,slots.UART_SIZE) if args.room else (OUT,NOUT)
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
                e.ws(65512,read(slots.BULK_PTR));e.call(152);e.ws(BL,read(65513))
            else:e.ws(BL,Expr(ex(read(slots.BULK_PTR)).code+[0x46]))
            uart()
            e.ws(slots.BULK_PTR,read(slots.BULK_PTR)+1)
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
                        e.iff(read(BL).ne(0),lambda:(e.ws(CACHE_PTR,slots.CACHE),e.loop(EXEC_MAX//64,CLEAR_CACHE)))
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
                e.put(slots.FILE_POINTS+read(ADR)-slots.FILE_BASE+i,limb.q(256) if i%2 else limb.mod(256),'SCFS')
        def ports():
            if args.cabinet:
                def send():
                    valid=(read(slots.BULK_PTR)+read(BL)).lt(49153).and_(read(BL).lt(1525))
                    e.iff(valid,lambda:e.iff(read(BL).gt(0),lambda:e.loop(read(BL),47)),stop)
                e.iff(read(ADR).eq(0x5c14),lambda:e.ws(slots.BULK_PTR,read(BL)),send)
                return
            # Only the guest ROM's stdout fast path uses the bounded block port.
            def copy():
                ptr=read(slots.BULK_PTR)
                ok=ptr.ge(slots.FILE_POINTS).and_((ptr+read(BL)).lt(slots.FILE_POINTS+slots.FILE_END-slots.FILE_BASE+1))
                e.iff(ok.and_(read(BL).lt(1525)),lambda:e.iff(read(BL).gt(0),lambda:e.loop(read(BL),47)),stop)
            e.iff(read(ADR).eq(0x5c14),lambda:e.ws(slots.BULK_PTR,slots.FILE_POINTS+read(BL)-slots.FILE_BASE),copy)
        def extended():
            def other():
                if n==4:
                    port=read(ADR).eq(0x5c14).or_(read(ADR).eq(0x5c18))
                    e.iff(port.and_(read(PC).ge(EXT_BASE)).and_(read(BH).eq(read(ADR).eq(0x5c14) if args.cabinet else 0)),ports,ordinary)
                else:ordinary()
            e.iff(read(ADR).ge(0xc000 if args.cabinet else slots.FILE_BASE).and_(read(ADR).lt(slots.FILE_END-n+1)),file_write,other)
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
        def table(n):e.ws(OPID,read(slots.MAP+n*8+read(F3)))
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
                    e.ws(PTR,slots.CACHE+record(read(PC)-EXEC_BASE))
                    def miss():
                        e.call(DYNDECODE)
                        for i,v in enumerate((read(OPID),read(RD),read(R1),32+read(R1))):e.ws(read(PTR)+i,v)
                        tail=read(PTR)+slots.STRIDE-2 if args.compact else read(PTR)+6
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
                e.iff(read(DYN_COUNT).lt(slots.DYN_BUDGET),decode_cached,lambda:stop(3))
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
                              lambda:e.ws(PTR,slots.SLOT_MAX+1200*i+record(local)),
                              lambda:stop(4+i))
                    e.iff(off.lt(read(65427+i)),inside,stop)
                e.iff(read(PC).ge(0xc000).and_(read(PC).lt(0xc000+3*stride)),
                      lambda:e.iff(read(PC).lt(0xc000+stride),lambda:paged(0),
                         lambda:e.iff(read(PC).lt(0xc000+2*stride),lambda:paged(1),lambda:paged(2))),stop)
                return
            def window(i):
                offset=read(PC)-(0xc000+800*i)
                e.iff(offset.lt(read(65414+i)),lambda:e.ws(PTR,slots.SLOT_MAX+1200*i+record(offset)),stop)
            e.iff(read(PC).ge(0xc000).and_(read(PC).lt(0xc000+2400)),
                  lambda:e.iff(read(PC).lt(0xc000+800),lambda:window(0),
                             lambda:e.iff(read(PC).lt(0xc000+1600),lambda:window(1),lambda:window(2))),stop)
        def aligned():
            e.iff(read(PC).lt(ROM_END),rom,lambda:e.iff(read(PC).lt(EXEC_BASE+EXEC_MAX),ram,
                  lambda:e.iff(read(PC).ge(EXT_BASE).and_(read(PC).lt(slots.EXT_END)),
                  lambda:fetch_rom(DECODE+ROM_END//4 if args.pool_report else slots.EXT_DECODE,read(PC)-EXT_BASE),high)))
            def decoded():
                # Only the generator and the fixed TT decoder can populate these
                # storage records: zero is the sole non-executable sentinel.
                # Every nonzero record is one of OPS; ILLEGAL is a trapping FDEF.
                e.ws(OPID,field(0));e.iff(read(OPID).ne(0),execute,stop)
            e.iff(read(STOP).eq(0),decoded)
        e.iff(read(STOP).eq(0),lambda:e.iff(read(PC).ge(0),aligned,stop))
    def block():e.iff(read(STOP).eq(0),lambda:e.loop(128,STEP))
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
