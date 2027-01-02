"""Inline RV32I sequences for cc. Resolve local jumps at font build time."""
def sequence(source):
    code=[]
    labels={}
    for line in source.strip().splitlines():
        line=line.strip()
        if line.endswith(':'):labels[line[:-1]]=len(code)
        else:code.append(line.split())
    for i,parts in enumerate(code):
        if parts[-1] in labels:parts[-1]=str(4*(labels[parts[-1]]-i))
        yield ' '.join(parts)

# Scheduled jobs each own an aligned workspace. Output occupies [0,128),
# input [128,256). s3 is the output cursor, s1..s2 the unread interval.
# A standalone API has no workspace and must retain live terminal I/O.
START="""
sw s1 sp 116
sw s2 sp 120
sw s3 sp 124
li s1 0
li s2 0
li a0 10
lw t0 s0 28
jalr ra t0 0
li s3 0
bge zero a0 ready
mv s3 a0
ready:
"""
READ="""
bne s1 s2 available
addi sp sp -16
sw a0 sp 4
mv a2 sp
li a3 1
beq s3 zero refill
andi a2 s3 -128
addi a2 a2 128
li a3 128
refill:
mv s1 a2
li a0 2
li a1 0
lw t0 s0 28
jalr ra t0 0
mv s2 s1
bge zero a0 empty
add s2 s1 a0
empty:
li t1 -1
beq s1 s2 restore
lbu t1 s1 0
addi s1 s1 1
restore:
lw a0 sp 4
addi sp sp 16
j end
available:
lbu t1 s1 0
addi s1 s1 1
end:
"""
WRITE="""
beq s3 zero terminal
sb a0 s3 0
addi s3 s3 1
andi t0 s3 127
bne t0 zero end
addi s3 s3 -128
mv a2 s3
li a3 128
li a0 3
li a1 1
lw t0 s0 28
jalr ra t0 0
j end
terminal:
lw t0 s0 4
jalr ra t0 0
end:
"""
FLUSH="""
andi a3 s3 127
beq a3 zero end
sw a0 sp 112
sub s3 s3 a3
mv a2 s3
li a0 3
li a1 1
lw t0 s0 28
jalr ra t0 0
lw a0 sp 112
end:
"""
RESTORE="""
lw s1 sp 116
lw s2 sp 120
lw s3 sp 124
"""
