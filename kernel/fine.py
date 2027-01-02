"""Fine Editor. Emit an interactive line editor into TrueType bytecode.

Only active between complete submissions, so the editor borrows the idle
CPU frame for its text and pathname. Nothing touches the file before w.
"""
from font.layout import ORDINARY, LIMIT
from font.ttasm import read, ex
from kernel import aout as a, bridge, dirs, disk, foreground as tty, upload
from kernel.disk import INPUT, UART, STATUS, pt, size

ACTIVE = tty.HEADER+LIMIT+1
assert ACTIVE < 29360
MAX_BYTES, MAX_LINES = a.tinycc.MAX_SOURCE, 32
REPLY, OPEN, FETCH, SCAN, COPY, INSERT, PRINT, PATH, RESOLVE, CHECK, COMMIT = range(273,284)
LAST=COMMIT


def emit(g,frame,total,slot):
    length,dirty,mode,lo,hi,target,failed=range(frame,frame+7)
    name=frame+8
    text=name+LIMIT+1
    # Registers are dead on this standalone path. Keep the lookup and
    # publication registers free. BUF holds a candidate until validated.
    i,n,line,want,ok,col,out,src,dst,k,end=range(16,27)
    w=g.ws
    def put(p,v):g.put(p,v,'SCFS')
    def say(s):
        for j,c in enumerate(s):w(UART+j,ord(c))
    def match(s,exact=True):
        cond=read(total).eq(len(s)) if exact else read(total).ge(len(s))
        for j,c in enumerate(s):cond=cond.and_(read(INPUT+j).eq(ord(c)))
        return cond
    def repeat(count,fn):
        g.iff(ex(count).gt(0),lambda:g.loop(count,fn))
    def close(msg,code=0):
        put(ACTIVE,0);put(tty.WAIT,0);w(STATUS,code);say(msg)
    def lookup(addr):
        w(a.BEGIN,addr);w(a.RC,0);g.call(166)
        w(ok,read(a.RC).eq(0).and_(read(a.LENGTH).gt(0))
          .and_(read(read(a.BEGIN)+read(a.LENGTH)).eq(0))
          .and_(read(a.FOUND).eq(0).or_(dirs.isdir(read(a.FOUND)).not_())))
    def pathname():
        w(dirs.BUFFER+read(i),pt(name+read(i)));w(i,read(i)+1)
    g.fdef(PATH,pathname)
    def resolve():
        w(i,0);g.loop(LIMIT+1,PATH);lookup(dirs.BUFFER)
    g.fdef(RESOLVE,resolve)
    def fetch():
        g.call(204);w(a.BUF+read(a.I)-1,read(a.C))
    g.fdef(FETCH,fetch)
    def load():
        w(a.SRC,read(a.FOUND));w(n,0)
        g.iff(read(a.SRC),lambda:w(n,size(read(a.SRC))))
        w(a.I,0)
        g.iff(read(n).lt(MAX_BYTES+1),lambda:repeat(read(n),FETCH),lambda:w(ok,0))
    def scan():
        c=read(a.BUF+read(i))
        g.iff(c.ne(10).and_(c.lt(32).or_(c.gt(126))),lambda:w(ok,0))
        g.iff(read(col).eq(0),lambda:w(line,read(line)+1))
        g.iff(c.eq(10),lambda:w(col,0),lambda:w(col,read(col)+1))
        g.iff(read(col).gt(LIMIT).or_(read(line).gt(MAX_LINES)),lambda:w(ok,0))
        w(i,read(i)+1)
    g.fdef(SCAN,scan)
    def check():
        w(i,0);w(col,0);w(line,0);repeat(read(n),SCAN)
    g.fdef(CHECK,check)
    def commit():
        put(text+read(i),read(a.BUF+read(i)));w(i,read(i)+1)
    g.fdef(COMMIT,commit)
    def accept():
        put(length,read(n));w(i,0);repeat(read(n),COMMIT)
    def start():
        put(mode,0);put(dirty,0);put(failed,0)
        for j in range(LIMIT-2):put(name+j,read(INPUT+3+j))
        g.call(RESOLVE)
        def valid():
            put(target,read(a.FOUND));load()
            g.iff(read(ok),lambda:g.call(CHECK))
            def enter():
                accept();put(ACTIVE,1);put(tty.WAIT,1)
                g.iff(pt(target),lambda:say('EDIT'),lambda:say('NEW'))
            g.iff(read(ok),enter,lambda:close('TEXT OR SIZE LIMIT',1))
        busy=pt(upload.ACTIVE).or_(read(256+0x4188)).or_(pt(disk.DIRTY))
        g.iff(busy,lambda:close('FINISH JOB OR UPLOAD',1),
              lambda:g.iff(read(total).gt(3).and_(read(ok)),valid,lambda:close('USAGE: ed FILE',2)))
        g.call(bridge.PUBLISH)
    g.fdef(OPEN,start)

    def copy():
        w(a.BUF+read(dst),pt(read(src)));w(src,read(src)+1);w(dst,read(dst)+1)
    g.fdef(COPY,copy)
    def append(addr,count):
        w(src,addr);repeat(count,COPY)
    def buffer():
        w(n,pt(length));w(dst,0);append(text,read(n))
    def printbyte():
        c=read(a.BUF+read(i))
        def newline():
            g.iff(read(col).mod(32).or_(read(col).eq(0)),
                  lambda:w(out,read(out)+32-read(col).mod(32)))
            w(col,0)
        def char():
            w(read(out),c);w(out,read(out)+1);w(col,read(col)+1)
        g.iff(c.eq(10),newline,char);w(i,read(i)+1)
    g.fdef(PRINT,printbyte)
    def show():
        w(i,0);w(col,0);w(out,UART)
        g.iff(read(n),lambda:g.loop(read(n),PRINT),lambda:say('EMPTY'))
    def view():
        g.call(RESOLVE);load()
        g.iff(read(ok),show,lambda:say('READ ERROR'))
    def save():
        buffer();g.call(RESOLVE)
        def publish():
            w(a.SRC,0);w(a.END,dirs.BUFFER);w(a.COUNT_OUT,read(n))
            put(a.MODE,a.OK);g.call(a.PUBLISH_BUFFER)
            def success():
                put(target,read(a.DST));put(dirty,0);put(failed,0);say('WRITTEN')
            def failure():
                put(failed,1);say('DISK FULL - BUFFER KEPT')
            g.iff(pt(a.MODE).eq(a.OK),success,failure)
            put(a.MODE,0)
        g.iff(read(ok).and_(read(a.FOUND).eq(pt(target))),publish,lambda:say('PATH ERROR'))
    def remove():
        # Explicit recovery only. Protect the open record even via a path alias.
        lookup(INPUT+3)
        def unlink():
            w(disk.REMOVE_RECORD,read(a.FOUND));g.call(disk.REMOVE_FILE);say('REMOVED')
        g.iff(pt(failed).and_(read(ok)).and_(read(a.FOUND)).and_(read(a.FOUND).ne(pt(target))),
              unlink,lambda:say('REFUSED'))
    def splice():
        # Build prefix, replacement and suffix off to the side. The 1040-byte
        # publication window comfortably holds even a rejected candidate.
        w(dst,0);append(text,pt(lo))
        def separator():
            w(a.BUF+read(dst),10);w(dst,read(dst)+1)
        g.iff(pt(lo).and_(pt(lo).eq(pt(length))).and_(pt(text+pt(lo)-1).ne(10)),separator)
        append(tty.DATA,pt(tty.REM))
        append(text+pt(hi),pt(length)-pt(hi))
        w(n,read(dst));w(ok,read(n).lt(MAX_BYTES+1));g.call(CHECK)
        def apply():
            accept();put(dirty,1)
            g.iff(pt(mode).eq(1),lambda:say('APPEND'),lambda:(put(mode,0),say('OK')))
        g.iff(read(ok),apply,lambda:say('LIMIT - BUFFER KEPT'))
    def locate():
        g.iff(read(line).eq(read(want)),lambda:w(end,read(i)+1))
        def nextline():
            w(line,read(line)+1)
            g.iff(read(line).eq(read(want)),lambda:w(k,read(i)+1))
        g.iff(pt(text+read(i)).eq(10),nextline)
        w(i,read(i)+1)
    g.fdef(INSERT,locate)
    def addressed():
        op=read(INPUT)
        w(want,0);w(ok,read(total).ge(3).and_(read(total).lt(5)).and_(read(INPUT+1).eq(32)))
        for j in (2,3):
            c=read(INPUT+j)
            def digit():
                g.iff(c.lt(48).or_(c.gt(57)),lambda:w(ok,0))
                w(want,read(want).mul(10)+c-48)
            g.iff(read(total).gt(j),digit)
        w(i,0);w(line,1);w(k,0);w(end,0);repeat(pt(length),INSERT)
        def select():
            put(lo,read(k));put(hi,read(end))
            def delete():
                put(tty.REM,0);splice()
            def edit():
                g.iff(op.eq(105),lambda:put(hi,pt(lo)))
                put(mode,2);say('LINE')
            g.iff(op.eq(100),delete,edit)
        g.iff(read(ok).and_(read(end)),select,lambda:say('BAD LINE'))
    def command():
        op=read(INPUT)
        def quit():
            g.iff(pt(dirty),lambda:say('UNSAVED - w OR Q'),lambda:close('QUIT'))
        choices=[('p',lambda:(buffer(),show())),('v',view),('w',save),('q',quit),
                 ('Q',lambda:close('DISCARDED')),('a',lambda:(put(mode,1),say('APPEND')))]
        def other():
            g.iff(match('rm ',False),remove,lambda:
                g.iff(op.eq(105).or_(op.eq(99)).or_(op.eq(100)),addressed,lambda:say('p a i N c N d N w q Q v')))
        g.iff(read(total).eq(1),lambda:g.cases(op,[(ord(c),fn) for c,fn in choices],other),other)
    def enter():
        def data():
            put(tty.NEXT,0);g.loop(read(total)+1,tty.SAVE);put(tty.REM,0);g.call(tty.DECODE_LINE)
            g.iff(pt(mode).eq(1),lambda:(put(lo,pt(length)),put(hi,pt(length))))
            splice()
        g.iff(match('.'),lambda:(put(mode,0),say('OK')),data)
    def reply():
        def handle():
            g.iff(match('cancel'),lambda:close('CANCELLED',130),
                  lambda:g.iff(match('eof'),lambda:close('DISCARDED'),lambda:g.iff(pt(mode),enter,command)))
        reserved=match('snap').or_(match('roll')).or_(read(slot).ge(ORDINARY))
        g.iff(reserved,lambda:say('INPUT - FINISH OR CANCEL'),handle)
        g.call(bridge.PUBLISH)
    g.fdef(REPLY,reply)
    def dispatch(ordinary):
        ed=match('ed').or_(match('ed ',False)).and_(match('ed -h').not_())
        g.iff(ed,lambda:g.call(OPEN),ordinary)
    return dispatch
