"""TrueType block device. Physical numbers start at one. Zero means unmapped."""
from font.ttasm import Expr,ex,read
COUNT=352
DIRECTORY=60900
WIDTH=56 # name[8], length[4], allocated count, 43 direct block numbers
STACK=DIRECTORY+32*WIDTH
USED=STACK+COUNT
DIRTY,OOM,SHADOW=USED+1,USED+2,USED+3
LIMIT=SHADOW+528
assert LIMIT<64256 and 50600+(COUNT-192)*64<=DIRECTORY
A,V,REC,OFF,BLOCK,PTR,LANE,WORD,I,J,K,DST,SRC,N,OLD,POS,DATA=range(65512,65529)
def pt(i):return Expr(ex(i).code+[0x46])
def div(x,d):return ex(x).bin(64*d,'DIV')
def blocks(size):return div(size+191,192)
def size(r):return pt(r+8)+pt(r+9).mul(256)
def physical(b):
    return (b-1).mul(64)+14000+b.gt(192).mul(50600-26288)
# The path port can publish a new name before the first data write.
# On allocation failure that name must roll back with its contents.
CREATED=26761
def emit(g,dirs=None,permission=None):
    w=g.ws
    def put(i,v):g.put(i,v,'SCFS')
    def legacy():
        w(REC,div(read(A).q(512),3))
        w(OFF,read(A)-read(REC).mul(1536))
        w(REC,DIRECTORY+read(REC).mul(WIDTH))
    def locate():
        def stream():
            # Original record header addresses are stable for the whole job.
            addr=256+0x4aa4-read(A).ge(73728).mul(12)
            w(REC,DIRECTORY+div((read(addr)+read(addr+1).mul(256)).q(512),3).mul(WIDTH))
            w(OFF,read(A).mod(8192)+12)
        g.iff(read(A).ge(65536),stream,legacy)
    def point():
        w(65529,read(65529)+1)
        w(BLOCK,div(read(OFF),192))
        w(PTR,div(read(OFF),3))
        w(LANE,read(OFF)-read(PTR).mul(3))
        w(PTR,physical(pt(read(REC)+13+read(BLOCK)))+read(PTR).mod(64))
        w(WORD,pt(read(PTR)))
    def fetchfile():
        g.call(154)
        def data():
            w(OFF,read(OFF)-12)
            g.call(155)
            g.cases(read(LANE),[(0,lambda:w(V,read(WORD).mod(256))),(1,lambda:w(V,read(WORD).q(256).mod(256)))],lambda:w(V,read(WORD).q(65536)))
        def header():
            w(V,pt(read(REC)+read(OFF)))
            if dirs:dirs.visible(g)
        g.iff(read(OFF).lt(12),header,data)
    def saveword():
        def update(shift):
            scale=256**shift
            delta=read(V)-read(WORD).q(scale).mod(256)
            put(read(PTR),read(WORD)+delta.mul(scale))
        g.cases(read(LANE),[(0,lambda:update(0)),(1,lambda:update(1))],lambda:update(2))
    def grow():
        # Stack entries beyond the high water mark are implicit.
        w(I,pt(USED))
        w(J,pt(STACK+read(I)))
        g.iff(read(J).eq(0),lambda:w(J,read(I)+1))
        put(read(REC)+13+pt(read(REC)+12),read(J))
        put(read(REC)+12,pt(read(REC)+12)+1)
        put(USED,read(I)+1)
    def shrink():
        w(I,pt(USED)-1);w(J,read(REC)+12+pt(read(REC)+12))
        put(STACK+read(I),pt(read(J)));put(read(J),0)
        put(read(REC)+12,pt(read(REC)+12)-1);put(USED,read(I))
    def copy64():
        for i in range(8):put(read(DST)+i,pt(read(SRC)+i))
        w(DST,read(DST)+8);w(SRC,read(SRC)+8)
    def backup():
        # Snapshot at most one ordinary redirected output when space runs low.
        put(DIRTY,read(REC))
        def snapshot():
            w(SRC,read(REC));w(DST,SHADOW);g.loop(2,158)
            if dirs:
                g.iff(pt(CREATED).eq(read(REC)),lambda:[put(SHADOW+d,0) for d in range(12)])
            w(K,0)
            g.iff(pt(read(REC)+12).gt(0),lambda:g.loop(pt(read(REC)+12),159))
        g.iff(pt(USED).gt(COUNT-43),snapshot)
    # Reserve idle page frames on large resident jobs only.
    # Packed grep slots: 39000..41730 and 43000..48461.
    # Rollback: 48462..50573 and 41731..42370 for blocks 33..42.
    def invalidate():
        for i in range(9):put(38265+i,0)
    def shadowaddr():
        return 48462+read(K).mul(64)-read(K).ge(33).mul(8843)
    def saveblock():
        def large():
            g.iff(read(K).eq(0),invalidate)
            w(DST,shadowaddr())
        g.iff(pt(SHADOW+12).gt(8),large)
        w(SRC,physical(pt(read(REC)+13+read(K))));g.loop(8,158);w(K,read(K)+1)
    def restoreblock():
        g.iff(pt(SHADOW+12).gt(8),lambda:w(SRC,shadowaddr()))
        w(DST,physical(pt(read(REC)+13+read(K))));g.loop(8,158);w(K,read(K)+1)
    def storefile():
        g.call(154)
        if dirs:
            # One application can mutate several descriptors. Finalize a
            # truncated/unlinked record before replacing its rollback slot.
            def switch_record():
                g.call(163)
                g.call(154)
            g.iff(pt(DIRTY).and_(pt(DIRTY).ne(read(REC))),switch_record)
        g.iff(pt(DIRTY).ne(read(REC)),backup)
        def data():
            w(OFF,read(OFF)-12)
            def allocate():
                g.iff(pt(USED).lt(COUNT),lambda:g.call(156),lambda:put(OOM,1))
            g.iff(div(read(OFF),192).ge(pt(read(REC)+12)),allocate)
            g.iff(pt(OOM).eq(0),lambda:(g.call(155),g.call(161)))
        def header():
            if dirs:dirs.created(g,permission)
            put(read(REC)+read(OFF),read(V))
        g.iff(read(OFF).lt(12),header,data)
    def port(body,writing):
        # Only resident stages can bind a wide job. Evict cache tags
        # on the first byte of each private line workspace.
        def line():
            w(OFF,read(A).mod(16384))
            w(PTR,div(read(OFF),3))
            w(LANE,read(OFF)-read(PTR).mul(3))
            w(PTR,read(PTR)+39000+(read(A)-131072).q(16384).mul(2731)+read(A).ge(147456).mul(1269))
            w(WORD,pt(read(PTR)))
            if writing:
                g.iff(read(OFF).eq(0),invalidate)
                g.call(161)
            else:
                g.cases(read(LANE),[(0,lambda:w(V,read(WORD).mod(256))),(1,lambda:w(V,read(WORD).q(256).mod(256)))],lambda:w(V,read(WORD).q(65536)))
        g.iff(read(A).ge(131072),line,body)
    def fetch():port(fetchfile,False)
    def store():port(storefile,True)
    def release():
        w(K,pt(read(REC)+12)-blocks(size(read(REC))))
        g.iff(read(K).gt(0),lambda:g.loop(read(K),157))
    def close():
        w(REC,pt(DIRTY))
        def rollback():
            w(SRC,SHADOW);w(DST,read(REC))
            for i in range(12):put(read(REC)+i,pt(SHADOW+i))
            w(SRC,SHADOW+16);w(K,0)
            g.iff(pt(SHADOW+12).gt(0),lambda:g.loop(pt(SHADOW+12),160))
        g.iff(pt(OOM),rollback);g.call(162);put(DIRTY,0)
        if dirs:g.iff(pt(CREATED).eq(read(REC)),lambda:put(CREATED,0))
    for fid,body in enumerate([fetch,store,locate,point,grow,shrink,copy64,saveblock,restoreblock,saveword,release,close],152):
        g.fdef(fid,body)

