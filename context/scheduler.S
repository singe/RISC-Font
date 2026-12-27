# Dispatch has parsed every stage. Only claim two-stage pump pipelines
# without redirection. Leave the existing shell's other commands intact.
probe:
li s4 0
li t0 1
bne s2 t0 fallback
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
lbu t1 t0 0
li t2 't'
bne t1 t2 trylower
lbu t1 t0 1
li t2 'a'
bne t1 t2 trylower
lbu t1 t0 2
li t2 'l'
bne t1 t2 trylower
lbu t1 t0 3
li t2 'l'
bne t1 t2 trylower
lbu t1 t0 4
li t2 'y'
bne t1 t2 trylower
lbu t1 t0 5
bne t1 zero trylower
li s5 0
j launchpair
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
li s5 1
j launchpair
fallback:
j 0x2060
launchpair:
# Require stack headroom. Two private stacks end at 0x4800 and 0x4900.
lui t0 5
addi t0 t0 -1536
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
sw a0 t0 12
sw s5 t0 16
sw zero t0 20
sw zero t0 24
sw zero t0 28
sw zero t0 36
sw zero t0 40
sw zero t0 48
# Set up both synthetic call frames. Consumer starts first on an empty pipe.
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
lw a0 t0 1612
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
addi a0 t0 1604
addi a1 t0 1608
j switch
consume:
lui t0 4
lw t1 t0 1616
li a0 0
li a1 0
hi a2 receive
lo a2 receive
bne t1 zero do_lower
hi a3 report
lo a3 report
call tally
j consumed
do_lower:
hi a3 write
lo a3 write
call lower
consumed:
lui t0 4
beq a0 zero returned
sw a0 t0 1648
returned:
addi a0 t0 1608
addi a1 t0 1600
j switch

# Stream a producer offer into the bounded linear pipe. If the offer
# straddles a batch, s0 and s1 preserve the precise source cursor.
offer:
addi sp sp -32
sw ra sp 0
sw s0 sp 4
sw s1 sp 8
sw a1 sp 12
mv s0 a0
add s1 a0 a1
refill:
lui t0 4
addi t0 t0 1600
lw t1 t0 20
add t2 t0 t1
addi t2 t2 64
addi t3 t0 128
push:
beq s0 s1 offered
beq t2 t3 blocked
lbu t4 s0 0
sb t4 t2 0
addi s0 s0 1
addi t2 t2 1
j push
blocked:
li t1 64
sw t1 t0 20
lw t1 t0 36
addi t1 t1 1
sw t1 t0 36
addi a0 t0 4
addi a1 t0 8
call switch
j refill
offered:
sub t1 t2 t0
addi t1 t1 -64
sw t1 t0 20
lw a0 sp 12
lw s1 sp 8
lw s0 sp 4
lw ra sp 0
addi sp sp 32
ret

# read returns a short span when the current batch ends. It only
# returns zero after close, even for a file with an exact final block.
receive:
addi sp sp -16
sw ra sp 0
sw a0 sp 4
sw a1 sp 8
retry:
lui t0 4
addi t0 t0 1600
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
addi a0 t0 8
addi a1 t0 4
call switch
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
call 0xf28
lw a0 sp 12
leave:
lw ra sp 0
addi sp sp 16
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
