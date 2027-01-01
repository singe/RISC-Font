"""Bind paths to the flat guest ABI for the lifetime of one command."""
from font.ttasm import read
from kernel.disk import INPUT, STATUS, UART, DIRECTORY, WIDTH, pt, REC, OFF, V
from font import guide
from kernel import dirs, aout

# Twilight storage survives a yield. Slot zero is never bound. Bytes 1..8
# cannot occur in typed names. Header substitution leaves block IDs intact.
ACTIVE, ERROR, MAP, NAMES, SAVED, REGS = 26800,26801,26802,26840,27000,27130
assert REGS+64 < 32432
def header(g):
    alias=pt(MAP+dirs.slot(read(REC)))
    g.iff(pt(ACTIVE).and_(read(OFF).lt(8)),lambda:
          g.iff(alias,lambda:g.ws(V,read(OFF).eq(0).bin(alias.mul(64),'MUL'))))

def emit(g):
    w=g.ws
    def put(i,v):dirs.put(g,i,v)
    pos,start,out,char,cmd,skip,files,redirect,count,code,ptr,done,rec,quote,cursor,slash,needed=range(16,33)
    buf=dirs.BUFFER
    def begin():
        put(ACTIVE,0);put(ERROR,0)
        def scan():
            for i in range(64):put(REGS+i,read(i))
            w(pos,0);w(done,0);w(count,0);w(needed,0)
            g.loop(129,221)
            def bind():
                put(ACTIVE,1)
                for i in range(1,33):put(MAP+i,0)
                w(start,buf);w(pos,buf);w(out,INPUT);w(done,0)
                w(slash,0);w(cmd,1);w(files,0);w(redirect,0);w(skip,0);w(quote,0)
                g.loop(129,222)
                g.iff(pt(ERROR),lambda:w(INPUT,0))
            g.iff(read(needed),bind)
            for i in range(64):w(i,pt(REGS+i))
        g.iff(read(INPUT),scan)
    def save():
        def byte():
            c=read(INPUT+read(pos))
            put(SAVED+read(pos),c);w(buf+read(pos),c)
            g.iff(c.eq(47).or_(c.eq(62)),lambda:w(needed,1))
            g.iff(c.eq(0),lambda:w(done,1))
            w(pos,read(pos)+1)
        g.iff(read(done).eq(0),byte)
    def append(c):
        w(read(out),c);w(out,read(out)+1)
    def copybyte():
        append(read(read(cursor)));w(cursor,read(cursor)+1)
    def copy():
        w(cursor,read(start));g.loop(read(pos)-read(start),223)
    def classify():
        def external():
            w(cmd,0);w(skip,0);w(files,0)
            w(dirs.BEGIN,read(start));g.call(228)
            append(9)
        g.iff(pt(aout.PIPE).and_(read(slash)),external,resident)
    def resident():
        w(cmd,0);w(skip,0);w(files,0)
        utilities=set(guide.GROUPS['Text and pipelines'])-set('basename dirname printf expr test'.split())
        utilities.update('source batch read write writeln copy cp stat rcat rgrep rwc rsort runiq rtr'.split())
        for name in sorted(utilities|{'run'}):
            cond=(read(pos)-read(start)).eq(len(name))
            for j,b in enumerate(name.encode()):cond=cond.and_(read(read(start)+j).eq(b))
            def select():
                if name=='run':w(cmd,1)
                else:
                    # Negative means a filter with a final file after any
                    # numeric parameters. Positive counts fixed operands.
                    if name in ('write','writeln','batch','read','source','stat'):w(files,1)
                    elif name in ('cp','copy'):w(files,2)
                    else:w(files,-1)
                    if name in ('grep','rgrep','sed','look'):w(skip,1)
                    if name in ('tr','rtr'):w(skip,2)
            g.iff(cond,select)
        copy()
    def fail():put(ERROR,1)
    def resolve():
        w(dirs.BEGIN,read(start));w(dirs.RC,0);g.call(166)
        r=read(dirs.FOUND)
        def allocate():
            w(count,read(count)+1);w(code,read(count))
            w(ptr,NAMES+read(code).mul(16))
            put(read(ptr),read(dirs.BASE))
            for i in range(8):
                g.iff(read(dirs.LENGTH).gt(i),lambda:put(read(ptr)+1+i,read(read(dirs.BEGIN)+i)),
                      lambda:put(read(ptr)+1+i,0))
            g.iff(r,lambda:put(MAP+dirs.slot(r),read(code)))
        def alias():
            w(code,0)
            g.iff(r,lambda:w(code,pt(MAP+dirs.slot(r))))
            g.iff(read(code).eq(0),lambda:g.iff(read(count).lt(8),allocate,fail))
            append(read(code))
        def local():
            w(cursor,read(dirs.BEGIN));g.loop(read(dirs.LENGTH),223)
        invalid=read(dirs.RC).or_(r.and_(dirs.isdir(r)))
        g.iff(invalid,fail,lambda:g.iff(read(dirs.BASE).eq(dirs.cwd()),local,alias))
    def argument():
        def operand():
            g.iff(read(skip),lambda:(w(skip,read(skip)-1),copy()),
                  lambda:g.iff(read(files).gt(0),lambda:(resolve(),w(files,read(files)-1)),
                        lambda:g.iff(read(slash),resolve,copy)))
        g.iff(read(files).and_(read(read(start)).ne(45)),operand,copy)
    def token():
        g.iff(read(redirect),lambda:(resolve(),w(redirect,0)),lambda:g.iff(read(cmd),classify,argument))
    def scanbyte():
        def step():
            c=read(char);w(char,read(read(pos)))
            def boundary():
                w(read(pos),0)
                g.iff(read(pos).gt(read(start)),token)
                append(c)
                g.iff(c.eq(124),lambda:(w(cmd,1),w(redirect,0),put(aout.SLOT,pt(aout.SLOT)+1)))
                g.iff(c.eq(60).or_(c.eq(62)),lambda:w(redirect,1))
                g.iff(c.eq(0),lambda:w(done,1))
                w(start,read(pos)+1);w(slash,0)
            g.iff(c.eq(34).or_(c.eq(39)),lambda:g.iff(read(quote).eq(0),lambda:w(quote,c),
                  lambda:g.iff(read(quote).eq(c),lambda:w(quote,0))))
            g.iff(c.eq(47),lambda:w(slash,1))
            sep=c.eq(32).or_(c.eq(60)).or_(c.eq(62)).or_(c.eq(124))
            g.iff(c.eq(0).or_(sep.and_(read(quote).eq(0))),boundary)
            w(pos,read(pos)+1)
        g.iff(read(done).eq(0),step)
    def publish():
        # A freshly allocated redirect target carries its alias until commit.
        r=read(rec)
        def restore():
            w(ptr,NAMES+pt(r).mul(16))
            dirs.link(g,r,pt(read(ptr)))
            for i in range(8):put(r+i,pt(read(ptr)+1+i))
        g.iff(pt(r).gt(0).and_(pt(r).lt(9)),restore)
        w(rec,r+WIDTH)
    def finish():
        def restore():
            put(ACTIVE,0);w(rec,DIRECTORY);g.loop(32,224)
            for i in range(129):w(INPUT+i,pt(SAVED+i))
            def error():
                for code,msg in enumerate([b'No such file',b'Permission denied',b'Exec format error',b'Too many pipeline stages'],1):
                    def show():
                        w(STATUS,126 if code>1 else 1)
                        for i,c in enumerate(msg):w(UART+i,c)
                    g.iff(pt(ERROR).eq(code),show)
            g.iff(pt(ERROR),error)
        g.iff(pt(ACTIVE),restore)
    for i,fn in enumerate([begin,finish,save,scanbyte,copybyte,publish],219):g.fdef(i,fn)
