# All five tasks drain stdin, including head -n 0. This guarantees
# that a producer can close even if its consumer needs only a prefix.
# The entire stream fits in the private 2 KiB slot. Only grep can add
# a final LF to a full file; the 64-byte EOF probe still fits.
takehead:
li t0 0
j toolcollect
taketail:
li t0 1
j toolcollect
reverse:
li t0 2
j toolcollect
backlines:
li t0 3
j toolcollect
translate:
li t0 4
toolcollect:
addi sp sp -16
sw ra sp 0
mv s0 a0
mv s1 a1
mv s2 a2
mv s3 a3
mv s4 a3
mv s5 t0
li s6 10
toolcollectnext:
mv a0 s4
li a1 64
jalr ra s0 0
add s4 s4 a0
bne a0 zero toolcollectnext
beq s3 s4 toolend
mv t0 s3
beq s5 zero firstlines
li t1 1
beq s5 t1 lastlines
li t1 2
beq s5 t1 revline
li t1 3
beq s5 t1 tacline
sw s2 sp 4
lbu t1 sp 4
lbu t2 sp 5
trloop:
lbu t3 t0 0
bne t3 t1 trskip
sb t2 t0 0
trskip:
addi t0 t0 1
bne t0 s4 trloop
j emitspan
firstlines:
beq s2 zero toolend
headscan:
lbu t1 t0 0
addi t0 t0 1
bne t1 s6 headnext
addi s2 s2 -1
beq s2 zero headstop
headnext:
bne t0 s4 headscan
headstop:
mv s4 t0
j emitspan
lastlines:
beq s2 zero toolend
addi t0 s4 -1
tailscan:
beq t0 s3 emitspan
addi t0 t0 -1
lbu t1 t0 0
bne t1 s6 tailscan
addi s2 s2 -1
bne s2 zero tailscan
addi s3 t0 1
j emitspan
revline:
mv t1 t0
revscan:
beq t0 s4 revstart
lbu t2 t0 0
beq t2 s6 revstart
addi t0 t0 1
j revscan
revstart:
addi t2 t0 -1
revswap:
bgeu t1 t2 revnext
lbu t3 t1 0
lbu t4 t2 0
sb t4 t1 0
sb t3 t2 0
addi t1 t1 1
addi t2 t2 -1
j revswap
revnext:
addi t0 t0 1
bltu t0 s4 revline
j emitspan
tacline:
addi s7 s4 -1
tacscan:
beq s7 s3 tacwrite
lbu t1 s7 -1
beq t1 s6 tacwrite
addi s7 s7 -1
j tacscan
tacwrite:
mv a0 s7
sub a1 s4 s7
jalr ra s1 0
mv s4 s7
bne s4 s3 tacline
j toolend
emitspan:
mv a0 s3
sub a1 s4 s3
jalr ra s1 0
toolend:
li a0 0
lw ra sp 0
addi sp sp 16
ret
