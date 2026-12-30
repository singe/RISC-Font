# file_find after its normal prologue: s0 = name, s1 = create.
# Private shell aliases still go through the legacy directory view.
path_find:
lbu t0 s0 0
beq t0 zero path_fail
li t1 9
bltu t0 t1 path_alias
lui t0 36
mv t1 s0
addi t2 t0 129
path_byte:
lbu a0 t1 0
sb a0 t0 0
beq a0 zero path_ready
addi t1 t1 1
addi t0 t0 1
bne t0 t2 path_byte
path_fail:
jalr zero zero 0x6c0
path_alias:
li a0 1
jalr zero zero 0x638
path_ready:
# Read one-based record index, or zero if lookup failed.
lui t0 36
sltu t1 zero s1
add t0 t0 t1
lbu a0 t0 0
beq a0 zero path_fail
addi a0 a0 -1
# Record n starts at 0x10000 + n * 1536.
slli t0 a0 9
slli t1 a0 10
lui s3 16
add s3 s3 t0
add s3 s3 t1
# RS_OPEN returns to 0x1934. Other callers still use inline data.
hi t0 0x1934
lo t0 0x1934
bne ra t0 path_inline
jalr zero zero 0x6c4
path_inline:
j checksize

# Descriptor syscalls already checked permissions, position and lengths.
# Bind the same read/write windows as the shell for each transfer. The
# descriptor holds a stable record pointer, not a pointer into a window.
fd_read:
lui t0 5
sw s4 t0 -1372
lui t0 32
add a1 t0 a1
ret
fd_write:
lui t0 5
sw s4 t0 -1384
lui t0 34
add a0 t0 a1
ret
fd_seek:
# Unsigned(offset + 8192) <= 16384 accepts both inclusive endpoints.
lui t0 2
add a0 s0 t0
lui a1 4
bltu a1 a0 seek_fail
ret
seek_fail:
hi t0 0x1954
lo t0 0x1954
jalr zero t0 0
