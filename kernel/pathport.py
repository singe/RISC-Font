"""TrueType side of the byte-wide file_find port. No host calls."""
from font.ttasm import read
from kernel.disk import pt,DIRTY,CREATED
from kernel import dirs

# The RV core uses low/high register pairs. The byte bus carries BL or VL.
BL,VL,ADR=78,80,82
PATH,REGS=27200,27330
assert PATH+129<=REGS and REGS+64<32432

def emit(g,permission):
    w=g.ws
    def put(i,v):dirs.put(g,i,v)
    def store():
        # A scheduler yield can occur in the middle of the copy.
        put(PATH+read(ADR)-0x4000,read(BL).mod(256))
    def copy():
        c=pt(PATH+read(16))
        def byte():
            w(dirs.BUFFER+read(16),c)
            g.iff(c.eq(0),lambda:w(17,1),
                  lambda:g.iff(c.lt(33).or_(c.gt(126)),lambda:w(dirs.RC,1)))
        g.iff(read(17).eq(0),byte)
        w(16,read(16)+1)
    def lookup():
        # Save the caller's registers across the shared directory walker.
        scratch=[5,8,9,10,11,12,14,16,17,49,50]
        for i in scratch:put(REGS+i,read(i))
        w(VL,0);w(dirs.RC,0);w(16,0);w(17,0)
        g.loop(129,227)
        r=read(dirs.FOUND)
        def create():
            w(dirs.FOUND,read(dirs.EMPTY))
            # An unlink followed immediately by create may reuse this
            # same slot before another write has closed its old blocks.
            g.iff(pt(DIRTY).eq(r),lambda:g.call(163))
            put(CREATED,r)
            dirs.create_name(g,r)
            for i in range(8,13):put(r+i,0)
            put(permission(r),0)
        def find():
            w(dirs.BEGIN,dirs.BUFFER);g.call(166)
            missing=r.eq(0).and_(read(dirs.RC).eq(0)).and_(read(dirs.EMPTY))
            g.iff(missing.and_(read(ADR).eq(0x4001)),create)
            g.iff(r.and_(dirs.isdir(r).not_()),lambda:w(VL,dirs.slot(r)))
        valid=read(17).and_(read(dirs.RC).eq(0)).and_(read(dirs.BUFFER))
        g.iff(valid,find)
        for i in scratch:w(i,pt(REGS+i))
    g.fdef(225,lookup);g.fdef(226,store);g.fdef(227,copy)
