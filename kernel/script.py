"""Scriptorium. One statement per continuation glyph, with ordinary RV32I
commands borrowing as many subsequent slices as the scheduler needs.
"""
from font.ttasm import read, ex
from font.layout import LIMIT, EDITOR_EXTRA
from kernel import aout as a, bridge, dirs
from kernel.disk import pt, div, size, INPUT, UART, STATUS

(ORDINARY, RESET, START, NEXT, STEP, SCAN, ARG, INSERT, FETCH, RECORD,
 NUMBER, EXECUTE, RETURN, FAIL, COMPLETE, LIMIT_HIT) = range(285,301)
LAST=LIMIT_HIT
CAP, QUANTUM, BUDGET = 384,64,512
IF, LOOP = 1,2


def emit(g,base,slot,total,length,part,pending,transfer):
    # The gap left by the old inline files ends at the unnamed image.
    (active,ready,inner,pc,end,rc,acc,block,skip,head,cursor,budget,left,
     line_len,header_len,snapshot,bank,argc,arg1,arg2,seen_else)=range(base+96,base+117)
    header=base+128
    args=header+144
    output=args+144
    text=output+96
    saved=text+CAP
    assert saved+CAP==base+0x500
    # Temporary registers only while the CPU is idle.
    i,j,k,c,quote,escape,ok,start,n,value,stop,offset,batch,token,field=range(16,31)
    w=g.ws
    def put(addr,v):g.put(addr,v,'SCFS')
    def say(msg):
        for t,ch in enumerate(msg):w(UART+t,ord(ch))
    def match(s,prefix=False):
        cond=read(total).ge(len(s)) if prefix else read(total).eq(len(s))
        for t,ch in enumerate(s):cond=cond.and_(read(INPUT+t).eq(ord(ch)))
        return cond
    def choose(items,default):
        if not items:return default()
        cond,fn=items[0]
        g.iff(cond,fn,lambda:choose(items[1:],default))
    def lookup(addr):
        w(a.BEGIN,addr);w(a.RC,0);g.call(166)
        w(ok,read(a.RC).eq(0).and_(read(a.LENGTH).gt(0))
          .and_(read(read(a.BEGIN)+read(a.LENGTH)).eq(0))
          .and_(read(a.FOUND).ne(0)).and_(dirs.isdir(read(a.FOUND)).not_()))
        w(a.SRC,read(a.FOUND))
    def capture():
        transfer(True,INPUT,header,144)
        put(line_len,read(length));put(header_len,read(total));put(left,QUANTUM)
    def publish(msg=None,code=0,paused=False):
        put(active,int(paused));put(inner,0);put(ready,0)
        transfer(False,INPUT,header,144)
        w(length,pt(line_len));w(total,pt(header_len))
        w(100,UART);g.loop(24,3)
        if msg:say(msg)
        else:transfer(False,UART,output,96)
        w(STATUS,code);g.call(bridge.PUBLISH)
    g.fdef(LIMIT_HIT,lambda:publish("STEP LIMIT",124))
    g.fdef(FAIL,lambda:publish('SCRIPT ERR',2))
    def fail():g.call(FAIL)
    g.fdef(COMPLETE,lambda:publish(code=pt(rc)))
    def advance():
        put(ready,1);put(pending,read(slot)+1);put(pending+1,read(part)+1)
    def next_line():
        choose([(pt(pc).ge(pt(end)),lambda:g.iff(pt(block),fail,lambda:g.call(COMPLETE))),
                (pt(budget).eq(0),lambda:g.call(LIMIT_HIT)),
                (pt(left).eq(0).or_(read(part).ge(EDITOR_EXTRA-48)),lambda:publish('PAUSED',0,True))],advance)
    g.fdef(NEXT,next_line)
    def proceed():g.call(NEXT)

    # Save plain path arguments separately from the command being submitted.
    def argument():
        w(c,read(INPUT+read(i)))
        def separator():
            g.iff(read(i).eq(read(start)).or_(pt(argc).ge(2)),lambda:w(ok,0))
            g.iff(pt(argc).lt(2),lambda:put(arg1+pt(argc),read(i)+1))
            put(argc,pt(argc)+1);w(INPUT+read(i),0);w(start,read(i)+1)
        def check():
            def between(lo,hi):return read(c).ge(ord(lo)).and_(read(c).lt(ord(hi)+1))
            valid=between('a','z').or_(between('A','Z')).or_(between('0','9'))
            for ch in './_-':valid=valid.or_(read(c).eq(ord(ch)))
            g.iff(valid.not_(),lambda:w(ok,0))
        g.iff(read(c).eq(32),separator,check)
        w(i,read(i)+1)
    g.fdef(ARG,argument)
    def fetch():
        g.call(204);put(pt(bank)+read(a.I)-1,read(a.C))
        g.iff(read(a.C).ne(10).and_(read(a.C).lt(32).or_(read(a.C).gt(126))),lambda:w(ok,0))
    g.fdef(FETCH,fetch)
    def launch():
        for reg in [pc,acc,block,skip,cursor,seen_else]:put(reg,0)
        put(rc,read(STATUS));put(budget,BUDGET)
        transfer(True,UART,output,96)
        g.iff(read(batch),lambda:publish('JOB READY',0,True),proceed)
    def load():
        lookup(INPUT+read(offset))
        def copy():
            put(end,size(read(a.SRC)));w(a.I,0);g.loop(pt(end),FETCH)
            def accept():
                # Replace the old snapshot only after validating the whole file.
                def freeze():
                    transfer(False,a.BUF,text,CAP);transfer(True,a.BUF,saved,CAP);put(snapshot,pt(end))
                g.iff(read(batch),freeze)
                launch()
            g.iff(read(ok),accept,fail)
        g.iff(read(ok).and_(size(read(a.SRC)).gt(0)).and_(size(read(a.SRC)).lt(CAP+1)),copy,fail)
    def begin():
        capture();put(argc,0);w(ok,1)
        w(batch,read(INPUT).eq(ord('b')));w(offset,10-read(batch))
        w(i,read(offset));w(start,read(i))
        g.iff(read(total).gt(read(i)),lambda:g.loop(read(total)-read(i),ARG))
        transfer(True,INPUT,args,144)
        def valid():
            put(bank,text)
            def replay():
                put(bank,saved);put(end,pt(snapshot));g.iff(pt(end),launch,fail)
            dash=read(INPUT+read(offset)).eq(45).and_(read(INPUT+read(offset)+1).eq(0))
            g.iff(read(batch).and_(dash),replay,load)
        g.iff(read(ok).and_(read(start).lt(read(total))).and_(read(256+0x4188).eq(0)),valid,fail)
    g.fdef(START,begin)

    # Interpolate before normal shell parsing. Preserve quotes and escapes
    # for the guest lexer and never evaluate the inserted bytes again.
    def append(v):
        g.iff(read(j).lt(LIMIT),lambda:(w(INPUT+read(j),v),w(j,read(j)+1)),lambda:w(ok,0))
    def insert():
        ch=pt(args+read(k))
        g.iff(ch.ne(0),lambda:(append(ch),w(k,read(k)+1)))
    g.fdef(INSERT,insert)
    def decimal(v):
        w(value,v)
        for d in [1000,100,10,1]:
            w(k,div(read(value),d))
            g.iff(ex(v).ge(d) if d!=1 else ex(1),lambda:append(read(k)+48))
            w(value,read(value)-read(k).mul(d))
    def scan():
        def consume():
            w(c,pt(pt(bank)+pt(pc)));put(pc,pt(pc)+1)
            def literal():append(read(c))
            def quoted():
                g.iff(read(quote).eq(0).or_(read(quote).eq(read(c))),
                      lambda:w(quote,read(quote).eq(0).bin(read(c).mul(64),'MUL')))
                literal()
            def expand():
                w(token,pt(pt(bank)+pt(pc)))
                def arg():
                    w(field,read(token)-49)
                    def copy():
                        w(k,pt(arg1+read(field)));g.loop(LIMIT,INSERT)
                    g.iff(pt(argc).gt(read(field)),copy,lambda:w(ok,0))
                    put(pc,pt(pc)+1)
                following=pt(pt(bank)+pt(pc)+1)
                name=following.ge(65).and_(following.lt(91)).or_(following.ge(97).and_(following.lt(123)))
                name=name.or_(following.eq(95)).or_(following.ge(48).and_(following.lt(58)))
                choose([(read(token).eq(110).and_((pt(pc)+1).lt(pt(end))).and_(name),literal),
                        (read(token).eq(49).or_(read(token).eq(50)),arg),
                        (read(token).eq(110),lambda:(decimal(pt(acc)),put(pc,pt(pc)+1))),
                        (read(token).eq(63),lambda:(decimal(pt(rc)),put(pc,pt(pc)+1)))],literal)
            choose([(read(c).eq(10),lambda:w(stop,1)),
                    (read(escape),lambda:(literal(),w(escape,0))),
                    (read(c).eq(92).and_(read(quote).ne(39)),lambda:(literal(),w(escape,1))),
                    (read(c).eq(39).or_(read(c).eq(34)),quoted),
                    (read(c).eq(36).and_(pt(skip).eq(0)).and_(read(quote).ne(39)).and_(pt(pc).lt(pt(end))),expand)],literal)
        g.iff(read(stop).eq(0).and_(pt(pc).lt(pt(end))),consume)
    g.fdef(SCAN,scan)
    def digit():
        w(c,read(INPUT+read(i))-48)
        g.iff(read(c).lt(0).or_(read(c).gt(9)),lambda:w(ok,0))
        w(value,read(value).mul(10)+read(c));w(i,read(i)+1)
    g.fdef(NUMBER,digit)
    def arithmetic(op):
        at=5 if op=='exit' else 6
        w(value,0);w(i,at)
        def parse():
            g.loop(read(total)-at,NUMBER)
            if op=='add n':w(value,pt(acc)+read(value))
            if op=='sub n':w(value,pt(acc)-read(value))
            def accept():
                if op=='exit':put(rc,read(value));g.call(COMPLETE)
                else:put(acc,read(value));proceed()
            g.iff(read(ok).and_(read(value).ge(0)).and_(read(value).lt(256 if op=='exit' else 10000)),accept,fail)
        g.iff(read(total).gt(at).and_(read(total).lt(at+5)),parse,fail)

    # Count newline-delimited records, including an unterminated tail.
    # Continue unusually long records on another glyph.
    def record():
        g.iff(read(stop).eq(0).and_(read(a.I).lt(read(n))),
              lambda:(g.call(204),w(stop,read(a.C).eq(10))))
    g.fdef(RECORD,record)
    def loop():
        put(head,read(start));put(block,LOOP)
        def records():
            lookup(INPUT+11)
            def consume():
                w(n,size(read(a.SRC)));w(a.I,pt(cursor));w(stop,0)
                def chunk():
                    g.loop(128,RECORD);put(cursor,read(a.I))
                    g.iff(read(stop).eq(0).and_(read(a.I).lt(read(n))),
                          lambda:(put(pc,pt(head)),put(block,0)))
                g.iff(read(a.I).lt(read(n)),chunk,lambda:(put(skip,1),put(cursor,0)))
                proceed()
            g.iff(read(ok),consume,fail)
        choose([(match('while true'),proceed),
                (match('while n'),lambda:(put(skip,pt(acc).eq(0)),proceed())),
                (match('while read ',True),records)],fail)
    def defer():
        # Reserve a fresh train before starting a potentially long pipeline.
        put(pc,read(start));put(budget,pt(budget)+1)
        publish('PAUSED',0,True)
    def execute():
        put(inner,1)
        for t in range(256):w(t,0)
        g.call(RESET);w(STATUS,pt(rc));g.call(ORDINARY)
    g.fdef(EXECUTE,execute)
    def statement():
        def condition():
            put(block,IF);put(seen_else,0)
            g.iff(match('if fail').or_(match('if ok')),
                  lambda:(put(skip,match('if fail').eq(pt(rc).eq(0))),proceed()),fail)
        def otherwise():
            g.iff(pt(block).eq(IF).and_(pt(seen_else).eq(0)),
                  lambda:(put(seen_else,1),put(skip,pt(skip).not_()),proceed()),fail)
        def close():
            g.iff(pt(block).eq(LOOP).and_(pt(skip).eq(0)),lambda:put(pc,pt(head)))
            put(block,0);put(skip,0);proceed()
        def simple():
            actions=[(match(op+' ',True),lambda op=op:arithmetic(op)) for op in ['let n','add n','sub n','exit']]
            for word in ['source','batch','resume','cancel','ed','roll','snap','restore']:
                actions.append((match(word).or_(match(word+' ',True)),fail))
            choose(actions,lambda:g.iff(read(part).gt(32),defer,lambda:g.call(EXECUTE)))
        choose([(read(total).eq(0),proceed),
                (match('if ',True),lambda:g.iff(pt(block),fail,condition)),
                (match('while ',True),lambda:g.iff(pt(block),fail,loop)),
                (match('else'),otherwise),
                (match('fi'),lambda:g.iff(pt(block).eq(IF),close,fail)),
                (match('done'),lambda:g.iff(pt(block).eq(LOOP),close,fail)),
                (pt(skip),proceed)],simple)
    def step():
        put(ready,0);put(left,pt(left)-1);put(budget,pt(budget)-1)
        w(start,pt(pc));w(j,0);w(stop,0);w(ok,1);w(quote,0);w(escape,0)
        g.loop(LIMIT+1,SCAN);w(total,read(j));w(INPUT+read(j),0)
        g.iff(read(ok).and_(read(stop).or_(pt(pc).eq(pt(end)))),statement,fail)
    g.fdef(STEP,step)
    def returned():
        put(inner,0);put(rc,read(STATUS));transfer(True,UART,output,96);proceed()
    g.fdef(RETURN,returned)
    def dispatch(ordinary):
        def paused():
            capture()
            choose([(match('cancel'),lambda:publish('CANCELLED',130)),
                    (match('resume'),proceed)],lambda:publish('RESUME OR CANCEL',2,True))
        g.iff(pt(active),paused,ordinary)
    def start_script():
        g.iff(match('source -s ',True).or_(match('batch -s ',True)),
              lambda:g.call(START),lambda:g.call(ORDINARY))
    def resume(ordinary):g.iff(pt(ready),lambda:g.call(STEP),ordinary)
    def done():g.iff(pt(inner),lambda:g.call(RETURN),lambda:g.call(bridge.PUBLISH))
    return inner,dispatch,start_script,resume,done
