# A scheduled RFX4 uses an ordinary RiscAPI table at 0x4ab0.
# s1/s2 are the scheduler's callbacks. Startjob expects a0 = status.
disk_stage:
addi sp sp -16
sw ra sp 0
lui a0 5
addi a0 a0 -1360
# Queue offset is 0, 4 or 8. Parallel tables begin at 4ad0..4b00.
lw t1 a0 -48
add t1 a0 t1
sw s1 t1 32
sw s2 t1 48
sw s4 t1 80
lw t0 t1 64
mv a1 s3
jalr ra t0 0
# An early return must not leave an upstream producer blocked.
mv s5 a0
drain_stage:
mv a0 s4
li a1 64
jalr ra s1 0
bne a0 zero drain_stage
mv a0 s5
lw ra sp 0
addi sp sp 16
ret

stage_syscall:
li t0 10
bne a0 t0 stage_io
lui t0 5
lw t1 t0 -1408
add t0 t0 t1
lw a0 t0 -1280
ret
stage_io:
li t0 2
bne a0 t0 stage_check_write
beq a1 zero stage_read
j stage_delegate
stage_check_write:
li t0 3
bne a0 t0 stage_delegate
li t0 1
bne a1 t0 stage_delegate
mv a0 a2
mv a1 a3
j stage_write
stage_read:
# A zero-size read never joins the pipe wait queue.
beq a3 zero terminal_zero
mv a0 a2
mv a1 a3
lui t0 5
lw t1 t0 -1408
add t0 t0 t1
lw t0 t0 -1328
jalr zero t0 0
stage_write:
lui t0 5
lw t1 t0 -1408
add t0 t0 t1
lw t0 t0 -1312
jalr zero t0 0
stage_delegate:
# Descriptor operations may temporarily rebind both scheduler windows.
addi sp sp -16
sw ra sp 0
lui t0 5
lw t1 t0 -1372
sw t1 sp 4
lw t1 t0 -1384
sw t1 sp 8
hi t0 0x16c4
lo t0 0x16c4
jalr ra t0 0
lui t0 5
lw t1 sp 4
sw t1 t0 -1372
lw t1 sp 8
sw t1 t0 -1384
lw ra sp 0
addi sp sp 16
ret

stage_puts:
mv t0 a0
stage_strlen:
lbu t1 t0 0
addi t0 t0 1
bne t1 zero stage_strlen
sub a1 t0 a0
addi a1 a1 -1
j stage_write
stage_putc:
addi sp sp -16
sw ra sp 0
sb a0 sp 4
addi a0 sp 4
li a1 1
j stage_print
stage_putu:
# Decimal conversion using the resident powers-of-ten table.
addi sp sp -16
sw ra sp 0
lui t0 2
addi t0 t0 1184
addi t1 t0 20
addi t2 sp 4
mv t3 t2
stage_digit:
lw t4 t0 0
li t5 48
stage_sub:
bltu a0 t4 stage_emit
sub a0 a0 t4
addi t5 t5 1
j stage_sub
stage_emit:
addi t0 t0 4
bne t3 t2 stage_keep
beq t0 t1 stage_keep
li t6 48
beq t5 t6 stage_digit
stage_keep:
sb t5 t3 0
addi t3 t3 1
bne t0 t1 stage_digit
mv a0 t2
sub a1 t3 t2
stage_print:
call stage_write
lw ra sp 0
addi sp sp 16
ret
