# Called by the assembler at the legacy argument dispatch point.
hi t0 disk_stage
lo t0 disk_stage
bne t0 t2 resident_args
# A disk application receives the original argument tail, including spaces.
disk_skip:
lbu t0 a1 0
li t1 32
bne t0 t1 disk_args
addi a1 a1 1
j disk_skip
disk_args:
sw a1 s7 16
bne s5 zero disk_upstream
bne s1 zero disk_input
lui t0 4
sw zero t0 1652
sw zero t0 1656
hi t0 filein
lo t0 filein
j bindread
disk_input:
mv a0 s1
j jobopened
disk_upstream:
hi t0 receive
lo t0 receive
li t1 1
beq s5 t1 bindread
hi t0 readB
lo t0 readB
j bindread
resident_args:
