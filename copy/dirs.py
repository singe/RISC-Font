"""Directory links and PATH resolution emitted as TrueType instructions."""
from ttasm import read,ex
from disk import DIRECTORY,WIDTH,pt,div,INPUT,UART,REC,V,OFF
import guide

# Virtual root precedes the first of 32 real records. Parent links and
# cwd are relative to ROOT, so zero-initialised storage denotes /.
ROOT=DIRECTORY-WIDTH
PARENT,KIND,CWD,PATHLEN,PATH=26600,26640,26680,26681,26682
PREVIOUS,SWITCHED=26760,26761
assert PATH+64<PREVIOUS and SWITCHED<32432
OPS=['mkdir','rmdir','cd','pwd','export PATH=','echo $PATH','echo $PWD']
# The directory scanner shares the disk lookup ABI, FDEFs 166 and 167.
EMPTY,FOUND,IDX,LENGTH,BEGIN,RC=5,8,9,11,12,14
BASE,DONE,POS,PART,SCAN,LONG,COMMAND,STOP,DENIED,EXPLICIT,DEPTH,NODE,INITIAL,WORK,TEMP=range(49,64)
# The guest attachment window is idle during standalone path lookup.
BUFFER=256+0x5a80
def slot(r):return div(r-ROOT,WIDTH)
def parent(r):return pt(PARENT+slot(r))+ROOT
def isdir(r):return ex(r).eq(ROOT).or_(pt(KIND+slot(r)))
def cwd():return pt(CWD)+ROOT
def put(g,p,v):g.put(p,v,'SCFS')
def link(g,r,base,kind=0):
    put(g,PARENT+slot(r),base-ROOT)
    put(g,KIND+slot(r),kind)
def visible(g):
    # A hidden record must still look occupied to the flat firmware's
    # allocator. Its first byte cannot match a printable shell name.
    r=read(REC)
    g.iff(read(OFF).eq(0).and_(read(V)),lambda:
        g.iff(parent(r).ne(cwd()).or_(isdir(r)),lambda:g.ws(V,255)))
def created(g,permission):
    r=read(REC)
    g.iff(read(OFF).eq(0).and_(pt(r).eq(0)).and_(read(V)),
          lambda:(link(g,r,cwd()),put(g,permission(r),0)))
def create_name(g,r):
    link(g,r,read(BASE))
    for i in range(8):
        g.iff(read(LENGTH).gt(i),lambda:put(g,r+i,read(read(BEGIN)+i)),lambda:put(g,r+i,0))

def emit(g,permission):
    w=g.ws
    def find():
        w(EMPTY,0);w(FOUND,0);w(IDX,DIRECTORY);g.loop(32,167)
    def step():
        def resolve():
            b=read(BEGIN)
            w(LENGTH,0)
            for i in range(8):
                c=read(b+i)
                g.iff(read(LENGTH).eq(i).and_(c.gt(32)).and_(c.ne(47)),lambda:w(LENGTH,i+1))
            dot=read(b).eq(46)
            def ordinary():
                g.iff(read(LENGTH).gt(7),lambda:w(RC,1),find)
            def leaf():
                g.iff(dot.and_(read(LENGTH).eq(2)).and_(read(b+1).eq(46)),
                      lambda:w(FOUND,parent(read(BASE))),ordinary)
            g.iff(read(LENGTH).eq(0).or_(dot.and_(read(LENGTH).eq(1))),lambda:w(FOUND,read(BASE)),leaf)
            def descend():
                def nextpart():
                    w(BASE,read(FOUND));w(BEGIN,b+read(LENGTH)+1)
                g.iff(read(FOUND).and_(isdir(read(FOUND))),nextpart,lambda:w(RC,1))
            g.iff(read(b+read(LENGTH)).eq(47),descend,lambda:w(DONE,1))
        g.iff(read(DONE).eq(0).and_(read(RC).eq(0)),resolve)
    def lookup():
        w(BASE,cwd());w(DONE,0);w(FOUND,0);w(EMPTY,0);w(LENGTH,0)
        g.iff(read(read(BEGIN)).eq(47),lambda:(w(BASE,ROOT),w(BEGIN,read(BEGIN)+1)))
        g.loop(33,209)
        g.iff(read(DONE).eq(0).or_(read(RC)),lambda:(w(RC,1),w(FOUND,0)))
    def destination():
        # mv/cp FILE DIR uses the source basename inside DIR.
        w(BASE,read(FOUND));w(BEGIN,BUFFER);w(LENGTH,0)
        for i in range(8):
            w(BUFFER+i,pt(read(6)+i))
            g.iff(read(BUFFER+i).and_(read(LENGTH).eq(i)),lambda:w(LENGTH,i+1))
        find()
    def pathpart():
        def search():
            w(RC,0);w(BEGIN,BUFFER+read(PART));g.call(166)
            def candidate():
                w(BASE,read(FOUND));w(BEGIN,INPUT);w(LENGTH,read(STOP))
                find()
                def consider():
                    g.iff(pt(permission(read(FOUND))),lambda:w(COMMAND,read(FOUND)),lambda:w(DENIED,1))
                g.iff(read(FOUND).and_(isdir(read(FOUND)).not_()),consider)
            g.iff(read(FOUND).and_(isdir(read(FOUND))),candidate)
            w(PART,read(POS)+1)
        g.iff(read(BUFFER+read(POS)).eq(0).and_(read(COMMAND).eq(0)),search)
        w(POS,read(POS)+1)
    def searchpath():
        w(COMMAND,0);w(DENIED,0);w(POS,0);w(PART,0)
        for i in range(65):
            c=pt(PATH+i)
            g.iff(c.eq(58).or_(pt(PATHLEN).eq(i)),lambda:w(BUFFER+i,0),lambda:w(BUFFER+i,c))
        g.loop(pt(PATHLEN)+1,212)
    def word():
        # Find the last argument of a simple echo redirection.
        c=read(read(SCAN))
        g.iff(c.eq(32),lambda:w(PART,read(SCAN)+1))
        g.iff(c.eq(62),lambda:w(INITIAL,1))
        g.iff(c.eq(124),lambda:w(TEMP,1))
        w(SCAN,read(SCAN)+1)
    def classify():
        w(STOP,0);w(EXPLICIT,0);w(WORK,0)
        for i in range(8):
            c=read(INPUT+i)
            def more():
                g.iff(c.eq(47),lambda:w(EXPLICIT,1));w(STOP,i+1)
            g.iff(read(STOP).eq(i).and_(c.gt(32)),more)
        def bare():
            w(WORK,1)
            # Existing commands (including the resident pipeline stages)
            # retain priority. Explicit paths can always select a namesake.
            for group in list(guide.GROUPS.values())[:3]:
                for key in group:
                    if len(key)>7:continue
                    cond=read(STOP).eq(len(key))
                    for i,b in enumerate(key.encode()):cond=cond.and_(read(INPUT+i).eq(b))
                    g.iff(cond,lambda:w(WORK,0))
        g.iff(pt(PATHLEN).and_(read(STOP)).and_(read(STOP).lt(8)).and_(read(EXPLICIT).eq(0)),bare)
        # The RV32I firmware has seven-byte leaf operands. For simple
        # cat and echo redirection, bind its view to the operand's parent.
        def operand():
            w(PART,INPUT+4);w(INITIAL,0);w(TEMP,0);w(SCAN,INPUT)
            g.loop(read(65410),218)
            simple=read(PART).eq(INPUT+4).and_(read(INPUT).eq(99)).or_(read(INITIAL).and_(read(INPUT).eq(101)))
            g.iff(simple.and_(read(TEMP).eq(0)),lambda:w(WORK,2))
        cat=read(INPUT).eq(99).and_(read(INPUT+1).eq(97)).and_(read(INPUT+2).eq(116)).and_(read(INPUT+3).eq(32))
        echo=read(INPUT).eq(101).and_(read(INPUT+1).eq(99)).and_(read(INPUT+2).eq(104)).and_(read(INPUT+3).eq(111)).and_(read(INPUT+4).eq(32))
        g.iff(cat.or_(echo),operand)
    def ancestor():
        g.iff(read(NODE).ne(ROOT),lambda:(w(BUFFER+read(DEPTH),read(NODE)),
            w(DEPTH,read(DEPTH)+1),w(NODE,parent(read(NODE)))))
    def printpart():
        w(DEPTH,read(DEPTH)-1);w(NODE,read(BUFFER+read(DEPTH)))
        w(read(0),47);w(0,read(0)+1)
        for i in range(7):
            c=pt(read(NODE)+i)
            g.iff(c,lambda:(w(read(0),c),w(0,read(0)+1)))
    def pwd():
        w(NODE,cwd());w(DEPTH,0);g.loop(32,215)
        g.iff(read(DEPTH),lambda:g.loop(read(DEPTH),216),lambda:w(UART,47))
    for i,fn in enumerate([step,lookup,destination,pathpart,searchpath,classify,ancestor,printpart,pwd,word],209):
        g.fdef(i,fn)

def handle(g,op,arg,idx,error,permission):
    """Standalone directory commands run at the disk commit boundary."""
    w=g.ws
    def fail(message='ERR'):error(message)
    def lookup(ptr):w(BEGIN,ptr);g.call(166)
    if op=='export PATH=':
        n=read(65410)-12
        def save():
            put(g,PATHLEN,n)
            for i in range(64):
                g.iff(n.gt(i),lambda:put(g,PATH+i,read(INPUT+12+i)))
        g.iff(n.lt(65).and_(read(arg).eq(1)),save,lambda:fail('Invalid PATH'))
    elif op=='echo $PATH':
        for i in range(64):g.iff(pt(PATHLEN).gt(i),lambda:w(UART+i,pt(PATH+i)))
    elif op in ('pwd','echo $PWD'):g.call(217)
    elif op=='ls':
        w(LONG,0);w(FOUND,cwd())
        def operands():
            flag=read(INPUT+3).eq(45).and_(read(INPUT+4).eq(108)).and_(read(INPUT+5).lt(33))
            w(LONG,flag)
            g.iff(read(arg).gt(read(LONG)),lambda:lookup(read(41+read(LONG))))
        g.iff(read(arg),operands)
        def show():
            w(BASE,read(FOUND));w(idx,DIRECTORY);g.loop(32,168)
        good=read(arg).lt(2+read(LONG)).and_(read(FOUND)).and_(isdir(read(FOUND)))
        g.iff(good,show,lambda:fail('Not a directory'))
    elif op=='cd' or op=='mkdir' or op=='rmdir':
        def perform():
            lookup(read(41))
            r=read(FOUND)
            if op=='cd':
                g.iff(r.and_(isdir(r)),lambda:put(g,CWD,r-ROOT),lambda:fail('Not a directory'))
            elif op=='mkdir':
                def create():
                    create_name(g,read(EMPTY));put(g,KIND+slot(read(EMPTY)),1)
                    put(g,permission(read(EMPTY)),0)
                g.iff(r,lambda:fail('File exists'),lambda:g.iff(read(EMPTY).and_(read(RC).eq(0)),create,fail))
            else:
                def remove():
                    w(WORK,0)
                    for i in range(32):
                        rec=DIRECTORY+i*WIDTH
                        g.iff(pt(rec).and_(parent(rec).eq(r)),lambda:w(WORK,1))
                    def erase():
                        put(g,r,0);link(g,r,ex(ROOT))
                    g.iff(read(WORK),lambda:fail('Directory not empty'),erase)
                good=r.and_(isdir(r)).and_(r.ne(ROOT)).and_(r.ne(cwd()))
                g.iff(good,remove,lambda:fail('Not removable'))
        g.iff(read(arg).eq(1),perform,lambda:g.iff(read(arg).eq(0).and_(ex(int(op=='cd'))),lambda:put(g,CWD,0),fail))
