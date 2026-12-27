# Dispatch has parsed every stage. Claim two- and three-stage pump pipelines
# without redirection. Leave the existing shell's other commands intact.
probe:
li s4 0
beq s2 zero fallback
bne s1 zero fallback
lbu t0 sp 56
bne t0 zero fallback
lw t0 sp 12
lbu t1 t0 0
li t2 'p'
bne t1 t2 fallback
lbu t1 t0 1
li t2 'u'
bne t1 t2 fallback
lbu t1 t0 2
li t2 'm'
bne t1 t2 fallback
lbu t1 t0 3
li t2 'p'
bne t1 t2 fallback
lbu t1 t0 4
li t2 32
bne t1 t2 fallback
lw t0 sp 44
li s5 0
li t1 2
bne s2 t1 match_tally
li s5 2
lbu t1 sp 88
bne t1 zero fallback
j trylower
match_tally:
lbu t1 t0 0
li t2 't'
bne t1 t2 nomatch
lbu t1 t0 1
li t2 'a'
bne t1 t2 nomatch
lbu t1 t0 2
li t2 'l'
bne t1 t2 nomatch
lbu t1 t0 3
li t2 'l'
bne t1 t2 nomatch
lbu t1 t0 4
li t2 'y'
bne t1 t2 nomatch
lbu t1 t0 5
bne t1 zero nomatch
j launchpair
nomatch:
bne s5 zero fallback
trylower:
lbu t1 t0 0
li t2 'l'
bne t1 t2 fallback
lbu t1 t0 1
li t2 'o'
bne t1 t2 fallback
lbu t1 t0 2
li t2 'w'
bne t1 t2 fallback
lbu t1 t0 3
li t2 'e'
bne t1 t2 fallback
lbu t1 t0 4
li t2 'r'
bne t1 t2 fallback
lbu t1 t0 5
bne t1 zero fallback
beq s5 zero pairlower
lw t0 sp 76
j match_tally
pairlower:
li s5 1
j launchpair
fallback:
j 0x2060
launchpair:
# Require stack headroom. Three private stacks end at 0x4800, 0x4900 and 0x4a00.
lui t0 5
addi t0 t0 -1024
bltu sp t0 taskerror
lw a0 sp 12
addi a0 a0 5
sw a0 sp 0
mv a0 sp
call token
lw t0 sp 0
lbu t0 t0 0
bne t0 zero taskerror
li a1 0
call near_find
beq a0 zero taskerror
lui t0 4
addi t0 t0 1600
sw a0 t0 52
sw s5 t0 16
sw zero t0 20
sw zero t0 24
sw zero t0 28
sw zero t0 36
sw zero t0 40
sw zero t0 48
# Pipe B at 0x4a00. The run queue at 0x4a80 stores offsets in bytes.
# current, end, three states (0 ready, 1 full, 2 exited, 3 empty).
lui t3 5
addi t3 t3 -1536
sw zero t3 20
sw zero t3 24
sw zero t3 28
sw zero t3 36
sw zero t3 40
li t2 4
sw t2 t3 128
li t2 8
sw zero t3 136
sw zero t3 140
sw zero t3 144
li t4 2
bne s5 t4 pairsize
li t2 12
pairsize:
sw t2 t3 132
# Set up synthetic call frames. Consumer starts first on an empty pipe.
lui t1 4
addi t1 t1 1984
sw t1 t0 4
hi t2 produce
lo t2 produce
sw t2 t1 0
addi t1 t1 256
sw t1 t0 8
hi t2 consume
lo t2 consume
sw t2 t1 0
addi t1 t1 256
sw t1 t0 12
hi t2 lasttask
lo t2 lasttask
sw t2 t1 0
mv a0 t0
addi a1 t0 8
call switch
lui t0 4
lw a0 t0 1648
j pairdone
taskerror:
li a0 'E'
call near_putc
li a0 'R'
call near_putc
li a0 'R'
call near_putc
li a0 10
call near_putc
li a0 1
pairdone:
lui t0 3
sw a0 t0 -1016
j 0x2184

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
produce:
lui t0 4
lw a0 t0 1652
lw a1 a0 8
addi a0 a0 12
hi a2 offer
lo a2 offer
li a3 0
call pump
lui t0 4
li t1 1
sw t1 t0 1628
sw a0 t0 1648
li a0 4
li a1 2
j schedule
consume:
lui t0 4
lw t1 t0 1616
li a0 0
li a1 0
hi a2 receive
lo a2 receive
bne t1 zero do_lower
run_tally:
hi a3 report
lo a3 report
call tally
j consumed
do_lower:
li t2 2
beq t1 t2 middle
hi a3 write
lo a3 write
call lower
j consumed
middle:
hi a3 sendB
lo a3 sendB
call lower
lui t0 5
li t1 1
sw t1 t0 -1508
li a0 8
li a1 2
j schedule
lasttask:
li a0 0
li a1 0
hi a2 readB
lo a2 readB
j run_tally
consumed:
lui t0 4
beq a0 zero returned
sw a0 t0 1648
returned:
lui t1 5
lw t2 t1 -1408
addi a1 t0 1600
addi a0 a1 4
add a0 a0 t2
j switch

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
li t1 2
bne t0 t1 enterwrite
li a3 128
enterwrite:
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
li a0 0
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
report:
addi sp sp -16
sw ra sp 0
sw a1 sp 4
call putu
li a0 32
call near_putc
# putu caps at 65535. Split larger unsigned sums into a quotient
# and exactly four low digits. 1524 * 255 fits in six digits.
lw a0 sp 4
lui t0 2
addi t0 t0 1808
bltu a0 t0 smallsum
li t1 0
quotient:
sub a0 a0 t0
addi t1 t1 1
bgeu a0 t0 quotient
sw a0 sp 4
mv a0 t1
call putu
li t0 1000
call leading
li t0 100
call leading
li t0 10
call leading
lw a0 sp 4
smallsum:
call putu
li a0 10
call near_putc
lw ra sp 0
addi sp sp 16
ret

leading:
lw t1 sp 4
bgeu t1 t0 nonzero
li a0 48
j near_putc
nonzero:
# Once the top remaining digit is nonzero, the ordinary formatter
# supplies every remaining digit. Return to the report epilogue.
mv a0 t1
j smallsum
