"""Font-resident file decoders, execute bits and the transient ./ loader."""
from font.ttasm import read,ex
from kernel.disk import pt,div,physical,blocks,size,INPUT,UART,STATUS,DIRECTORY,WIDTH,REC,COUNT,USED
from kernel import upload,dirs
from compiler import tinycc
from cpu.isa import PAYLOAD_MAX, EXEC_MAX

# Gap between the first 192 disk blocks and the saved CPU frame.
# One execute bit per directory entry survives rename and document replay.
PERM=14000+192*64
MODE=PERM+32
SAVED=MODE+1
REGS=SAVED+129
LIMIT=upload.LIMIT
assert REGS+64<=32432
assert LIMIT<65531
def permission(record):
    return PERM+div(record-DIRECTORY,WIDTH)

# These scratch cells are saved and restored before starting the CPU.
# 5, 8, 11, 12, 14 match the disk directory lookup ABI (FDEF 166).
EMPTY,FOUND,LENGTH,BEGIN,RC=5,8,11,12,14
SRC,DST,N,I,C,T,BITS,ACC,VALUE,PAD,END,WORD,AT,ARG,NEED,COUNT_OUT,FORMAT=range(32,49)
BUF=256+0x5600+4
ENTRY,TEXT,BANK,IMAGE=[256+x for x in (0x2c0c,0x2c10,0x3500,0x3100)]
EXEC,SCRIPT,OK,MISSING,DENIED,BAD,SYNTAX,FULL,INVALID=range(1,10)

