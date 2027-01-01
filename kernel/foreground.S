# Table offset 28. Keep the original fs_call for all non-terminal reads.
terminal_call:
li t0 2
bne a0 t0 ordinary_call
bne a1 zero ordinary_call
beq a3 zero terminal_zero
lui t0 36
lbu t1 t0 130
beq t1 zero ordinary_call
li t2 1
bne t1 t2 terminal_ready
# Suspend exactly once. The device wakes us with bytes or sticky EOF.
pagebreak
terminal_resume:
lbu t1 t0 130
terminal_ready:
addi t1 t1 -2
mv a0 t1
bltu t1 a3 terminal_copy
mv a0 a3
terminal_copy:
mv t2 a0
beq t2 zero terminal_return
terminal_byte:
lbu t1 t0 131
sb t1 a2 0
addi a2 a2 1
addi t2 t2 -1
bne t2 zero terminal_byte
terminal_return:
ret
terminal_zero:
li a0 0
ret
ordinary_call:
hi t0 0x16c4
lo t0 0x16c4
jalr zero t0 0
