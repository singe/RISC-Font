# Cooperative ABI: save return PC, stack and all callee-saved registers.
# gp and tp are shared constants. Caller-saved registers follow RV32I ABI.
switch:
addi sp sp -64
sw ra sp 0
sw s0 sp 4
sw s1 sp 8
sw s2 sp 12
sw s3 sp 16
sw s4 sp 20
sw s5 sp 24
sw s6 sp 28
sw s7 sp 32
sw s8 sp 36
sw s9 sp 40
sw s10 sp 44
sw s11 sp 48
sw sp a0 0
lw sp a1 0
lw ra sp 0
lw s0 sp 4
lw s1 sp 8
lw s2 sp 12
lw s3 sp 16
lw s4 sp 20
lw s5 sp 24
lw s6 sp 28
lw s7 sp 32
lw s8 sp 36
lw s9 sp 40
lw s10 sp 44
lw s11 sp 48
addi sp sp 64
ret
# All tasks enter through one trampoline. The synthetic frame supplies
# s0 = entry, s1 = read, s2 = write. Return after the final slot exits.
startjob:
mv a0 s1
mv a1 s2
mv a2 s3
mv a3 s4
jalr ra s0 0
lui t0 4
# The final task supplies the pipeline exit status.
sw a0 t0 1648
lui t1 5
lw t2 t1 -1408
lw t3 t1 -1404
addi a0 t2 4
beq a0 t3 finished
li t4 1
bne t2 zero closeB
sw t4 t0 1628
j retire
closeB:
sw t4 t1 -1508
retire:
li a1 2
j schedule
finished:
addi a1 t0 1600
addi a0 a1 4
add a0 a0 t2
j switch

filein:
lui t0 4
lw t1 t0 1656
bgeu t1 a1 filefits
mv a1 t1
filefits:
sub t1 t1 a1
sw t1 t0 1656
mv a2 a1
lw a1 t0 1652
add t1 a1 a2
sw t1 t0 1652
addi sp sp -16
sw ra sp 0
sw a2 sp 4
call copybatch
lw a0 sp 4
lw ra sp 0
addi sp sp 16
ret

# a0 is the peer to wake. Scan from the next slot, wrap at end and
# skip sleeping or retired tasks. Never resume a closed producer.
schedule:
lui t0 5
addi t0 t0 -1408
lw t1 t0 0
lw t2 t0 4
add t3 t0 t1
sw a1 t3 8
add t3 t0 a0
# An empty reader can only wake a writer blocked on that pipe.
# A full writer or close can only wake a reader waiting for data.
lw t5 t3 8
li t4 3
bne a1 t4 wakecheck
li t4 1
wakecheck:
bne t4 t5 nowake
sw zero t3 8
nowake:
mv t4 t1
scanready:
addi t4 t4 4
bltu t4 t2 candidate
li t4 0
candidate:
add t3 t0 t4
lw t5 t3 8
bne t5 zero scanready
sw t4 t0 0
lui t0 4
addi t0 t0 1604
add a0 t0 t1
add a1 t0 t4
j switch

# A holds 128 bytes for three stages, 64 for pairs. B holds 64.
sendB:
lui a2 5
addi a2 a2 -1536
li a3 64
li a4 8
j enterwrite
offer:
lui a2 4
addi a2 a2 1600
li a4 4
li a3 64
lw t0 a2 16
addi t0 t0 -2
bne t0 zero enterwrite
li a3 128
enterwrite:
# Track total offered separately from the live pipe occupancy.
lw t0 a2 44
add t0 t0 a1
sw t0 a2 44
lui t1 5
lw t1 t1 -1364
bgeu t1 t0 acceptblock
mv a0 a1
ret
acceptblock:
addi sp sp -32
sw ra sp 0
sw s0 sp 4
sw s1 sp 8
sw a1 sp 12
sw s2 sp 16
sw s3 sp 20
sw a4 sp 24
mv s0 a0
mv s1 a1
mv s2 a2
mv s3 a3
refill:
beq s1 zero offered
lw t1 s2 20
sub a2 s3 t1
beq a2 zero blocked
bgeu s1 a2 fits
mv a2 s1
fits:
add a0 s2 t1
addi a0 a0 64
mv a1 s0
add s0 s0 a2
sub s1 s1 a2
add t1 t1 a2
sw t1 s2 20
call copybatch
j refill
blocked:
lw t1 s2 36
addi t1 t1 1
sw t1 s2 36
lw a0 sp 24
li a1 1
call schedule
j refill
offered:
lw a0 sp 12
lw s1 sp 8
lw s0 sp 4
lw s2 sp 16
lw s3 sp 20
lw ra sp 0
addi sp sp 32
ret

readB:
lui a2 5
addi a2 a2 -1536
li a3 4
j enterread
receive:
lui a2 4
addi a2 a2 1600
li a3 0
enterread:
addi sp sp -32
sw ra sp 0
sw a0 sp 4
sw a1 sp 8
sw a2 sp 16
sw a3 sp 20
retry:
lw t0 sp 16
lw t1 t0 20
lw t2 t0 24
bne t1 t2 available
mv a0 zero
lw t3 t0 28
bne t3 zero leave
sw zero t0 20
sw zero t0 24
lw t1 t0 40
addi t1 t1 1
sw t1 t0 40
lw a0 sp 20
li a1 3
call schedule
j retry
available:
sub a2 t1 t2
lw t3 sp 8
bgeu t3 a2 take
mv a2 t3
take:
add t1 t2 a2
sw t1 t0 24
lw a0 sp 4
add a1 t0 t2
addi a1 a1 64
sw a2 sp 12
call copybatch
lw a0 sp 12
leave:
lw ra sp 0
addi sp sp 32
ret
# All task offers and requests are word-aligned until the short EOF
# tail. Unroll 32-byte groups to keep the three stages under budget.
copybatch:
# Variable-size line writes may leave either pointer unaligned.
andi t0 a0 3
bne t0 zero shortcopy
andi t0 a1 3
bne t0 zero shortcopy
li t0 32
bltu a2 t0 shortcopy
bulkloop:
lw t1 a1 0
sw t1 a0 0
lw t1 a1 4
sw t1 a0 4
lw t1 a1 8
sw t1 a0 8
lw t1 a1 12
sw t1 a0 12
lw t1 a1 16
sw t1 a0 16
lw t1 a1 20
sw t1 a0 20
lw t1 a1 24
sw t1 a0 24
lw t1 a1 28
sw t1 a0 28
addi a0 a0 32
addi a1 a1 32
addi a2 a2 -32
bgeu a2 t0 bulkloop
shortcopy:
beq a2 zero nocopy
j 0xf28
nocopy:
ret
