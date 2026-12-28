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
# Multi-stage redirects with only classic names also need bounded
# callbacks. Keep option-bearing classic commands on their old path.
mv a5 s2
lookjob:
lw a0 a3 0
call resolve
beq t2 zero fallback
beq a2 zero usejobs
lookspace:
lbu t0 a1 0
li t1 32
bne t0 t1 lookoption
addi a1 a1 1
j lookspace
lookoption:
li t1 45
bne t0 t1 looklast
li a5 0
looklast:
bne a4 zero looknext
beq a5 zero fallback
lbu t0 a3 12
bne t0 zero usejobs
j fallback
looknext:
addi a3 a3 32
addi a4 a4 -1
j lookjob
usejobs:
# 4aa4 source header, 4aa8 lookup permission, 4aac stream cap.
lui t0 5
li t1 1524
sw t1 t0 -1364
sw zero t0 -1372
# Initial saved s6 for each task holds its bank number until first entry.
lui t0 4
sw zero t0 2012
lui t0 5
sw zero t0 -1828
sw zero t0 -1572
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

sw s7 s8 0
hi t0 startjob
lo t0 startjob
sw t0 s7 0
beq a6 zero staticentry
sw t2 s7 28
# 5120 virtual bytes per stage at c000, d400 and e800.
lui t2 12
slli t0 s5 12
add t2 t2 t0
slli t0 s5 10
add t2 t2 t0
staticentry:
sw t2 s7 4
# Both stream callbacks are common to all tasks. Two additional arguments
# carry a literal (if present) and the slot-specific scratch pointer.
lui t0 12
slli t1 s5 11
add t0 t0 t1
sw t0 s7 20
sw zero s7 16
# A C program gets a NULL-terminated vector of at most 62 arguments
# in the last 256 bytes of its slot. Only an initial task without <
# consumes a final filename. No utility-specific syntax in the scheduler.
beq a6 zero legacyargs
# Keep the source/filter mode across token() in the unused initial s5 slot.
sw a6 s7 24
addi s9 t0 1792
sw s9 s7 16
mv s10 s9
sw a1 sp 0
argnext:
mv a0 sp
call token
lbu t1 a0 0
beq t1 zero argdone
sub t1 s10 s9
li t0 252
bgeu t1 t0 taskerror
sw a0 s10 0
addi s10 s10 4
j argnext
argdone:
sw zero s10 0
lw a1 sp 0
lw t0 s7 24
li t1 2
bne t0 t1 normalfile
# Operand-only sources have no stdin file. All tokens belong to argv.
bne s5 zero taskerror
bne s1 zero taskerror
lui t0 4
sw zero t0 1652
sw zero t0 1656
hi t0 filein
lo t0 filein
j bindread
normalfile:
bne s5 zero upstream
bne s1 zero noargument
beq s10 s9 taskerror
lw a0 s10 -4
sw zero s10 -4
li a1 0
call input_find
beq a0 zero taskerror
j jobopened
legacyargs:
hi t0 streamgrep
lo t0 streamgrep
bne t0 t2 moreargs
sw a1 sp 0
mv a0 sp
call token
lbu t0 a0 0
beq t0 zero taskerror
li t1 45
beq t0 t1 taskerror
sw a0 s7 16
lw a1 sp 0
j noargument
moreargs:
hi t0 translate
lo t0 translate
bne t0 t2 lineargs
sw a1 sp 0
mv a0 sp
call token
lbu t0 a0 0
beq t0 zero taskerror
lbu t1 a0 1
bne t1 zero taskerror
sw t0 s7 16
mv a0 sp
call token
lbu t0 a0 0
beq t0 zero taskerror
lbu t1 a0 1
bne t1 zero taskerror
sb t0 s7 17
lw a1 sp 0
j noargument
lineargs:
hi t0 takehead
lo t0 takehead
beq t0 t2 linecount
hi t0 taketail
lo t0 taketail
bne t0 t2 noargument
linecount:
li t0 10
sw t0 s7 16
countskip:
lbu t1 a1 0
li t0 32
bne t0 t1 countflag
addi a1 a1 1
j countskip
countflag:
li t0 45
bne t0 t1 noargument
lbu t1 a1 1
li t0 110
bne t0 t1 taskerror
lbu t1 a1 2
li t0 32
bne t0 t1 taskerror
addi a1 a1 3
sw a1 sp 0
mv a0 sp
call token
lbu t1 a0 0
beq t1 zero taskerror
li t0 0
li t2 10
li t3 128
countdigit:
addi t1 t1 -48
bgeu t1 t2 taskerror
slli t4 t0 3
slli t0 t0 1
add t0 t0 t4
add t0 t0 t1
bltu t3 t0 taskerror
addi a0 a0 1
lbu t1 a0 0
bne t1 zero countdigit
sw t0 s7 16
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
call input_find
beq a0 zero taskerror
j jobopened
input_find:
lui t0 5
li t1 1
sw t1 t0 -1368
j near_find
jobopened:
lui t0 5
sw zero t0 -1368
sw a0 t0 -1372
lw t1 a0 8
li t2 1524
bgeu t2 t1 smallinput
lui t2 2
sw t2 t0 -1364
lui a0 32
j sourcebound
smallinput:
addi a0 a0 12
sourcebound:
lui t0 4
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
# Refuse whole-file consumers before opening a destination. Only stages
# with streaming implementations may receive the extended input window.
lui t0 5
lw t1 t0 -1364
li t2 1524
beq t1 t2 validated
lui t0 4
addi t0 t0 1984
validate_stage:
lw t1 t0 4
hi t2 pump
lo t2 pump
beq t1 t2 safe_stage
hi t2 lower
lo t2 lower
beq t1 t2 safe_stage
hi t2 upper
lo t2 upper
beq t1 t2 safe_stage
hi t2 streamgrep
lo t2 streamgrep
beq t1 t2 safe_stage
hi t2 streamwc
lo t2 streamwc
beq t1 t2 safe_stage
hi t2 tally
lo t2 tally
beq t1 t2 safe_stage
j taskerror
safe_stage:
beq t0 s7 validated
addi t0 t0 256
j validate_stage
validated:
# Reserve 0x4a98..0x4aa3 after the run queue. Open only after every
# stage has validated its operands. Reject aliases before truncation.
lui t0 5
sw zero t0 -1380
lbu t1 s6 12
beq t1 zero readyjob
addi a0 s6 12
li a1 1
# A wide producer may reopen an existing wide target. Keep the legacy
# size guard for small jobs and clear lookup permission on both paths.
lui t0 5
lw t1 t0 -1364
li t2 1524
beq t1 t2 narrowdest
call input_find
lui t0 5
sw zero t0 -1368
j destfound
narrowdest:
call near_find
destfound:
beq a0 zero badfile
lui t0 5
lw t1 t0 -1372
beq a0 t1 badfile
sw a0 t0 -1384
lw t1 s6 20
bne t1 zero keepfile
sw zero a0 8
keepfile:
lw t1 a0 8
sw t1 t0 -1376
hi t1 fileout
lo t1 fileout
sw t1 s7 12
readyjob:
lui t0 4
addi t0 t0 1600
sw s5 t0 16
sw zero t0 20
sw zero t0 24
sw zero t0 28
sw zero t0 36
sw zero t0 40
sw zero t0 44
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
sw zero t3 44
sw zero t3 136
sw zero t3 140
sw zero t3 144
slli t2 s5 2
addi t2 t2 4
sw t2 t3 132
sltu t2 zero s5
slli t2 t2 2
sw t2 t3 128
# Suspend once after binding, before any of the stages can execute.
lui t1 4
lw t5 t1 2012
lui t1 5
lw t4 t1 -1828
add t5 t5 t4
lw t4 t1 -1572
add t5 t5 t4
beq t5 zero mapped
bankgate:
pagebreak
mapped:
mv a0 t0
addi a1 t0 4
add a1 a1 t2
call switch
lui t0 5
lw t1 t0 -1380
beq t1 zero sinkok
# Discard a partial append on overflow. An overwrite stays truncated.
lw t1 t0 -1384
lw t2 t0 -1376
sw t2 t1 8
lui a0 2
addi a0 a0 1837
j 0x2170
badfile:
lui a0 2
addi a0 a0 1750
j 0x2170
sinkok:
# Buffered consumers have room for one file. Report rejected expansion.
lw t2 t0 -1364
lw t1 t0 -1492
bltu t2 t1 taskerror
lui t0 4
lw t1 t0 1644
bltu t2 t1 taskerror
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


# The sink consumes every write, even on overflow, so producers finish.
fileout:
lui t0 5
lw t1 t0 -1384
lw t2 t1 8
add t3 t2 a1
lw t4 t0 -1364
bltu t4 t3 sinkfull
sw t3 t1 8
mv a2 a1
mv a1 a0
lui a0 34
add a0 a0 t2
addi sp sp -16
sw ra sp 0
sw a2 sp 4
call copybatch
lw a0 sp 4
lw ra sp 0
addi sp sp 16
ret
sinkfull:
li t1 1
sw t1 t0 -1380
mv a0 a1
ret