# Standalone block commands run in the hint interpreter on the guest's
# commit path. CPU registers 0..63 are dead here. No browser callback.
REMOVE_FILE,REMOVE_RECORD=271,6
COMMAND,FIRST=LIMIT,LIMIT+1
OPS='df fsck ls touch stat du mv cp cmp truncate dd append rm'.split()
UART,INPUT,STATUS=63872,256+0x5400,256+0x2c08
def hook(g,dirs=None):
    def put(i,v):g.put(i,v,'SCFS')
    if dirs:put(CREATED,0)
    put(COMMAND,0)
    for i,op in enumerate(OPS+(dirs.OPS+['appendln'] if dirs else []),1):
        key='ls -l' if op=='ls' and not dirs else op
        cond=read(INPUT+len(key)).eq(0)
        if op=='export PATH=':cond=ex(1)
        elif op in ('echo $PATH','echo $PWD','pwd'):pass
        elif op!='ls' or dirs:cond=cond.or_(read(INPUT+len(key)).eq(32))
        for j,c in enumerate(key):cond=cond.and_(read(INPUT+j).eq(ord(c)))
        g.iff(cond,lambda:put(COMMAND,i))
    g.iff(pt(COMMAND),lambda:(put(FIRST,read(INPUT)),g.ws(INPUT,0)))

