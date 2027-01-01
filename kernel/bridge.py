"""Carbon Bridge. Emit a printable, bounded disk image into the guest UART.

The journal is the input buffer. No editor hooks or host-side disk parser.
FRAME is borrowed only on a standalone command, never during a CPU yield.
"""
from font.layout import ORDINARY, W, BRIDGE_VERSION, JOURNAL_VERSION
from font.ttasm import read, ex
from kernel import dirs, aout, upload
from kernel.disk import (pt, physical, size, blocks, div, DIRECTORY, WIDTH, USED,
                         DIRTY, COUNT, INPUT, UART, STATUS)

# Seven little-endian words per 29-character command, including its '~'.
ROWS, COLS = 47, 7
CAP = ROWS * COLS
MAGIC = BRIDGE_VERSION << 16
ROLL = JOURNAL_VERSION << 16
SERIES = 0xff8000
FILL = 0xfe0000
RUN = 0xff0000
# FDEF identifiers reserved after the compiler.
(PUBLISH, STEP, SCAN, DUMP, LOAD, CHECK, WALK, VALIDATE, READ_ROW,
 PRINT_ROW, SUM, DUP, PARENT, WORD, UNPACK, FLUSH, START) = range(245,262)

def emit(g,frame,journal,stride,slot,total,length,part,pending):
    mode = 26760  # after PATH, before path aliasing
    pos,bad = frame,frame+1
    assert stride==W+1==COLS*4+2
    delta,base = 25,26
    version=frame+2
    buf=frame+8
    index=buf+CAP+8
    payload=index+33
    prior=payload+33
    assert prior < pending
    # Register file is idle during this path.
    i,j,r,n,k,x,y,z,a,b,at,count,last,rec,sz,par,flags,prev,src,rem,offset,node,used,tail,tmp = range(25)
    w=g.ws
    def put(p,v):g.put(p,v,'SCFS')
    def require(ok):g.iff(ex(ok).not_(),lambda:put(bad,1))
    def say(s):
        for t,c in enumerate(s):w(UART+t,ord(c))
    def finish(message):
        w(STATUS,pt(bad).mul(2))
        say(message)
        put(mode,0)
        g.call(PUBLISH)
    def invalid():finish('BAD SNAPSHOT')
    def word(v):
        # Do not write into the table following the bounded stream.
        g.iff(pt(pos).lt(CAP),lambda:(put(buf+pt(pos),v),put(pos,pt(pos)+1)),lambda:put(bad,1))
    def flush():
        def literal():
            g.iff(read(count).gt(1).or_(read(last).ge(FILL)),lambda:word(RUN+read(count)))
            word(read(last))
        byte=read(last).mod(256)
        solid=read(last).eq(byte.mul(65793)).and_(read(count).lt(257))
        def series():
            # Two unescaped literals cost less than a three-word series.
            def packed():
                word(SERIES+read(count));word(read(base));word(read(delta))
            g.iff(read(count).eq(2).and_(read(base).lt(FILL)).and_(read(last).lt(FILL)),
                  lambda:(word(read(base)),word(read(last))),packed)
        g.iff(read(delta),series,lambda:g.iff(solid,lambda:word(FILL+(read(count)-1).mul(256)+byte),literal))
    def addr(block):
        return physical(block)+read(j).mod(64)
    def scan():
        w(x,pt(addr(pt(read(r)+13+read(j).q(64)))))
        # Never export slack bytes from a shortened file.
        def trim():
            for d in (1,2):
                g.iff(read(tail).eq(d),lambda:w(x,read(x).mod(256**d)))
        g.iff(read(j).eq(read(n)-1),trim)
        # Equal consecutive payloads share stream bytes, never disk blocks.
        def compare():
            other=pt(addr(pt(pt(prior)+13+read(j).q(64))))
            g.iff(read(x).ne(other),lambda:w(tmp,0))
        g.iff(read(tmp),compare)
        # A series is a run of triples with a constant 24-bit difference.
        # Start a new token before a partial triple so slack stays checkable.
        w(y,(read(x)+16777216-read(last)).mod(16777216))
        def change():
            g.iff(read(count),lambda:g.call(FLUSH))
            w(base,read(x));w(count,0);w(delta,0)
        def extend():
            g.iff(read(count).eq(1),lambda:w(delta,read(y)))
        complete=read(j).lt(read(n)-1).or_(read(tail).eq(0))
        can=pt(version).eq(ROLL).and_(complete).and_(read(count).gt(0))
        same=read(y).eq(read(delta)).and_(read(count).gt(0))
        g.iff(same.and_(complete.or_(read(delta).eq(0))).or_(can.and_(read(count).eq(1))),extend,change)
        w(last,read(x));w(count,read(count)+1);w(j,read(j)+1)
    def lengths():
        w(n,div(read(sz)+2,3));w(tail,read(sz)-div(read(sz),3).mul(3))
    def dump():
        w(sz,size(read(r)));lengths()
        word(read(sz)+pt(dirs.KIND+read(i)).mul(16384)+pt(aout.PERM+read(i)-1).mul(32768)+read(i).mul(65536))
        word(div(pt(dirs.PARENT+read(i)),WIDTH)+pt(read(r)+6).mul(256))
        for d in (0,3):word(pt(read(r)+d)+pt(read(r)+d+1).mul(256)+pt(read(r)+d+2).mul(65536))
        w(at,pt(pos))
        w(tmp,0)
        g.iff(pt(prior).and_(pt(bad).eq(0)),lambda:w(tmp,size(pt(prior)).eq(read(sz)).and_(read(sz).gt(0))))
        w(j,0);w(last,0);w(count,0);w(delta,0)
        g.iff(read(n),lambda:(g.loop(read(n),SCAN),g.call(FLUSH)))
        def share():
            put(pos,read(at));put(bad,0)
            put(buf+read(at)-4,pt(buf+read(at)-4)+8388608)
        g.iff(read(tmp),share)
        put(prior,read(r))
    def checksum():
        w(a,(read(a)+pt(buf+read(j))+1).mod(16777216))
        w(b,(read(b)+read(a)).mod(16777216))
        w(j,read(j)+1)
    def digest():
        w(a,pt(buf));w(b,1);w(j,3)
        g.iff(pt(pos).gt(3),lambda:g.loop(pt(pos)-3,SUM))
    # Base64url, least significant sextet first.
    def print_row():
        w(UART+read(i),126)
        for d in range(COLS):
            w(x,0)
            g.iff(read(j).lt(pt(pos)),lambda:w(x,pt(buf+read(j))))
            for h in range(4):
                w(y,read(x).q(64**h).mod(64))
                v=read(y)
                w(UART+read(i)+1+d*4+h,v+65+v.ge(26).mul(6)-v.ge(52).mul(75)-v.eq(62).mul(13)+v.eq(63).mul(36))
            w(j,read(j)+1)
        w(UART+read(i)+W,59);w(i,read(i)+32)
    def export_end():
        put(buf,pt(version)+pt(pos));digest();put(buf+1,read(a));put(buf+2,read(b))
        w(i,0);w(j,0);g.loop(div(pt(pos)+6,7),PRINT_ROW)
        for t,c in enumerate('restore;'):w(UART+read(i)+t,ord(c))
        finish('')
    def unpack():
        w(y,pt(read(src)));w(src,read(src)+1)
        v=read(y)
        w(z,64)
        for lo,hi,delta in [(65,90,-65),(97,122,-71),(48,57,4),(45,45,17),(95,95,-32)]:
            g.iff(v.ge(lo).and_(v.lt(hi+1)),lambda:w(z,v+delta))
        require(read(z).lt(64));w(x,read(x).q(64)+read(z).mul(262144))
    def read_row():
        require(pt(read(src)).eq(126).and_(pt(read(src)+W).eq(W)))
        w(src,read(src)+1)
        for _ in range(COLS):
            w(x,0);g.loop(4,UNPACK);put(buf+read(j),read(x));w(j,read(j)+1)
        w(src,read(src)+1)
    def first(d=0):return pt(buf+read(at)+d)
    def header():
        w(flags,first());w(sz,read(flags).mod(16384));w(rec,read(flags).q(65536).mod(128))
        w(par,first(1).mod(256));lengths()
    def duplicate():
        w(offset,pt(index+read(k)))
        def compare():
            same=first(1).eq(pt(buf+read(offset)+1))
            for d in (2,3):same=same.and_(first(d).eq(pt(buf+read(offset)+d)))
            require(same.not_())
        g.iff(read(offset),compare);w(k,read(k)+1)
    def name(d):
        if d==6:return first(1).q(256)
        return first(2+d//3).q(256**(d%3)).mod(256)
    def token(counter):
        # Validation and publication must agree on precisely the same token.
        w(x,first());w(at,read(at)+1);w(counter,1)
        w(delta,0)
        def run():
            w(counter,read(x)-RUN);w(x,first());w(at,read(at)+1)
            def series():
                require(pt(version).eq(ROLL).and_(read(at).lt(pt(pos))))
                w(counter,read(counter)-32768)
                w(delta,first());w(at,read(at)+1)
            g.iff(read(counter).ge(32768),series)
        def fill():
            w(counter,(read(x)-FILL).q(256)+1)
            w(x,read(x).mod(256).mul(65793))
        g.iff(read(x).ge(RUN),run,lambda:g.iff(read(x).ge(FILL),fill))
    def check():
        token(count)
        require(read(count).gt(0).and_(read(count).lt(read(rem)+1)))
        w(rem,read(rem)-read(count))
        g.iff(read(rem).eq(0),lambda: [
            g.iff(read(tail).eq(d),lambda:require(read(delta).eq(0).and_(read(x).lt(256**d)))) for d in (1,2)])
    def validate():
        require((read(at)+4).lt(pt(pos)+1))
        header()
        require(read(rec).gt(read(prev)).and_(read(rec).lt(33)))
        require(read(sz).lt(8193).and_(read(par).lt(33)))
        require(first(1).lt(32768).and_(name(0).ne(0)))
        require(read(flags).q(16384).mod(2).eq(0).or_(read(flags).mod(65536).eq(16384)))
        w(y,1)
        for d in range(7):
            w(x,name(d));v=read(x)
            require(v.eq(0).or_(read(y).and_(v.gt(32)).and_(v.lt(127)).and_(v.ne(47))))
            w(y,v.ne(0))
        require(name(0).eq(46).and_(name(1).eq(0).or_(name(1).eq(46).and_(name(2).eq(0)))).not_())
        w(k,1);g.loop(32,DUP)
        w(used,read(used)+blocks(read(sz)))
        require(read(used).lt(COUNT+1))
        def register():
            put(index+read(rec),read(at));w(at,read(at)+4)
            def reuse():
                require(read(prev).gt(0).and_(read(sz).ne(0)))
                require(pt(buf+pt(index+read(prev))).mod(16384).eq(read(sz)))
                put(payload+read(rec),pt(payload+read(prev)))
            def fresh():
                put(payload+read(rec),read(at));w(rem,read(n))
                g.iff(read(n).and_(read(at).lt(pt(pos))),lambda:g.loop(pt(pos)-read(at),WALK))
                require(read(rem).eq(0))
            g.iff(read(flags).ge(8388608),reuse,fresh)
            w(prev,read(rec))
        g.iff(pt(bad).eq(0),register)
    def walk():
        g.iff(read(rem).gt(0).and_(read(at).lt(pt(pos))).and_(pt(bad).eq(0)),lambda:g.call(CHECK))
    def parent():
        def follow():
            w(offset,pt(index+read(node)))
            require(read(offset).gt(0).and_(pt(buf+read(offset)).q(16384).mod(2)))
            w(node,pt(buf+read(offset)+1).mod(256))
        g.iff(read(node).and_(pt(bad).eq(0)),follow)
    def validate_all():
        w(at,3);w(prev,0);w(used,0)
        for d in range(1,33):put(index+d,0)
        for _ in range(32):
            g.iff(read(at).lt(pt(pos)).and_(pt(bad).eq(0)),lambda:g.call(VALIDATE))
        require(read(at).eq(pt(pos)))
        for d in range(1,33):
            def chain():
                w(node,pt(buf+pt(index+d)+1).mod(256));g.loop(32,PARENT);require(read(node).eq(0))
            g.iff(pt(index+d),chain)
    def decode():
        w(src,journal);w(j,0);g.loop(read(slot),READ_ROW)
        put(version,pt(buf).q(65536).mul(65536))
        require(pt(version).eq(MAGIC).or_(pt(version).eq(ROLL)))
        put(pos,pt(buf)-pt(version))
        require(pt(pos).ge(3).and_(pt(pos).lt(read(j)+1)).and_(pt(pos).gt(read(j)-7)))
        def verify():
            digest();require(read(a).eq(pt(buf+1)).and_(read(b).eq(pt(buf+2))))
            for d in range(1,7):
                g.iff(pt(pos).lt(read(slot).mul(7)-d+1),lambda:require(pt(buf+read(slot).mul(7)-d).eq(0)))
            g.iff(pt(bad).eq(0),validate_all)
        g.iff(pt(bad).eq(0),verify)
    def write_word():
        g.iff(read(rem).eq(0),lambda:token(rem))
        put(addr(pt(USED)+read(j).q(64)+1),read(x))
        w(x,(read(x)+read(delta)).mod(16777216))
        w(rem,read(rem)-1);w(j,read(j)+1)
    def load():
        w(at,pt(index+read(i)));header()
        for d in range(7):put(read(r)+d,name(d))
        put(dirs.PARENT+read(i),read(par).mul(WIDTH));put(dirs.KIND+read(i),read(flags).q(16384).mod(2))
        put(aout.PERM+read(i)-1,read(flags).q(32768).mod(2))
        put(read(r)+8,read(sz).mod(256));put(read(r)+9,read(sz).q(256))
        w(k,blocks(read(sz)));put(read(r)+12,read(k))
        for d in range(43):
            g.iff(read(k).gt(d),lambda:put(read(r)+13+d,pt(USED)+d+1))
        w(at,pt(payload+read(i)));w(j,0);w(rem,0)
        g.iff(read(n),lambda:g.loop(read(n),WORD))
        put(USED,pt(USED)+read(k))
    def step():
        w(i,read(part));w(r,DIRECTORY+(read(i)-1).mul(WIDTH))
        def save():
            g.iff(pt(read(r)),lambda:g.call(DUMP))
            def overflow():
                g.iff(pt(version).eq(ROLL),lambda:finish('TOO LARGE - KEEP OLD SHEET'),
                      lambda:finish('SNAP TOO LARGE'))
            g.iff(pt(bad),overflow,lambda:g.iff(read(i).eq(32),export_end))
        def restore():
            g.iff(pt(index+read(i)),lambda:g.call(LOAD))
            g.iff(read(i).eq(32),lambda:finish('RESTORED'))
        g.iff(pt(mode).eq(1),save,restore)
    def start():
        put(bad,0);put(pos,3);put(prior,0);put(index,0);put(payload,0)
        busy=pt(DIRTY).or_(read(256+0x4188))
        draft=pt(upload.ACTIVE)
        require(busy.or_(draft).not_())
        def restore():
            require(read(slot).gt(0).and_(read(slot).lt(ROWS+1)).and_(pt(USED).eq(0)))
            g.iff(pt(bad).eq(0),decode)
        g.iff(pt(mode).eq(2),restore)
        def wait():
            put(pending,read(slot)+1);put(pending+1,1)
            put(pending+2,read(length));put(pending+3,read(total))
        def blocked():
            def explain():
                g.iff(draft,lambda:finish('COMMIT OR ABORT UPLOAD'),
                      lambda:finish('FINISH OR CANCEL JOB'))
            g.iff(pt(version).eq(ROLL).and_(pt(mode).eq(1)),explain,invalid)
        g.iff(pt(bad),blocked,wait)
    for fid,body in [(STEP,step),(SCAN,scan),(DUMP,dump),(LOAD,load),(CHECK,check),
                     (WALK,walk),(VALIDATE,validate),(READ_ROW,read_row),(PRINT_ROW,print_row),
                     (SUM,checksum),(DUP,duplicate),(PARENT,parent),(WORD,write_word),
                     (UNPACK,unpack),(FLUSH,flush),(START,start)]:
        g.fdef(fid,body)
    def matches(s):
        ok=read(total).eq(len(s))
        for d,c in enumerate(s):ok=ok.and_(read(INPUT+d).eq(ord(c)))
        return ok
    def dispatch(ordinary):
        put(mode,0);put(version,MAGIC)
        g.iff(matches('roll'),lambda:(put(mode,1),put(version,ROLL)))
        g.iff(matches('snap'),lambda:put(mode,1))
        g.iff(matches('restore'),lambda:put(mode,2))
        def row():
            put(bad,0);finish('DATA')
        def reserved():
            put(bad,1);finish('UNDO LAST COMMAND - USE roll')
        def submit():
            g.iff(read(INPUT).eq(126).and_(read(total).eq(W)),row,
              lambda:g.iff(pt(mode),lambda:g.call(START),ordinary))
        g.iff(read(slot).ge(ORDINARY).and_(pt(version).ne(ROLL)),reserved,submit)
    def resume(ordinary):
        def advance():
            w(length,pt(pending+2));w(total,pt(pending+3))
            for d in range(7):w(INPUT+d,pt(journal+read(slot).mul(stride)+d))
            w(100,UART);g.loop(24,3)
            put(pending+1,read(part)+1);g.call(STEP)
        g.iff(pt(mode).eq(1).or_(pt(mode).eq(2)),advance,ordinary)
    return dispatch,resume