# Immutable executable banks live between the path port and CPU frame.
PUBLISH_BUFFER=270
COMPILE_ERROR,SOURCE_FULL,IMAGE_FULL,CC_FULL=range(10,14)
PIPE,LOADED,SLOT,CURRENT=range(27400,27404)
TEXTS,SIZES,IMAGES=27404,27408,27416
assert IMAGES+3*512<=29360  # packed workspaces start here
def emit(g,total,labels):
    w=g.ws
    def put(i,v):g.put(i,v,'SCFS')
    def mode(m):put(MODE,m)
    def prefix(s):
        ok=read(total).ge(len(s))
        for i,b in enumerate(s.encode()):ok=ok.and_(read(INPUT+i).eq(b))
        return ok
    def lookup(addr):
        w(BEGIN,addr);w(RC,0);g.call(166)
    def source(addr):
        lookup(addr);w(SRC,read(FOUND))
        g.iff(read(SRC).eq(0).or_(dirs.isdir(read(SRC))),lambda:(w(SRC,0),mode(MISSING)))
    def exactly():
        return (read(BEGIN)+read(LENGTH)).eq(INPUT+read(total))
    def chmod():
        source(INPUT+9)
        g.iff(read(SRC),lambda:g.iff(exactly(),lambda:put(permission(read(SRC)),read(INPUT+6).eq(43)),lambda:mode(SYNTAX)))

    # Directory data blocks store three bytes per twilight point.
    def addr(record,i):
        return physical(pt(record+13+i.q(64)))+i.mod(64)
    def getbyte():
        w(AT,div(read(I),3))
        w(WORD,pt(addr(read(SRC),read(AT))))
        lane=read(I)-read(AT).mul(3)
        g.cases(lane,[(0,lambda:w(C,read(WORD).mod(256))),
                      (1,lambda:w(C,read(WORD).q(256).mod(256)))],
                lambda:w(C,read(WORD).q(65536)))
        w(I,read(I)+1)
    def stage():
        g.iff(read(COUNT_OUT).lt(PAYLOAD_MAX),lambda:w(BUF+read(COUNT_OUT),read(VALUE)),lambda:mode(INVALID))
        w(COUNT_OUT,read(COUNT_OUT)+1)
    def between(a,b):
        return read(C).ge(ord(a)).and_(read(C).lt(ord(b)+1))
    def accept(base,bias):
        w(T,read(C)-ord(base)+bias)
    def consume():
        def hexchar():
            g.iff(between('0','9'),lambda:accept('0',0),
                lambda:g.iff(between('a','f'),lambda:accept('a',10),
                lambda:g.iff(between('A','F'),lambda:accept('A',10),lambda:mode(INVALID))))
            def low():
                w(VALUE,read(ACC).mul(16)+read(T));stage();w(BITS,0)
            g.iff(read(BITS),low,lambda:(w(ACC,read(T)),w(BITS,4)))
        def sextet():
            g.iff(read(PAD),lambda:mode(INVALID))
            g.iff(between('A','Z'),lambda:accept('A',0),
                lambda:g.iff(between('a','z'),lambda:accept('a',26),
                lambda:g.iff(between('0','9'),lambda:accept('0',52),
                lambda:g.cases(read(C),[(43,lambda:w(T,62)),(47,lambda:w(T,63))],lambda:mode(INVALID)))))
            w(ACC,read(ACC).mul(64)+read(T))
            def byte(d):
                w(VALUE,read(ACC).q(d));stage();w(ACC,read(ACC).mod(d))
            g.cases(read(BITS),[(6,lambda:byte(16)),(4,lambda:byte(4)),(2,lambda:byte(1))],lambda:None)
            w(BITS,(read(BITS)+6).mod(8))
        def digit():
            g.iff(read(FORMAT),hexchar,lambda:g.iff(read(C).eq(61),lambda:w(PAD,read(PAD)+1),sextet))
        space=read(C).eq(32).or_(read(C).eq(10)).or_(read(C).eq(13)).or_(read(C).eq(9))
        g.iff(space.not_().and_(pt(MODE).eq(OK)),digit)
    def decodeword():
        w(WORD,pt(addr(read(SRC),read(I))))
        for j in range(3):
            def one():
                w(C,read(WORD).q(256**j).mod(256));g.call(201)
            g.iff((read(I).mul(3)+j).lt(read(N)),one)
        w(I,read(I)+1)
    def saveword():
        w(AT,read(I).mul(3));w(WORD,read(BUF+read(AT)))
        for k in (1,2):
            g.iff((read(AT)+k).lt(read(COUNT_OUT)),lambda:w(WORD,read(WORD)+read(BUF+read(AT)+k).mul(256**k)))
        put(addr(read(DST),read(I)),read(WORD));w(I,read(I)+1)
    def store(whole=1,executable=0):
        # Lookup and allocation only after validating every input character.
        lookup(read(END))
        w(DST,read(FOUND))
        g.iff(read(DST).eq(0),lambda:w(DST,read(EMPTY)))
        def update():
            w(REC,read(DST))
            w(NEED,blocks(read(COUNT_OUT))-pt(read(REC)+12))
            def apply():
                g.iff(read(NEED).gt(0),lambda:g.loop(read(NEED),156))
                dirs.create_name(g,read(DST))
                for i in range(4):put(read(DST)+8+i,read(COUNT_OUT).q(256**i).mod(256))
                w(I,0)
                g.iff(read(COUNT_OUT),lambda:g.loop(div(read(COUNT_OUT)+2,3),203))
                g.call(162);put(permission(read(DST)),executable)
            g.iff((pt(USED)+read(NEED)).gt(COUNT),lambda:mode(FULL),apply)
        g.iff(read(RC).or_(read(FOUND).and_(dirs.isdir(read(FOUND)))).or_(exactly().not_().and_(whole)).or_(read(DST).eq(read(SRC))),lambda:mode(SYNTAX),
            lambda:g.iff(read(DST),update,lambda:mode(FULL)))
    g.fdef(PUBLISH_BUFFER,lambda:store(False))
    def decode(ishex):
        source(INPUT+10)
        w(END,read(BEGIN)+read(LENGTH))
        valid=read(read(END)).eq(32).and_(read(read(END)+1).eq(62)).and_(read(read(END)+2).eq(32))
        w(RC,valid);w(END,read(END)+3)
        def parse():
            w(FORMAT,ishex);w(N,size(read(SRC)))
            for r in [COUNT_OUT,BITS,PAD,ACC,I,T]:w(r,0)
            g.iff(read(N).gt(3072),lambda:mode(INVALID),
                  lambda:g.iff(read(N),lambda:g.loop(div(read(N)+2,3),202)))
            bad=read(BITS).ne(0) if ishex else (read(BITS).ne(read(PAD).mul(2)).or_(read(PAD).gt(2)).or_(read(ACC)))
            g.iff(bad,lambda:mode(INVALID))
            g.iff(pt(MODE).eq(OK),store)
        g.iff(read(SRC),lambda:g.iff(read(RC),parse,lambda:mode(SYNTAX)))
    def copyin():
        g.call(204);w(BUF+read(I)-1,read(C))
    def copyimage():
        w(IMAGE+read(I),read(BUF+16+read(I)));w(I,read(I)+1)
    def shift():
        w(INPUT+5+read(I),pt(SAVED+read(ARG)+read(I)));w(I,read(I)+1)
    # Borrow the unnamed bank only for this guest call. The normal exec
    # path activates the overlay and propagates the guest return value.
    def half(i):return read(BUF+i)+read(BUF+i+1).mul(256)
    n,t,e=half(4),half(8),half(12)
    def valid_image(length):
        valid=n.eq(length-16).and_(n.lt(EXEC_MAX+1)).and_(t.lt(n+1)).and_(e.lt(t))
        for i,b in enumerate(b'RFX4'):valid=valid.and_(read(BUF+i).eq(b))
        for i in (4,8,12):valid=valid.and_(half(i+2).eq(0)).and_(half(i).mod(4).eq(0))
        return valid
    def binary():
        valid=valid_image(read(N))
        # ARG is the original command word length, including any path.
        g.iff(read(ARG).lt(read(total)),lambda:w(ARG,read(ARG)+1))
        def run():
            mode(EXEC)
            for a,v in [(ENTRY,e+0x2800),(TEXT,t),(BANK,n)]:
                for j in range(4):w(a+j,v.q(256**j).mod(256))
            w(I,0);g.loop(n,206)
            for i,c in enumerate(b'exec '):w(INPUT+i,c)
            w(I,0);g.loop(read(total)-read(ARG)+1,207)
        g.iff(valid.and_((read(total)-read(ARG)).lt(124)),run,lambda:mode(BAD))
    def scriptbyte():
        c=read(BUF+10+read(I))
        g.iff(c.eq(0).or_(c.gt(127)),lambda:mode(BAD))
        w(INPUT+read(I),c);w(I,read(I)+1)
    def script():
        mode(SCRIPT);w(I,0)
        g.iff(read(N).gt(10),lambda:g.loop(read(N)-10,208))
        w(INPUT+read(I),0)
    def inspect():
        def magic(key):
            ok=ex(1)
            for i,b in enumerate(key):ok=ok.and_(read(BUF+i).eq(b))
            return ok
        w(I,0);g.loop(read(N),205)
        sh=read(N).lt(139).and_(magic(b'#!/bin/sh\n')).and_(read(ARG).eq(read(total)))
        g.iff(read(N).ge(20).and_(magic(b'RFX4')),binary,lambda:g.iff(sh,script,lambda:mode(BAD)))
    def launch():
        def explicit():
            source(INPUT)
            w(ARG,read(BEGIN)+read(LENGTH)-INPUT)
        def search():
            g.call(213);w(SRC,read(dirs.COMMAND));w(ARG,read(dirs.STOP))
            # Delegate unknown names to the normal shell (including named
            # Sneakernet programs). A non-executable PATH hit returns 126.
            g.iff(read(SRC).eq(0),lambda:mode(read(dirs.DENIED).mul(DENIED)))
        g.iff(read(dirs.EXPLICIT),explicit,search)
        def check():
            w(N,size(read(SRC)))
            g.iff(pt(permission(read(SRC))),lambda:g.iff(read(N).ge(10).and_(read(N).lt(PAYLOAD_MAX+1)),inspect,lambda:mode(BAD)),lambda:mode(DENIED))
        g.iff(read(SRC),check)
    # Keep the typed command for the transcript. A script substitutes its
    # body for the input line, a binary substitutes exec plus the arguments.
    def detect():
        put(PIPE,0);put(LOADED,0);put(SLOT,0);put(CURRENT,3);mode(0)
        for k in range(3):put(TEXTS+k,0)
        put(REGS,read(I));w(I,0)
        g.iff(read(INPUT).and_(read(total)),lambda:g.loop(read(total),230))
        w(I,pt(REGS))
        g.iff(pt(PIPE).eq(0),lambda:g.call(199))
    def separator():
        g.iff(read(INPUT+read(I)).eq(124),lambda:put(PIPE,1))
        w(I,read(I)+1)
    def save_pair():
        addr=BUF+16+read(I)
        put(IMAGES+pt(SLOT).mul(512)+read(I).q(2),read(addr)+read(addr+1).mul(256))
        w(I,read(I)+2)
    # Decode a word at a time into the read-only RV32I execution window.
    dst,src=63867,63868
    def restore_word():
        for i in range(2):
            pair=pt(read(src)+i)
            w(read(dst)+2*i,pair.mod(256));w(read(dst)+2*i+1,pair.q(256))
        w(dst,read(dst)+4);w(src,read(src)+2)
    g.fdef(233,restore_word)
    def switch():
        # Port 0x24081 receives the scheduler queue offset in BL.
        slot=read(78).q(4)
        def activate():
            put(CURRENT,slot)
            w(110,pt(TEXTS+slot))
            w(115,44400);g.loop(16,11)
            w(dst,256+0x2800);w(src,IMAGES+slot.mul(512))
            g.loop(pt(SIZES+slot).q(4),233)
        g.iff(slot.lt(3).and_(pt(CURRENT).ne(slot)).and_(pt(TEXTS+slot).gt(0)),activate)
    g.fdef(232,switch)
    def stage_image():
        from kernel import paths
        def fail(code):put(paths.ERROR,code)
        def activate():
            # The scheduler receives its own RiscAPI with pipe-backed stdio.
            api=256+0x4ab0
            for i,value in enumerate([1,labels['stage_putc'],labels['stage_puts'],labels['stage_putu'],
                                       0x1648,0x16b8,2,labels['stage_syscall']]):
                for j,b in enumerate(value.to_bytes(4,'little')):w(api+4*i+j,b)
            for j in range(4):w(api+64+pt(SLOT).mul(4)+j,(e+0x2800).q(256**j).mod(256))
            put(TEXTS+pt(SLOT),t);put(SIZES+pt(SLOT),n);w(111,0);w(I,0);g.loop(n.q(2),231)
            put(LOADED,1)
        def inspect_stage():
            w(I,0);g.loop(read(N),205)
            g.iff(valid_image(read(N)),activate,lambda:fail(3))
        def check():
            w(N,size(read(SRC)))
            g.iff(pt(permission(read(SRC))),lambda:g.iff(read(N).ge(20).and_(read(N).lt(PAYLOAD_MAX+1)),inspect_stage,lambda:fail(3)),lambda:fail(2))
        w(RC,0);g.call(166);w(SRC,read(FOUND))
        g.iff(pt(SLOT).ge(3),lambda:fail(4),lambda:g.iff(read(SRC).and_(dirs.isdir(read(SRC)).not_()),check,lambda:fail(1)))
    g.fdef(228,stage_image);g.fdef(229,detect);g.fdef(230,separator);g.fdef(231,save_pair)
    tinycc.emit(g,BUF,COUNT_OUT)
    def source_char():
        ch=read(INPUT+read(I))
        w(BUF+read(COUNT_OUT),ch-ch.eq(64).mul(5))
        w(COUNT_OUT,read(COUNT_OUT)+1);w(I,read(I)+1)
    g.fdef(241,source_char)
    def write_source():
        # An editor command ends at semicolon. Translate @ in this one
        # input mode only, so the disk contains ordinary C punctuation.
        w(SRC,0);w(END,INPUT+5);lookup(read(END))
        w(I,read(BEGIN)+read(LENGTH)-INPUT)
        def save():
            w(I,read(I)+1);w(COUNT_OUT,0);g.loop(read(total)-read(I),241)
            g.call(PUBLISH_BUFFER)
        g.iff(read(I).lt(read(total)-1).and_(read(INPUT+read(I)).eq(32)),save,lambda:mode(SYNTAX))
    def read_source():
        g.call(204);w(tinycc.TEXT+read(I)-1,read(C))
        g.iff(read(C).eq(0).or_(read(C).ge(128)),lambda:mode(COMPILE_ERROR))
    g.fdef(242,read_source)
    def compiler():
        source(INPUT+3)
        def parse():
            w(END,read(BEGIN)+read(LENGTH))
            def default():
                w(END,dirs.BUFFER)
                for i,b in enumerate(b'a.out\0'):w(dirs.BUFFER+i,b)
            def output():
                for i,b in enumerate(b' -o '):
                    g.iff(read(read(END)+i).ne(b),lambda:mode(SYNTAX))
                w(END,read(END)+4)
            w(ARG,read(END).eq(INPUT+read(total)))
            g.iff(read(ARG),default,output)
            w(N,size(read(SRC)))
            def compile_file():
                w(I,0);g.loop(read(N),242);w(tinycc.TEXT+read(N),0)
                g.call(240)
                g.iff(read(tinycc.FAIL).eq(2),lambda:mode(IMAGE_FULL),
                      lambda:g.iff(read(tinycc.FAIL).or_(valid_image(read(COUNT_OUT)).not_()),lambda:mode(COMPILE_ERROR)))
                def publish():
                    g.iff(read(ARG),default)
                    store(read(ARG).eq(0),executable=1)
                    g.iff(pt(MODE).eq(FULL),lambda:mode(CC_FULL))
                g.iff(pt(MODE).eq(OK),publish)
            g.iff(read(N).gt(0).and_(read(N).lt(tinycc.MAX_SOURCE+1)),compile_file,
                  lambda:g.iff(read(N),lambda:mode(SOURCE_FULL),lambda:mode(COMPILE_ERROR)))
        g.iff(read(SRC),parse)
    def select():
        mode(0)
        def handle():
            for i in range(49):put(REGS+i,read(i))
            for i in range(129):put(SAVED+i,read(INPUT+i))
            mode(OK)
            g.iff(read(dirs.EXPLICIT).or_(read(dirs.WORK)),launch,
              lambda:g.iff(prefix('chmod '),chmod,
              lambda:decode_expr()))
            g.iff(pt(MODE).ge(OK),lambda:w(INPUT,0))
            for i in range(49):w(i,pt(REGS+i))
        def decode_expr():
            g.iff(prefix('cc '),compiler,lambda:g.iff(prefix('csrc '),write_source,
                  lambda:g.iff(prefix('xxd '),lambda:decode(1),lambda:decode(0))))
        for i in range(49,64):put(REGS+i,read(i))
        g.call(214)
        match=prefix('cc ').or_(prefix('csrc ')).or_(read(dirs.EXPLICIT)).or_(read(dirs.WORK)).or_(prefix('chmod +x ')).or_(prefix('chmod -x ')).or_(prefix('base64 -d ')).or_(prefix('xxd -r -p '))
        g.iff(match,handle)
        for i in range(49,64):w(i,pt(REGS+i))
    def finish():
        def restore():
            for i in range(129):w(INPUT+i,pt(SAVED+i))
            def release():
                for a in (ENTRY,TEXT,BANK):
                    for j in range(4):w(a+j,0)
            g.iff(pt(MODE).eq(EXEC),release)
            g.iff(pt(MODE).ge(OK),lambda:w(STATUS,0))
            for m,code,msg in [(MISSING,127,'No such file'),(DENIED,126,'Permission denied'),(BAD,126,'Exec format error'),
                               (SYNTAX,2,'Usage error'),(FULL,1,'Disk full'),(INVALID,1,'Invalid input'),
                               (COMPILE_ERROR,2,'cc: invalid source, unchanged'),
                               (SOURCE_FULL,2,f'cc: source >{tinycc.MAX_SOURCE}, unchanged'),
                               (IMAGE_FULL,2,f'cc: image >{EXEC_MAX}, unchanged'),
                               (CC_FULL,1,'cc: disk full, unchanged')]:
                def error():
                    w(STATUS,code)
                    for j,c in enumerate(msg.encode()):w(UART+j,c)
                g.iff(pt(MODE).eq(m),error)
        g.iff(pt(MODE),restore)
    for i,fn in enumerate([select,finish,consume,decodeword,saveword,getbyte,copyin,copyimage,shift,scriptbyte],199):
        g.fdef(i,fn)