def commands(g,permission=None,dirs=None):
    w=g.ws
    def put(i,v):g.put(i,v,'SCFS')
    out,num,started,scan,arg,empty,r1,r2,found,idx,match,length,begin,end,rc,target,source,total,offset,count,at,rem,ok,bad,check,seen,diff,limit,base,sz=range(30)
    def char(v):w(read(out),v);w(out,read(out)+1)
    def text(s):
        for c in s:char(ord(c))
    def number(x):w(num,x);g.call(164)
    def decimal():
        w(started,0)
        for p in (10000,1000,100,10,1):
            w(31,div(read(num),p))
            w(num,read(num)-read(31).mul(p))
            g.iff(read(started).or_(read(31)).or_(ex(p).eq(1)),lambda:(char(48+read(31)),w(started,1)))
    def error(msg='ERR'):
        w(rc,1);w(out,UART);text(msg)
    def token():
        # Handles single spaces between up to four operands. An extra
        # separator or an empty operand invalidates the command.
        g.iff(read(INPUT+read(scan)).eq(32),lambda:(
            g.iff(read(arg).lt(4),lambda:w(41+read(arg),INPUT+read(scan)+1)),w(arg,read(arg)+1)))
        w(scan,read(scan)+1)
    def lookup():
        if dirs:g.call(210);return
        w(empty,0);w(found,0);w(idx,DIRECTORY)
        w(length,0)
        for i in range(8):
            c=read(read(begin)+i)
            g.iff(c.gt(32).and_(read(length).eq(i)),lambda:w(length,i+1))
        g.iff(read(length).lt(1).or_(read(length).gt(7)),lambda:w(rc,1),lambda:g.loop(32,167))
    def find():
        def occupied():
            def compare():
                w(match,1)
                for i in range(1,8):
                    c=pt(read(idx)+i)
                    g.iff(read(length).gt(i),lambda:g.iff(c.ne(read(read(begin)+i)),lambda:w(match,0)),
                          lambda:g.iff(read(length).eq(i).and_(c.ne(0)),lambda:w(match,0)))
                g.iff(read(match),lambda:w(found,read(idx)))
            hit=pt(read(idx)).eq(read(read(begin)))
            if dirs:hit=hit.and_(dirs.parent(read(idx)).eq(read(dirs.BASE)))
            g.iff(hit,compare)
        g.iff(pt(read(idx)),occupied,lambda:g.iff(read(empty).eq(0),lambda:w(empty,read(idx))))
        w(idx,read(idx)+WIDTH)
    def name(r):
        if dirs:dirs.link(g,r,read(dirs.BASE))
        for i in range(8):
            g.iff(read(length).gt(i),lambda:put(r+i,read(read(begin)+i)),lambda:put(r+i,0))
    def setsize(r,n):
        put(r+8,n.mod(256));put(r+9,n.q(256));put(r+10,0);put(r+11,0)
    def parse(addr,dest):
        w(dest,0);w(end,0)
        for i in range(5):
            c=read(read(addr)+i)
            def digit():
                g.iff(c.ge(48).and_(c.lt(58)),lambda:w(dest,read(dest).mul(10)+c-48),
                      lambda:g.iff(c.gt(32).or_(ex(i).eq(0)),lambda:w(rc,1),lambda:w(end,1)))
            g.iff(read(end).eq(0),digit)
        g.iff(read(end).eq(0).or_(read(dest).gt(8192)),lambda:w(rc,1))
    def info(r):
        w(match,1)
        for i in range(7):
            w(match,read(match).and_(pt(r+i)))
            g.iff(read(match),lambda:char(pt(r+i)))
        text(' ');number(size(r));text(' ');number(pt(r+12))
    def listing():
        def row():
            if permission:
                text('-rw');g.iff(pt(permission(read(idx))),lambda:text('x '),lambda:text('- '))
            info(read(idx));w(out,read(out)+32-(read(out)-UART).mod(32))
        if dirs:
            def item():
                def longrow():
                    g.iff(dirs.isdir(read(idx)),lambda:(text('drwx '),info(read(idx)),w(out,read(out)+32-(read(out)-UART).mod(32))),row)
                def shortrow():
                    for i in range(7):
                        g.iff(pt(read(idx)+i),lambda:char(pt(read(idx)+i)))
                    w(out,read(out)+32-(read(out)-UART).mod(32))
                g.iff(read(dirs.LONG),longrow,shortrow)
            g.iff(pt(read(idx)).and_(dirs.parent(read(idx)).eq(read(dirs.BASE))),item)
        else:g.iff(pt(read(idx)),row)
        w(idx,read(idx)+WIDTH)
    def stat():info(read(r1))
    def df():
        text('TOTAL USED FREE');w(out,UART+32)
        number(COUNT*192);text(' ');number(pt(USED).mul(192));text(' ');number((COUNT-pt(USED)).mul(192))
    def mark():
        w(check,pt(read(at)))
        g.iff(read(check).lt(1).or_(read(check).gt(COUNT)),lambda:w(bad,1),lambda:visit())
        w(at,read(at)+1)
    def visit():
        a=0x2900+read(check)
        g.iff(read(a),lambda:w(bad,1))
        w(a,1);w(seen,read(seen)+1)
    def audit():
        w(count,pt(read(idx)+12))
        g.iff(read(count).gt(43).or_(read(count).ne(blocks(size(read(idx))))).or_(
            pt(read(idx)).eq(0).and_(read(count))).or_(size(read(idx)).gt(8192)),lambda:w(bad,1),
            lambda:g.iff(read(count),lambda:(w(at,read(idx)+13),g.loop(read(count),169))))
        w(idx,read(idx)+WIDTH)
    def checkfree():
        w(check,pt(STACK+read(at)))
        g.iff(read(check).eq(0),lambda:w(check,read(at)+1))
        g.iff(read(check).gt(COUNT).or_(read(check).lt(1)),lambda:w(bad,1),visit)
        w(at,read(at)+1)
    def fsck():
        w(seen,0);w(bad,0);w(idx,DIRECTORY)
        # Guest image scratch is cleared at launch and not checkpointed.
        w(100,0x2900);g.loop(6,3)
        g.loop(32,170)
        g.iff(read(seen).ne(pt(USED)),lambda:w(bad,1))
        w(at,pt(USED));g.iff(read(at).lt(COUNT),lambda:g.loop(COUNT-read(at),171))
        g.iff(read(bad).or_(read(seen).ne(COUNT)),lambda:error('BAD FS'),lambda:text('OK'))
    def remove():
        if permission:put(permission(read(r1)),0)
        put(read(r1),0);setsize(read(r1),ex(0));w(REC,read(r1));g.call(162)
    if dirs:
        assert r1==REMOVE_RECORD
        g.fdef(REMOVE_FILE,remove)
    def move():
        def rename():
            if dirs:
                # Preserve the directory bit while relinking. Reject a
                # destination beneath the directory being moved.
                w(dirs.WORK,dirs.isdir(read(r1)))
                def check():
                    w(dirs.NODE,read(dirs.BASE))
                    for _ in range(32):
                        g.iff(read(dirs.NODE).eq(read(r1)),lambda:w(rc,1))
                        w(dirs.NODE,dirs.parent(read(dirs.NODE)))
                g.iff(read(dirs.WORK),check)
                def apply():
                    name(read(r1));put(dirs.KIND+dirs.slot(read(r1)),read(dirs.WORK))
                g.iff(read(rc),error,apply)
            else:name(read(r1))
        g.iff(read(found),lambda:error('EXISTS'),rename)
    def touch():
        g.iff(read(found).eq(0),lambda:g.iff(read(empty),lambda:name(read(empty)),lambda:error('DIR FULL')))
    def mapword(r,n):
        return physical(pt(r+13+n.q(64)))+n.mod(64)
    def copyblock():
        w(SRC,physical(pt(read(source)+13+read(at))))
        w(DST,physical(pt(read(target)+13+read(at))))
        g.loop(8,158);w(at,read(at)+1)
    def zeroword():
        put(mapword(read(target),read(at)),0);w(at,read(at)+1)
    def clear():
        w(at,div(read(sz),3));w(rem,read(sz)-read(at).mul(3))
        def tail():
            w(PTR,mapword(read(target),read(at)))
            g.iff(read(rem).eq(1),lambda:put(read(PTR),pt(read(PTR)).mod(256)),
                  lambda:put(read(PTR),pt(read(PTR)).mod(65536)))
            w(at,read(at)+1)
        g.iff(read(rem),tail)
        w(count,div(read(total)+2,3)-read(at))
        g.iff(read(count).gt(0),lambda:g.loop(read(count),173))
    def compareword():
        a=mapword(read(r1),read(at));b=mapword(read(r2),read(at))
        g.iff(pt(a).ne(pt(b)),lambda:w(diff,1));w(at,read(at)+1)
    def compare():
        w(diff,size(read(r1)).ne(size(read(r2))))
        def equal_size():
            w(at,0);w(count,div(size(read(r1)),3))
            g.iff(read(count),lambda:g.loop(read(count),174))
            w(rem,size(read(r1))-read(count).mul(3))
            for i in [1,2]:
                a=mapword(read(r1),read(at));b=mapword(read(r2),read(at))
                g.iff(read(rem).eq(i),lambda:g.iff(pt(a).mod(256**i).ne(pt(b).mod(256**i)),lambda:w(diff,1)))
        g.iff(read(diff).eq(0),equal_size)
        g.iff(read(diff),lambda:error('DIFFER'),lambda:text('SAME'))
    def bytecopy():
        w(REC,read(source));w(OFF,read(offset));g.call(155)
        g.cases(read(LANE),[(0,lambda:w(V,read(WORD).mod(256))),(1,lambda:w(V,read(WORD).q(256).mod(256)))],lambda:w(V,read(WORD).q(65536)))
        w(REC,read(target));w(OFF,read(at));g.call(155);g.call(161)
        w(at,read(at)+1);w(offset,read(offset)+1)
    def linebyte():
        # Reuse the packed byte writer. The line terminator is synthetic.
        w(V,10)
        g.iff(read(offset).lt(INPUT+read(65410)),lambda:w(V,read(read(offset))))
        w(OFF,read(at));g.call(155);g.call(161)
        w(at,read(at)+1);w(offset,read(offset)+1)
    if dirs:g.fdef(264,linebyte)
    def transfer(op):
        w(source,read(r1))
        w(target,read(found));g.iff(read(target).eq(0),lambda:w(target,read(empty)))
        g.iff(read(target).eq(0),lambda:error('DIR FULL'))
        w(sz,size(read(target)));w(total,size(read(source)))
        if op=='truncate':parse(42,total)
        elif op=='dd':
            parse(43,offset);parse(44,count)
            g.iff((read(offset)+read(count)).gt(read(total)).or_(read(count).gt(1524)),lambda:w(rc,1))
            w(total,read(count));w(at,0)
        elif op=='appendln':
            w(offset,read(42));w(count,INPUT+read(65410)-read(offset)+1)
            w(at,read(sz));w(total,read(sz)+read(count))
            g.iff(read(count).lt(2).or_(read(total).gt(8192)),lambda:w(rc,1))
        elif op=='append':
            w(count,read(total));w(at,read(sz));w(offset,0)
            w(total,read(total)+read(sz))
            g.iff(read(count).gt(1524).or_(read(total).gt(8192)),lambda:w(rc,1))
        if op not in ('truncate','appendln'):g.iff(read(target).eq(read(source)),lambda:w(rc,1))
        def update():
            w(REC,read(target));w(need,blocks(read(total))-pt(read(REC)+12))
            def apply():
                g.iff(read(need).gt(0),lambda:g.loop(read(need),156))
                g.iff(read(found).eq(0),lambda:name(read(target)))
                if op=='cp':
                    if permission:put(permission(read(target)),pt(permission(read(source))))
                    w(at,0);g.iff(pt(read(source)+12),lambda:g.loop(pt(read(source)+12),172))
                elif op=='truncate':g.iff(read(total).gt(read(sz)),clear)
                elif op=='appendln':g.loop(read(count),264)
                else:g.iff(read(count),lambda:g.loop(read(count),175))
                setsize(read(target),read(total));w(REC,read(target));g.call(162)
            g.iff((pt(USED)+read(need)).gt(COUNT),lambda:error('DISK FULL'),apply)
        g.iff(read(rc).eq(0),update,lambda:g.iff(read(out).eq(UART),error))
    need=32
    def handle(op):
        if dirs and op in dirs.OPS+['ls']:dirs.handle(g,op,arg,idx,error,permission);return
        arity={'ls':1,'df':0,'fsck':0,'mv':2,'cmp':2,'cp':2,'truncate':2,'dd':4,'append':2}.get(op,1)
        def valid():
            if op=='df':df();return
            if op=='fsck':fsck();return
            if op=='ls':w(idx,DIRECTORY);g.loop(32,168);return
            w(begin,read(41));g.call(166);w(r1,read(found))
            if dirs:
                if op=='mv':g.iff(read(found).eq(dirs.ROOT),lambda:w(rc,1))
                else:g.iff(read(found).and_(dirs.isdir(read(found))),lambda:w(rc,1))
            if op not in ('touch','truncate','appendln'):g.iff(read(found).eq(0),lambda:w(rc,1))
            if op in ('mv','cmp','cp','dd','append'):
                w(begin,read(42));g.call(166)
                if dirs:
                    if op in ('cp','mv'):
                        g.iff(read(found).and_(dirs.isdir(read(found))).and_(read(rc).eq(0)),lambda:g.call(211))
                    g.iff(read(found).and_(dirs.isdir(read(found))),lambda:w(rc,1))
                w(r2,read(found))
                if op=='cmp':g.iff(read(found).eq(0),lambda:w(rc,1))
            fn={'touch':touch,'rm':remove,'mv':move,'cmp':compare,'stat':stat,
                'du':lambda:number(pt(read(r1)+12).mul(192))}.get(op,lambda:transfer(op))
            g.iff(read(rc),error,fn)
        g.iff(read(arg).ge(2) if op=='appendln' else read(arg).eq(arity),valid,error)
    def execute():
        w(INPUT,pt(FIRST));w(scan,0);w(arg,0);w(rc,0);w(out,UART)
        g.loop(read(65410),165)
        g.cases(pt(COMMAND),[(i,lambda op=op:handle(op)) for i,op in enumerate(OPS+(dirs.OPS+['appendln'] if dirs else []),1)],error)
        w(STATUS,read(rc))
    def finish():
        g.iff(pt(COMMAND),execute)
        def full():
            w(100,UART);g.loop(24,3);w(out,UART);text('DISK FULL');w(STATUS,1);put(OOM,0)
        g.iff(pt(OOM),full)
    for fid,body in enumerate([decimal,token,lookup,find,listing,mark,audit,checkfree,copyblock,zeroword,compareword,bytecopy,finish],164):
        g.fdef(fid,body)
