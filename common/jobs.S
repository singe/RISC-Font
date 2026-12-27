# Preserve the normal fast path for single builtins. resolve keeps a0 intact.
jobsingle:
bne a1 zero jobparsed
call resolve
beq t2 zero oldsingle
beq a2 zero jobparsed
oldsingle:
li a1 0
j 0x2024
jobparsed:
j 0x1fa8
# Shell dispatch. s2 = last stage index. The old parser already split pipes.
probe:
li s4 0
# A legacy-only pipeline keeps its existing switches and redirection.
# Preflight without tokenizing, then bind all slots if a job requires it.
addi a3 sp 12
mv a4 s2
lookjob:
lw a0 a3 0
call resolve
beq t2 zero fallback
beq a2 zero usejobs
beq a4 zero fallback
addi a3 a3 32
addi a4 a4 -1
j lookjob
usejobs:
lw a0 sp 12
call resolve
lui t0 5
addi t0 t0 -1024
bltu sp t0 taskerror
li s5 0
addi s6 sp 12
lui s7 4
addi s7 s7 1984
lui s8 4
addi s8 s8 1604
stage:
lbu t0 s6 12
bne t0 zero taskerror
sw s7 s8 0
hi t0 startjob
lo t0 startjob
sw t0 s7 0
sw t2 s7 4
# Both stream callbacks are common to all tasks. Two additional arguments
# carry a literal (if present) and the slot-specific scratch pointer.
lui t0 12
slli t1 s5 11
add t0 t0 t1
sw t0 s7 20
sw zero s7 16
hi t0 streamgrep
lo t0 streamgrep
bne t0 t2 noargument
sw a1 sp 0
mv a0 sp
call token
lbu t0 a0 0
beq t0 zero taskerror
li t1 45
beq t0 t1 taskerror
sw a0 s7 16
lw a1 sp 0
noargument:
bne s5 zero upstream
# Bind a single filename on the first stage as stdin.
beq s1 zero jobnamed
lbu t0 a1 0
bne t0 zero taskerror
mv a0 s1
j jobopened
jobnamed:
sw a1 sp 0
mv a0 sp
call token
lw t0 sp 0
lbu t0 t0 0
bne t0 zero taskerror
li a1 0
call near_find
beq a0 zero taskerror
jobopened:
lui t0 4
lw t1 a0 8
addi a0 a0 12
sw a0 t0 1652
sw t1 t0 1656
hi t0 filein
lo t0 filein
j bindread
upstream:
lbu t0 a1 0
bne t0 zero taskerror
hi t0 receive
lo t0 receive
li t1 1
beq s5 t1 bindread
hi t0 readB
lo t0 readB
bindread:
sw t0 s7 8
hi t0 write
lo t0 write
beq s5 s2 bindwrite
hi t0 offer
lo t0 offer
beq s5 zero bindwrite
hi t0 sendB
lo t0 sendB
bindwrite:
sw t0 s7 12
beq s5 s2 launch
addi s5 s5 1
addi s6 s6 32
addi s7 s7 256
addi s8 s8 4
lw a0 s6 0
call resolve
bne t2 zero stage
j taskerror
fallback:
j 0x2060
launch:
lui t0 4
addi t0 t0 1600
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
sw zero t3 136
sw zero t3 140
sw zero t3 144
slli t2 s5 2
addi t2 t2 4
sw t2 t3 132
sltu t2 zero s5
slli t2 t2 2
sw t2 t3 128
mv a0 t0
addi a1 t0 4
add a1 a1 t2
call switch
lui t0 4
lw a0 t0 1648
j pairdone
taskerror:
lui a0 2
addi a0 a0 1756
j 0x2170
pairdone:
lui t0 3
sw a0 t0 -1016
j 0x2184

