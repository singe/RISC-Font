"""Emit a small C frontend and RV32I code generator as TrueType instructions.

Python assembles the compiler into fpgm at build time. The lexer, symbol
table, branch fixups and instruction selection run on document bytes.
"""
from font.ttasm import read,ex
from kernel.firmware import encode
from compiler import streams
from cpu.isa import PAYLOAD_MAX

# Free while the executable loader has the register file saved.
P,FAIL,DONE,DEPTH,VAR,VAL,OP,COUNT,CHAR,DELTA,ENTRY,DECL,LOOP=range(16,29)
SCAN=284
STREAM,CMP,RHS=29,30,31
TEXT=23400
SYMS=23700
BLOCK=23732
MAX_SOURCE=256
assert TEXT+MAX_SOURCE+10<SYMS and BLOCK+48<24000

def emit(g,buf,out):
    w=g.ws
    pc=read(out)
    def byte(i=0):return read(read(P)+i)
    def test(s):
        ok=ex(1)
        for i,b in enumerate(s.encode()):ok=ok.and_(byte(i).eq(b))
        return ok
    def bad():g.iff(read(FAIL).eq(0),lambda:w(FAIL,1))
    def check(cond):g.iff(cond.not_(),bad)
    def advance(n=1):w(P,read(P)+n)
    def space():return byte().eq(32).or_(byte().eq(10)).or_(byte().eq(9)).or_(byte().eq(13))
    g.fdef(234,lambda:g.iff(space(),advance))
    def skip():g.iff(space(),lambda:g.loop(16,234))
    def eat(s):
        check(test(s));advance(len(s));skip()
    def bounded(fn):
        g.iff(read(FAIL).eq(0),lambda:g.iff(pc.lt(PAYLOAD_MAX-3),
              lambda:(fn(),w(out,pc+4)),lambda:w(FAIL,2)))
    def ins(s):
        data=encode(0,*s.split()).to_bytes(4,'little')
        bounded(lambda:[w(buf+pc+i,b) for i,b in enumerate(data)])
    def sequence(code):
        for line in streams.sequence(code):ins(line)
    # Immediate of ADDI or LW in bits 31..20, first term goes directly to a0.
    def operand(v,load=False):
        def write():
            w(buf+pc,3 if load else 19);w(buf+pc+1,read(OP).eq(0).mul(2)+(35 if load else 3))
            w(buf+pc+2,v.mod(16).mul(16)+(1 if load else 0));w(buf+pc+3,v.q(16))
        bounded(write)
    def variable():
        valid=byte().ge(97).and_(byte().lt(123))
        w(VAR,0);g.iff(valid,lambda:w(VAR,byte()-97),bad)
        advance();skip()
    def digit():return byte().ge(48).and_(byte().lt(58))
    def decimal():
        g.iff(digit(),lambda:(w(VAL,read(VAL).mul(10)+byte()-48),advance()))
    g.fdef(235,decimal)
    def character():
        w(CHAR,byte());advance()
        def escape():
            w(CHAR,byte());advance()
            g.cases(read(CHAR),[(110,lambda:w(CHAR,10)),(116,lambda:w(CHAR,9)),
                    (92,lambda:None),(39,lambda:None),(34,lambda:None)],bad)
        g.iff(read(CHAR).eq(92),escape)
        check(read(CHAR).gt(0).and_(read(CHAR).lt(128)))
    def getchar():
        eat('getchar');eat('(');eat(')')
        sequence(streams.READ)
        g.iff(read(OP).eq(0),lambda:ins('mv a0 t1'))
    g.fdef(243,getchar)
    def term():
        def number():
            w(VAL,0);g.loop(4,235);check(read(VAL).lt(2048));operand(read(VAL))
        def literal():
            advance();character();check(test("'"));advance();operand(read(CHAR))
        def local():
            variable();check(read(SYMS+read(VAR)));operand(read(VAR).mul(4),True)
        g.iff(digit(),number,lambda:g.iff(test("'"),literal,
              lambda:g.iff(test('getchar'),lambda:g.call(243),local)))
        skip()
        g.iff(read(OP),lambda:g.iff(read(OP).eq(45),lambda:ins('sub a0 a0 t1'),lambda:ins('add a0 a0 t1')))
    def more():
        g.iff(test('+').or_(test('-')).and_(read(FAIL).eq(0)),
              lambda:(w(OP,byte()),advance(),skip(),term()))
    g.fdef(236,more)
    def expr():
        w(OP,0)
        g.iff(test('-'),lambda:(ins('li a0 0'),w(OP,45)))
        g.iff(test('-').or_(test('+')),lambda:(advance(),skip()))
        term();g.loop(15,236)
    g.fdef(244,expr)
    def comparison():
        g.call(244)
        # Bit 4 distinguishes comparisons from testing a plain sum.
        # Inverse branch funct3, plus 8 to exchange the operands.
        w(CMP,0)
        for token,kind in [('==',1),('!=',0),('<',5),('>',13),('<=',12),('>=',4)]:
            g.iff(test(token),lambda:w(CMP,kind+16))
        def compare():
            advance(1+byte(1).eq(61));skip()
            ins('sw a0 sp 112');w(RHS,pc)
            g.call(244)
            def immediate():
                # Fold a single literal/local into the second operand.
                w(out,read(RHS)-4)
                for i in range(4):w(buf+pc+i,read(buf+pc+4+i)-(2 if i==1 else 0))
                w(out,pc+4)
            def general():
                ins('mv t1 a0');ins('lw a0 sp 112')
            g.iff(pc.eq(read(RHS)+4),immediate,general)
            def boolean():
                def select(op):
                    ins(op+' 12');ins('li a0 1');ins('j 8');ins('li a0 0')
                g.cases(read(CMP),[(k+16,lambda op=op:select(op)) for k,op in
                    [(1,'bne a0 t1'),(0,'beq a0 t1'),(5,'bge a0 t1'),(13,'bge t1 a0'),
                     (12,'blt t1 a0'),(4,'blt a0 t1')]],bad)
            g.iff(read(LOOP).eq(0),boolean)
        g.iff(read(CMP),compare)
    g.fdef(237,comparison)
    def ret():
        g.iff(read(STREAM),lambda:(sequence(streams.FLUSH),sequence(streams.RESTORE)))
        for s in ['lw ra sp 108','lw s0 sp 104','addi sp sp 128','ret']:ins(s)
    def putc():
        ins('lw t0 s0 4');ins('jalr ra t0 0')
    def stringbyte():
        def output():
            character();w(OP,43);operand(read(CHAR));ins('mv a0 t1');putc()
        g.iff(byte().ne(34).and_(read(FAIL).eq(0)),output)
    g.fdef(238,stringbyte)
    def string():
        g.iff(read(STREAM),lambda:sequence(streams.FLUSH))
        eat('puts');eat('(');check(test('"'));advance();g.loop(64,238)
        eat('"');eat(')');eat(';');ins('li a0 10');putc()
    def putchar():
        eat('putchar');eat('(');g.call(237);eat(')');eat(';')
        g.iff(read(STREAM),lambda:sequence(streams.WRITE),putc)
    def assign():
        w(DECL,test('int'))
        def declare():
            check(read(DEPTH).eq(0));advance(3);check(space());skip()
        g.iff(read(DECL),declare)
        variable();check(read(SYMS+read(VAR)).ne(read(DECL)))
        w(ENTRY,read(VAR));eat('=');g.call(237);eat(';')
        w(SYMS+read(ENTRY),1)
        # SW a0, 4*index(sp)
        def store():
            i=read(ENTRY)
            w(buf+pc,35);w(buf+pc+1,32+i.mod(8).mul(2))
            w(buf+pc+2,161);w(buf+pc+3,i.q(8).mul(2))
        bounded(store)
    # B-type offsets are always a multiple of four, within +/-1024.
    def branch(at,delta,conditional):
        w(DELTA,delta+4096);d=read(DELTA)
        w(buf+at,99+d.q(2048).mod(2).mul(128))
        w(buf+at+1,d.mod(32).q(2));w(buf+at+2,5 if conditional else 0)
        w(buf+at+3,d.q(32).mod(64).mul(2)+d.q(4096).eq(0).mul(128))
    # Loop start, optional RHS fixup pair, first fixup pair, loop flag.
    frame=BLOCK+read(DEPTH).mul(6)
    def condition(slot):
        w(LOOP,1);g.call(237);w(LOOP,0)
        w(frame+slot,pc);w(frame+slot+1,read(CMP));ins('li zero 0')
    def fix(slot):
        at=read(frame+slot);kind=read(frame+slot+1)
        branch(at,pc-at,True)
        def compare():
            w(buf+at+1,read(buf+at+1)+kind.mod(8).mul(16))
            # Byte 2 holds rs2 and rs1 >> 1 (both registers are even).
            forward=(6<<4)|(10>>1)
            reverse=(10<<4)|(6>>1)
            w(buf+at+2,forward+kind.ge(24).mul(reverse-forward))
        g.iff(kind,compare)
    def begin():
        check(read(DEPTH).lt(8))
        w(frame+5,test('while'))
        g.iff(read(frame+5),lambda:eat('while'),lambda:eat('if'))
        eat('(');w(frame,pc);condition(3);w(frame+1,0)
        g.iff(test('&&'),lambda:(eat('&&'),condition(1)))
        eat(')');eat('{')
        g.iff(read(FAIL).eq(0),lambda:w(DEPTH,read(DEPTH)+1))
    def close():
        eat('}')
        def patch():
            w(DEPTH,read(DEPTH)-1)
            g.iff(read(frame+5),lambda:bounded(lambda:branch(pc,read(frame)-pc,False)))
            g.iff(read(FAIL).eq(0),lambda:(fix(3),g.iff(read(frame+1),lambda:fix(1))))
        g.iff(read(DEPTH),patch,lambda:w(DONE,1))
    def statement():
        def body():
            def result():
                eat('return');g.call(237);eat(';');ret()
            g.iff(test('}'),close,lambda:g.iff(test('return'),result,
                lambda:g.iff(test('while').or_(test('if')),begin,
                lambda:g.iff(test('putchar'),putchar,lambda:g.iff(test('puts'),string,assign)))))
        g.iff(read(DONE).eq(0).and_(read(FAIL).eq(0)),body)
    g.fdef(239,statement)
    # Conservative prepass so output-only programs retain compact code.
    # A literal containing "getchar" can also opt into stream support.
    def scan():
        g.iff(test('getchar'),lambda:w(STREAM,1))
        g.iff(byte(),advance)
    g.fdef(SCAN,scan)
    def compile_source():
        w(STREAM,0);w(P,TEXT);g.loop(MAX_SOURCE,SCAN);w(LOOP,0)
        for i in range(26):w(SYMS+i,0)
        w(P,TEXT);w(FAIL,0);w(DONE,0);w(DEPTH,0);w(out,16)
        skip();check(test('int'));advance(3);check(space());skip()
        eat('main');eat('(');g.iff(test('void'),lambda:eat('void'));eat(')');eat('{')
        for s in ['addi sp sp -128','sw ra sp 108','sw s0 sp 104','mv s0 a0']:ins(s)
        g.iff(read(STREAM),lambda:sequence(streams.START))
        g.loop(64,239)
        check(read(DONE).and_(byte().eq(0)))
        ins('li a0 0');ret()
        for i,b in enumerate(b'RFX4'+bytes(12)):w(buf+i,b)
        for i in (4,8):
            w(buf+i,(pc-16).mod(256));w(buf+i+1,(pc-16).q(256))
    g.fdef(240,compile_source)
