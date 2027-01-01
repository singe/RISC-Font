"""Carbon Paper v1. All stream parsing, validation and serialization are FDEFs."""
from font.ttasm import Emitter,read,ex
from kernel.disk import DIRECTORY,WIDTH,COUNT,USED,DIRTY,LIMIT,pt,physical,size,div,blocks
# Opcodes in the renderer interface, followed by the document alphabet.
SAVE,NEXT,ACCEPT=0xe110,0xe111,0xe112
VERSION,RECORD,END=0xe120,0xe121,0xe122
BASE=0xe200
MAX_WORDS=2731
# Private state above the block device. Import scratch is only used on
# a new face, before any editor command. A failed candidate is discarded.
MODE,INDEX,S1,S2=range(LIMIT+2,LIMIT+6)
POS=2
BUF=4
A,B,I,R,L,N,X,Y,Z,J,H,T,PRIOR,OK,TAIL=range(15)
def attach(g,put,cmap,model,small):
    w=g.ws
    def store(i,v):g.put(i,v,'SCFS')
    def output(i,v):g.put(1,'SZP2',i,v,'SCFS',0,'SZP2')
    def fail():store(MODE,9)
    def require(valid):g.iff(valid.not_(),fail)
    def digest(value):
        w(A,(read(A)+value+1).mod(16777216))
        w(B,(read(B)+read(A)).mod(16777216))
    def begin():
        w(A,pt(S1));w(B,pt(S2))
        w(R,DIRECTORY+pt(INDEX).mul(WIDTH))
    def advance():
        digest(4096)
        store(S1,read(A));store(S2,read(B));store(INDEX,pt(INDEX)+1)
    def init(mode):
        store(MODE,mode);store(INDEX,0);store(S1,1);store(S2,0)
    def export_start():
        g.iff(pt(38144).eq(0).and_(pt(DIRTY).eq(0)),lambda:(init(1),output(0,1),output(1,VERSION)),lambda:output(0,0))
    def encode(value):
        w(X,value);digest(read(X));output(read(I),BASE+read(X));w(I,read(I)+1)
    def export_word():
        block=pt(read(R)+13+read(J).q(64))
        w(Y,pt(physical(block)+read(J).mod(64)))
        # Never copy deleted files or stale bytes past logical EOF.
        g.iff(read(J).eq(read(N)-1),lambda:trim())
        encode(read(Y).mod(4096));encode(read(Y).q(4096));w(J,read(J)+1)
    def trim():
        for k,m in [(1,256),(2,65536)]:
            g.iff(read(TAIL).eq(k),lambda:w(Y,read(Y).mod(m)))
    def lengths():
        w(N,div(read(L)+2,3));w(TAIL,read(L)-div(read(L),3).mul(3))
    def export_file():
        begin();w(I,1);w(H,1)
        for j in range(7):
            w(H,read(H).and_(pt(read(R)+j)))
            w(X,0);g.iff(read(H),lambda:w(X,pt(read(R)+j)));encode(read(X))
        w(L,size(read(R)));lengths()
        encode(read(L).mod(4096));encode(read(L).q(4096))
        w(J,0);g.iff(read(N),lambda:g.loop(read(N),180))
        output(read(I),RECORD);output(0,read(I));advance()
    def digest_digits():
        return (pt(S1).mod(4096),pt(S1).q(4096),pt(S2).mod(4096),pt(S2).q(4096))
    def footer():
        for j,d in enumerate(digest_digits()):w(X,d);output(j+1,BASE+read(X))
        output(5,END);output(0,5);store(MODE,0)
    def export_next():
        output(0,0)
        g.iff(pt(MODE).eq(1),lambda:g.iff(pt(INDEX).lt(32),export_file,footer))
    def start():
        # The host routes imports to an isolated, newly created face.
        g.iff(pt(0).eq(0).and_(pt(3).eq(0)).and_(pt(MODE).eq(0)).and_(pt(USED).eq(0)),lambda:(init(2),store(POS,0),store(3,2)),fail)
    def digit():
        g.iff(pt(3).eq(2).and_(pt(POS).lt(9+2*MAX_WORDS)),lambda:(store(BUF+pt(POS),read(X)),store(POS,pt(POS)+1)),lambda:store(3,9))
    def validate_name():
        w(H,1)
        for j in range(7):
            w(X,pt(BUF+j))
            require(read(X).eq(0).or_(read(H).and_(read(X).gt(32)).and_(read(X).lt(127))))
            w(H,read(X).ne(0))
        require(pt(BUF).ne(0).or_(read(L).eq(0)))
        w(PRIOR,DIRECTORY)
        g.iff(pt(BUF).and_(pt(INDEX)),lambda:g.loop(pt(INDEX),181))
    def unique():
        w(OK,1)
        for j in range(7):w(OK,read(OK).and_(pt(read(PRIOR)+j).eq(pt(BUF+j))))
        require(read(OK).eq(0));w(PRIOR,read(PRIOR)+WIDTH)
    def allocate():
        store(read(R)+13+read(J),pt(USED)+read(J)+1);w(J,read(J)+1)
    def import_word():
        w(X,pt(read(I)));w(Y,pt(read(I)+1))
        digest(read(X));digest(read(Y))
        w(Y,read(X)+read(Y).mul(4096))
        g.iff(read(J).eq(read(N)-1),lambda:(w(Z,read(Y)),trim(),require(read(Z).eq(read(Y)))))
        store(physical(pt(USED)+read(J).q(64)+1)+read(J).mod(64),read(Y))
        w(I,read(I)+2);w(J,read(J)+1)
    def install():
        for j in range(7):store(read(R)+j,pt(BUF+j))
        for j in range(9):digest(pt(BUF+j))
        store(read(R)+8,read(L).mod(256));store(read(R)+9,read(L).q(256))
        store(read(R)+12,read(T));w(J,0)
        g.iff(read(T),lambda:g.loop(read(T),182))
        w(I,BUF+9);w(J,0)
        g.iff(read(N),lambda:g.loop(read(N),183))
        store(USED,pt(USED)+read(T));advance();store(POS,0)
    def record():
        require(pt(3).eq(2).and_(pt(MODE).eq(2)).and_(pt(INDEX).lt(32)).and_(pt(POS).ge(9)))
        begin();w(L,pt(BUF+7)+pt(BUF+8).mul(4096))
        require(read(L).lt(8193))
        def verify():
            lengths();w(T,blocks(read(L)))
            require(pt(POS).eq(9+read(N).mul(2)).and_((pt(USED)+read(T)).lt(COUNT+1)))
            validate_name()
            g.iff(pt(MODE).eq(2),install)
        g.iff(pt(MODE).eq(2),verify)
    def end():
        require(pt(3).eq(2).and_(pt(MODE).eq(2)).and_(pt(INDEX).eq(32)).and_(pt(POS).eq(4)))
        for j,d in enumerate(digest_digits()):require(pt(BUF+j).eq(d))
        g.iff(pt(MODE).eq(2),lambda:(store(MODE,3),store(POS,0)))
    def clear():
        for j in range(8):store(read(I)+j,0)
        w(I,read(I)+8)
    def accept():
        output(0,0)
        def publish():
            w(I,2);g.loop(685,184);store(MODE,4);output(0,1)
        g.iff(pt(3).eq(2).and_(pt(MODE).eq(3)).and_(pt(POS).eq(0)),publish,fail)
    funcs=[export_word,unique,allocate,import_word,clear,digit,export_start,export_next,start,record,end,accept]
    for i,body in enumerate(funcs,180):g.fdef(i,body)
    for c,f in [(SAVE,186),(NEXT,187),(VERSION,188),(RECORD,189),(END,190),(ACCEPT,191)]:
        e=Emitter();e.code.append(0);e.put(0,'SZP2');e.call(f)
        cmap[c]=put('paper'+str(c),model,e)
    for i in range(4096):
        e=Emitter();e.code.append(0);e.put(0,'SZP2');e.ws(X,i);e.call(185)
        cmap[BASE+i]=put('digit'+str(i),small,e)
