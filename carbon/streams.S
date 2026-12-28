# Job ABI (read, write, optional argument, 2048-byte private workspace).
# Each program drains stdin and writes ordinary bytes to its bound stdout.
# grep stores input incrementally in the first 1536 bytes and emits a
# selected line as soon as it ends. The prefix table starts at byte 1600.
streamgrep:
addi sp sp -64
sw ra sp 0
mv s0 a0
mv s1 a1
mv s2 a2
addi s6 a3 1600
lui t0 5
lw t1 t0 -1364
li t2 1524
beq t1 t2 grepworkspace
# Each slot has an independent 16 KiB virtual line buffer.
lui t0 12
sub a3 a3 t0
slli a3 a3 3
lui t0 48
add a3 a3 t0
grepworkspace:
mv s3 a3
mv s4 a3
mv s5 a3
li s7 0
li s8 0
li s9 1
li s10 10
# Compute longest proper prefix/suffix lengths for the literal.
sb zero s6 0
li t0 1
li t1 0
prefixnext:
add t2 s2 t0
lbu t3 t2 0
beq t3 zero grepblock
prefixcheck:
add t2 s2 t1
lbu t4 t2 0
beq t3 t4 prefixhit
beq t1 zero prefixstore
add t2 s6 t1
lbu t1 t2 -1
j prefixcheck
prefixhit:
addi t1 t1 1
prefixstore:
add t2 s6 t0
sb t1 t2 0
addi t0 t0 1
j prefixnext
grepblock:
mv a0 s3
li a1 64
jalr ra s0 0
beq a0 zero grepeof
add s3 s3 a0
grepscan:
lbu t0 s4 0
addi s4 s4 1
beq t0 s10 grepline
bne s8 zero grepcont
greptest:
add t1 s2 s7
lbu t2 t1 0
beq t2 t0 grepadvance
beq s7 zero grepcont
add t1 s6 s7
lbu s7 t1 -1
j greptest
grepadvance:
addi s7 s7 1
lbu t2 t1 1
bne t2 zero grepcont
li s8 1
grepcont:
bltu s4 s3 grepscan
j grepblock
grepline:
beq s8 zero grepskip
mv a0 s5
sub a1 s4 s5
jalr ra s1 0
li s9 0
grepskip:
mv s5 s4
li s7 0
li s8 0
j grepcont
grepeof:
beq s8 zero grepret
sb s10 s4 0
addi s4 s4 1
mv a0 s5
sub a1 s4 s5
jalr ra s1 0
li s9 0
grepret:
mv a0 s9
lw ra sp 0
addi sp sp 64
ret

# wc counts LF, ASCII whitespace-delimited words, and bytes.
streamwc:
addi sp sp -16
sw ra sp 0
mv s0 a0
mv s1 a1
mv s2 a3
li s3 0
li s4 0
li s5 0
li s6 0
li s7 10
li s8 32
li s9 5
wcblock26:
mv a0 s2
li a1 64
jalr ra s0 0
beq a0 zero wcout26
add s5 s5 a0
mv t0 s2
add t1 t0 a0
wcscan26:
lbu t2 t0 0
addi t0 t0 1
beq t2 s7 wclf26
beq t2 s8 wcws26
addi t3 t2 -9
bltu t3 s9 wcws26
bne s6 zero wcnext26
addi s4 s4 1
li s6 1
j wcnext26
wclf26:
addi s3 s3 1
wcws26:
li s6 0
wcnext26:
bltu t0 t1 wcscan26
j wcblock26
wcout26:
mv a1 s2
mv a0 s3
call wcdecimal
sb s8 a1 0
addi a1 a1 1
mv a0 s4
call wcdecimal
sb s8 a1 0
addi a1 a1 1
mv a0 s5
call wcdecimal
sb s7 a1 0
addi a1 a1 1
sub a1 a1 s2
mv a0 s2
jalr ra s1 0
li a0 0
lw ra sp 0
addi sp sp 16
ret
wcdecimal:
li t0 1000
li t1 48
li t4 1000
li t5 100
li t6 10
mv t3 a1
wcdigit:
li t2 48
wcdecsub:
bltu a0 t0 wcdecemit
sub a0 a0 t0
addi t2 t2 1
j wcdecsub
wcdecemit:
bne t3 a1 wcdecput
beq t2 t1 wcdecnext
wcdecput:
sb t2 a1 0
addi a1 a1 1
wcdecnext:
beq t0 t4 wchundreds
beq t0 t5 wctens
addi a0 a0 48
sb a0 a1 0
addi a1 a1 1
ret
wchundreds:
mv t0 t5
j wcdigit
wctens:
mv t0 t6
j wcdigit
