"""A single foreground reader. The font owns the wait, input queue and wake."""
from cpu.isa import ADR, CURSOR, VL, PC, STOP, STATUS, DYN_COUNT
from font.ttasm import read, ex
from font.layout import LIMIT, ORDINARY
from kernel import aout, bridge, disk
from kernel.disk import INPUT, UART, pt

# Gap between the three executable images and packed stage workspaces.
STATE, WAIT, TURN, NEXT, REM, ESC, REDIRECT, PROMPT = range(28952,28960)
DATA, HEADER = 28960,29104
assert aout.IMAGES+3*512 <= STATE and DATA+LIMIT+1 <= HEADER and HEADER+LIMIT+1 <= 29360
OFF, EMPTY, EOF = 0,1,2
DECODE_LINE=272
PORT, SCAN, SAVE, FEED, SHOW = range(265,270)


def emit(g, total, slot, part, context, checkpoint, transfer, resume_pc):
    w=g.ws
    def put(i,v):g.put(i,v,'SCFS')
    def match(s):
        test=read(total).eq(len(s))
        for i,c in enumerate(s):test=test.and_(read(INPUT+i).eq(ord(c)))
        return test
    def port():
        # 0 = delegated, 1 = would block, 2 = EOF, n+2 = n readable.
        def pop():
            w(VL,pt(DATA+pt(NEXT)))
            put(NEXT,pt(NEXT)+1)
            put(REM,pt(REM)-1)
        def state():
            w(VL,pt(STATE))
            g.iff(pt(REM),lambda:w(VL,pt(REM)+2))
        w(VL,0)
        g.iff(read(ADR).eq(0x4082),state,lambda:g.iff(pt(REM),pop))
    g.fdef(PORT,port)

    def save():
        put(HEADER+pt(NEXT),read(INPUT+pt(NEXT)))
        put(NEXT,pt(NEXT)+1)
    g.fdef(SAVE,save)
    def scan():
        g.iff(read(INPUT+pt(NEXT)).eq(60),lambda:put(REDIRECT,1))
        put(NEXT,pt(NEXT)+1)
    g.fdef(SCAN,scan)
    def begin():
        put(STATE,OFF);put(TURN,0);put(REM,0);put(REDIRECT,0);put(NEXT,0)
        g.loop(read(total),SCAN)
    def bind():
        g.iff(pt(aout.MODE).eq(aout.EXEC).and_(pt(REDIRECT).eq(0)),lambda:put(STATE,EMPTY))

    def show():
        # Restore the current submission after the loader restores the launch command.
        g.iff(pt(TURN),lambda:transfer(False,INPUT,HEADER,144),
              lambda:transfer(False,INPUT,aout.SAVED,144))
    g.fdef(SHOW,show)
    def publish():
        g.call(SHOW);g.call(bridge.PUBLISH)
    def park():
        # Persist guest registers, stack, open descriptors and executable before
        # reusing the input and output windows for the visible prompt.
        checkpoint(True);context(True)
        put(WAIT,1)
        at=read(CURSOR).q(32)+read(CURSOR).mod(32).ne(0)
        w(100,at.mul(32))
        g.iff(read(100).ge(1536),lambda:w(100,1504))
        for i,c in enumerate('INPUT'):w(read(100)+UART+i,ord(c))
        publish()
    def halted(finish):
        stopped=read(PC).eq(resume_pc).and_(read(STATUS).eq(1)).and_(pt(STATE).eq(EMPTY))
        g.iff(stopped,park,finish)
    def done():
        g.iff(pt(TURN),lambda:g.call(SHOW))
        put(TURN,0);put(STATE,OFF);put(REM,0)

    def queue(v):
        put(DATA+pt(REM),v);put(REM,pt(REM)+1)
    def feed():
        # Raw mode transmits everything. A leading colon selects quoted input.
        c=pt(HEADER+pt(NEXT))
        def quoted():
            def pending():
                g.iff(c.eq(64),lambda:queue(64),lambda:(queue(59),queue(c)))
                put(ESC,1)
            g.iff(pt(ESC).eq(2),pending,lambda:g.iff(c.eq(64),lambda:put(ESC,2),lambda:queue(c)))
        g.iff(pt(ESC),quoted,lambda:queue(c))
        put(NEXT,pt(NEXT)+1)
    g.fdef(FEED,feed)
    def line():
        put(ESC,read(INPUT).eq(58));put(NEXT,pt(ESC))
        g.iff(read(total).gt(pt(NEXT)),lambda:g.loop(read(total)-pt(NEXT),FEED))
        g.iff(pt(ESC).eq(2),lambda:queue(59))
        queue(10);put(NEXT,0)
    g.fdef(DECODE_LINE,line)
    def cancel():
        g.iff(pt(disk.DIRTY),lambda:g.call(163))
        g.call(200)
        w(disk.STATUS,130);checkpoint(True)
        for i,c in enumerate('CANCELLED'):w(UART+i,ord(c))
        publish();done()
    def submit():
        def refuse():
            for i,c in enumerate('INPUT - FINISH OR CANCEL'):w(UART+i,ord(c))
            g.call(bridge.PUBLISH)
        def deliver():
            put(TURN,1);put(NEXT,0);g.loop(read(total)+1,SAVE)
            put(WAIT,0);put(REM,0)
            def wake():
                g.iff(match('eof'),lambda:put(STATE,EOF),lambda:g.call(DECODE_LINE))
                context(False)
                w(100,UART);g.loop(24,3);w(CURSOR,0)
                w(STOP,0);w(STATUS,0);w(DYN_COUNT,0)
                w(part,0);g.call(149)
            g.iff(match('cancel'),cancel,wake)
        g.iff(match('roll').or_(match('snap')).or_(read(slot).ge(ORDINARY)),refuse,deliver)
    return begin,bind,halted,done,submit
