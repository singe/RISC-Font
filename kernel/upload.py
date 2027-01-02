"""Journal transport for a named RFX4 image. All state lives in the face."""
from kernel import disk
from cpu.isa import PAYLOAD_MAX
from kernel.disk import pt, UART, STATUS
from font.ttasm import read, ex

# Twilight points after the disk and command guide. Name is NUL padded.
MODE, ACTIVE, SIZE, CHECK, FIRST, NAME = range(disk.LIMIT+8,disk.LIMIT+14)
DATA=NAME+8
LIMIT=DATA+PAYLOAD_MAX
assert LIMIT<65531
BEGIN,CHUNK,COMMIT,ERROR,CANCEL=range(1,6)

def emit(g, line, total, payload, x, y, tmp):
    def put(i,v): g.put(i,v,'SCFS')
    def match(key):
        ok=read(total).ge(len(key))
        for j,c in enumerate(key):ok=ok.and_(read(line+j).eq(ord(c)))
        return ok
    def between(v,a,b):return v.ge(ord(a)).and_(v.lt(ord(b)+1))
    def fail():
        put(ACTIVE,0)
        put(MODE,ERROR)
    def begin():
        put(MODE,BEGIN)
        put(ACTIVE,1)
        put(SIZE,0)
        put(CHECK,0)
        ok=read(total).gt(8).and_(read(total).lt(16))
        for i in range(8):
            v=read(line+8+i)
            legal=between(v,'a','z')
            if i:legal=legal.or_(between(v,'0','9')).or_(v.eq(95))
            ok=ok.and_(read(total).lt(9+i).or_(legal))
            put(NAME+i,0)
            g.iff(read(total).gt(8+i),lambda:put(NAME+i,v))
        g.iff(ok.not_(),fail)
    def digit():
        v=read(read(x))
        g.ws(tmp,read(tmp).mul(16))
        g.iff(between(v,'0','9'),lambda:g.ws(tmp,read(tmp)+v-48),
              lambda:g.iff(between(v,'a','f'),lambda:g.ws(tmp,read(tmp)+v-87),fail))
        g.ws(x,read(x)+1)
    def pair():
        g.ws(tmp,0)
        digit();digit()
        put(DATA+pt(SIZE),read(tmp))
        put(SIZE,pt(SIZE)+1)
        # Rolling 16-bit transfer check, not an authenticity check.
        s=pt(CHECK).mul(33)+read(tmp)
        g.ws(y,s)
        put(CHECK,read(y)-read(y).q(65536).mul(256).mul(256))
    def chunk():
        n=read(total)-5
        ok=pt(ACTIVE).and_(n.gt(0)).and_(n.mod(2).eq(0)).and_((pt(SIZE)+n.q(2)).lt(PAYLOAD_MAX+1))
        def decode():
            put(MODE,CHUNK)
            g.ws(x,line+5)
            g.loop(n.q(2),197)
        g.iff(ok,decode,fail)
    def attach():
        # Resume paths clear payload RAM. Restore the same attachment per slice.
        def copy():
            g.ws(payload,pt(SIZE).mod(256))
            g.ws(payload+1,pt(SIZE).q(256))
            g.ws(x,payload+4);g.ws(y,DATA)
            g.loop(pt(SIZE),198)
        g.iff(pt(MODE).eq(COMMIT),copy)
    def copybyte():
        g.ws(read(x),pt(read(y)))
        g.ws(x,read(x)+1);g.ws(y,read(y)+1)
    def commit():
        put(MODE,COMMIT)
        g.ws(x,line+7);g.ws(tmp,0)
        for _ in range(4):digit()
        ok=read(total).eq(11).and_(pt(ACTIVE)).and_(pt(SIZE).ge(20)).and_(read(tmp).eq(pt(CHECK)))
        def load():
            put(ACTIVE,0)
            for i,c in enumerate(b'load '):g.ws(line+i,c)
            for i in range(8):g.ws(line+5+i,pt(NAME+i))
            g.call(195)
        g.iff(ok,load,fail)
    def cancel():
        put(ACTIVE,0);put(MODE,CANCEL)
    def select():
        put(MODE,0)
        g.iff(match('install '),begin)
        g.iff(match('data '),chunk)
        g.iff(match('abort').and_(read(total).eq(5)),cancel)
        g.iff(match('commit '),commit)
        def blank():
            put(FIRST,read(line));g.ws(line,0)
        g.iff(pt(MODE).and_(pt(MODE).ne(COMMIT)),blank)
    def finish():
        def report():
            g.ws(line,pt(FIRST))
            g.ws(STATUS,pt(MODE).eq(ERROR).mul(2))
            for mode,msg in [(BEGIN,'READY'),(CHUNK,'OK'),(ERROR,'UPLOAD ERROR'),(CANCEL,'ABORTED')]:
                def show():
                    for j,c in enumerate(msg.encode()):g.ws(UART+j,c)
                g.iff(pt(MODE).eq(mode),show)
        def restore():
            for j,c in enumerate(b'commit '):g.ws(line+j,c)
            for j in range(4):
                v=pt(CHECK).q(16**(3-j)).mod(16)
                g.ws(line+7+j,v+48+v.gt(9).mul(39))
            g.ws(line+11,0)
        g.iff(pt(MODE),lambda:g.iff(pt(MODE).eq(COMMIT),restore,report))
    for code,fn in enumerate([select,attach,finish,pair,copybyte],194):g.fdef(code,fn)
