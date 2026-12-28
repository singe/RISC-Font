# RV32I, operands separated by whitespace. Memory operands use reg base offset.
# Dispatch before the original switch. Unrelated commands pay only a few branches.
lbu a0 s0 0
li t0 'g'
beq a0 t0 checkgrep
li t0 'u'
beq a0 t0 checkuniq
li t0 's'
bne a0 t0 old
lbu t0 s0 1
li t1 'e'
beq t0 t1 checksed
checksort:
lbu t0 s0 1
li t1 'o'
bne t0 t1 old
lbu t0 s0 2
li t1 'r'
bne t0 t1 old
lbu t0 s0 3
li t1 't'
bne t0 t1 old
lbu t0 s0 4
bne t0 zero old
li a1 0
j start
checkuniq:
lbu t0 s0 1
li t1 'n'
bne t0 t1 old
lbu t0 s0 2
li t1 'i'
bne t0 t1 old
lbu t0 s0 3
li t1 'q'
bne t0 t1 old
lbu t0 s0 4
bne t0 zero old
li a1 1
j start
checkgrep:
lbu t0 s0 1
li t1 'r'
bne t0 t1 old
lbu t0 s0 2
li t1 'e'
bne t0 t1 old
lbu t0 s0 3
li t1 'p'
bne t0 t1 old
lbu t0 s0 4
bne t0 zero old
li a1 2
j start
checksed:
lbu t0 s0 1
li t1 'e'
bne t0 t1 old
lbu t0 s0 2
li t1 'd'
bne t0 t1 old
lbu t0 s0 3
bne t0 zero old
li a1 3
j start
old:
j resume
start:
addi sp sp -224
sw s0 sp 160
sw s1 sp 164
sw s2 sp 168
sw s3 sp 172
sw s4 sp 176
sw s5 sp 180
sw s6 sp 184
sw s7 sp 188
sw s8 sp 192
sw s9 sp 196
sw s10 sp 200
sw s11 sp 204
# s0 utility, s1 flags, s2 pattern, s3 replacement, s4 input, s5 end.
# sp+0..127 line descriptors, +128 argument cursor, +132..159 temporaries.
mv s0 a1
lw t0 sp 224
sw t0 sp 128
li s1 0
sw zero sp 136
sw zero sp 140
li s2 0
li s3 0
word:
addi a0 sp 128
call token
lbu t0 a0 0
li t1 '-'
bne t0 t1 operand
lbu t0 a0 1
beq t0 zero operand
bne t0 t1 options
lbu t0 a0 2
bne t0 zero error
addi a0 sp 128
call token
j operand
options:
addi a0 a0 1
lbu t0 a0 0
beq t0 zero word
li t1 1
blt s0 t1 sortopts
beq s0 t1 uniqopts
li t1 2
bne s0 t1 error
li t1 'i'
beq t0 t1 flag1
li t1 'v'
beq t0 t1 flag2
li t1 'c'
beq t0 t1 flag4
li t1 'n'
beq t0 t1 flag8
li t1 'o'
beq t0 t1 flag16
j error
sortopts:
li t1 'r'
beq t0 t1 flag1
li t1 'n'
beq t0 t1 flag2
li t1 'u'
beq t0 t1 flag4
j error
uniqopts:
li t1 'c'
beq t0 t1 flag1
li t1 'd'
beq t0 t1 flag2
j error
flag1:
sb t0 sp 136
j options
flag2:
sb t0 sp 137
j options
flag4:
sb t0 sp 138
j options
flag8:
sb t0 sp 139
j options
flag16:
sb t0 sp 140
j options
operand:
li t1 2
blt s0 t1 source
mv s2 a0
lbu t0 s2 0
beq t0 zero error
beq s0 t1 filename
# sed s/old/new/[g] or /pattern/d
li t1 '/'
beq t0 t1 deletion
li t1 's'
bne t0 t1 error
addi s2 s2 1
lbu t0 s2 0
li t1 '/'
bne t0 t1 error
j parse
deletion:
li s1 2
parse:
addi s2 s2 1
mv t2 s2
call slash
beq t2 s2 error
addi s3 t2 1
bne s1 zero delend
mv t2 s3
call slash
lbu t0 t2 1
beq t0 zero filename
li t1 'g'
bne t0 t1 error
li s1 1
j finalchar
delend:
lbu t0 t2 1
li t1 'd'
bne t0 t1 error
finalchar:
lbu t0 t2 2
bne t0 zero error
j filename
slash:
lbu t0 t2 0
beq t0 zero error
li t1 '/'
beq t0 t1 slashend
addi t2 t2 1
j slash
slashend:
sb zero t2 0
ret
filename:
addi a0 sp 128
call token
source:
lw t0 sp 128
lbu t0 t0 0
bne t0 zero error
lbu t0 a0 0
beq t0 zero stdin
li t1 '-'
bne t0 t1 named
lbu t0 a0 1
beq t0 zero stdin
named:
li a1 0
call find
beq a0 zero error
j input
stdin:
lui t0 4
lw a0 t0 1232
beq a0 zero empty
input:
lw s5 a0 8
addi s4 a0 12
add s5 s5 s4
j dispatch
empty:
li s4 0
li s5 0
dispatch:
li s6 0
li s7 0
li t0 2
blt s0 t0 collect
j scan
# Return the next line end in s8, excluding the LF.
lineend:
mv s8 s4
li t1 10
seek:
bgeu s8 s5 found
lbu t0 s8 0
beq t0 t1 found
addi s8 s8 1
j seek
found:
ret
newline:
li a0 10
j putc
error:
lui t0 6
li t1 'E'
sb t1 t0 -1024
li t1 'R'
sb t1 t0 -1024
sb t1 t0 -1024
li t1 10
sb t1 t0 -1024
li a0 2
j exit
success:
li a0 0
exit:
lw s0 sp 160
lw s1 sp 164
lw s2 sp 168
lw s3 sp 172
lw s4 sp 176
lw s5 sp 180
lw s6 sp 184
lw s7 sp 188
lw s8 sp 192
lw s9 sp 196
lw s10 sp 200
lw s11 sp 204
addi sp sp 224
sw a0 s3 8
j done
# Shared non-overlapping fixed-string scanner. s6 line number, s7 selected
# lines, s9 search position, s10 pending output, s11 matched on this line.
scan:
bgeu s4 s5 scanend
call lineend
addi s6 s6 1
mv s9 s4
mv s10 s4
li s11 0
search:
bgeu s9 s8 finishline
mv t0 s9
mv t1 s2
compare:
lbu t2 t1 0
beq t2 zero hit
bgeu t0 s8 advance
lbu t3 t0 0
li t4 2
bne s0 t4 exact
lbu t4 sp 136
beq t4 zero exact
addi t4 t2 -65
li t5 26
bgeu t4 t5 lower2
addi t2 t2 32
lower2:
addi t4 t3 -65
bgeu t4 t5 exact
addi t3 t3 32
exact:
bne t2 t3 advance
addi t0 t0 1
addi t1 t1 1
j compare
advance:
addi s9 s9 1
j search
hit:
li s11 1
li t1 2
beq s0 t1 grephit
beq s1 t1 next
mv a0 s10
sub a1 s9 s10
mv s9 t0
mv s10 t0
call write
mv a0 s3
call puts
bne s1 zero search
j finishline
grephit:
lbu t1 sp 140
beq t1 zero finishline
lbu t1 sp 137
bne t1 zero finishline
lbu t1 sp 138
bne t1 zero finishline
mv s10 t0
call prefix
mv a0 s9
sub a1 s10 s9
call write
call newline
mv s9 s10
j search
prefix:
lbu t0 sp 139
beq t0 zero noprefix
sw ra sp 132
mv a0 s6
call putu
li a0 58
call putc
lw ra sp 132
noprefix:
ret
finishline:
li t0 2
bne s0 t0 emitline
lbu t0 sp 137
beq t0 zero normal
bne s11 zero next
j selected
normal:
beq s11 zero next
selected:
addi s7 s7 1
lbu t0 sp 140
bne t0 zero next
lbu t0 sp 138
bne t0 zero next
call prefix
mv s10 s4
emitline:
mv a0 s10
sub a1 s8 s10
call write
li t0 2
beq s0 t0 addlf
beq s8 s5 next
addlf:
call newline
next:
addi s4 s8 1
j scan
scanend:
li t0 2
bne s0 t0 success
lbu t0 sp 138
beq t0 zero grepstatus
mv a0 s7
call putu
call newline
grepstatus:
bne s7 zero success
li a0 1
j exit

# Up to 16 pairs of pointers. Insertion sort moves descriptors, never input.
collect:
bgeu s4 s5 output
li t0 16
bgeu s6 t0 error
call lineend
slli s9 s6 3
add s9 s9 sp
bne s0 zero insert
shift:
beq s9 sp insert
lw a0 s9 -8
lw a1 s9 -4
mv a2 s4
mv a3 s8
call order
lbu t0 sp 136
beq t0 zero forward
sub a0 zero a0
forward:
bge zero a0 insert
lw t0 s9 -8
lw t1 s9 -4
sw t0 s9 0
sw t1 s9 4
addi s9 s9 -8
j shift
insert:
sw s4 s9 0
sw s8 s9 4
addi s6 s6 1
addi s4 s8 1
j collect
output:
mv s9 sp
slli s6 s6 3
add s6 s6 sp
group:
bgeu s9 s6 success
lw s4 s9 0
lw s8 s9 4
addi s9 s9 8
li s7 1
bne s0 zero duplicates
lbu t0 sp 138
beq t0 zero printrow
duplicates:
bgeu s9 s6 printrow
mv a0 s4
mv a1 s8
lw a2 s9 0
lw a3 s9 4
call order
bne a0 zero printrow
addi s9 s9 8
addi s7 s7 1
j duplicates
printrow:
beq s0 zero row
lbu t0 sp 137
beq t0 zero count
li t0 1
beq s7 t0 group
count:
lbu t0 sp 136
beq t0 zero row
# GNU uniq prints a seven-column decimal field plus a separator.
# Buffer all eight bytes for a single aligned write.
li t0 32
sb t0 sp 144
sb t0 sp 145
sb t0 sp 146
sb t0 sp 147
lw t1 sp 144
sw t1 sp 148
addi t1 s7 48
li t2 10
blt s7 t2 single
li t0 49
sb t0 sp 149
addi t1 t1 -10
single:
sb t1 sp 150
addi a0 sp 144
li a1 8
call write
row:
mv a0 s4
sub a1 s8 s4
call write
call newline
j group
order:
bne s0 zero lexical
lbu t0 sp 137
bne t0 zero numeric
lexical:
beq a0 a1 leftend
beq a2 a3 greater
lbu t0 a0 0
lbu t1 a2 0
bne t0 t1 diff
addi a0 a0 1
addi a2 a2 1
j lexical
diff:
sub a0 t0 t1
ret
greater:
li a0 1
ret
leftend:
sub a0 a2 a3
ret
# Signed integer prefix, leading horizontal whitespace, then at most
# nine digits. Equal numeric keys fall back to bytes unless -u is set.
numeric:
mv a4 ra
mv a5 a0
call integer
mv a6 t0
mv a0 a2
mv a7 a1
mv a1 a3
call integer
mv a1 a7
mv a0 a5
mv ra a4
bne a6 t0 numberdiff
lbu t1 sp 138
beq t1 zero lexical
numberdiff:
sub a0 a6 t0
ret
integer:
li t0 0
li t3 0
li t4 9
skip:
beq a0 a1 intdone
lbu t1 a0 0
li t2 32
beq t1 t2 whitespace
li t2 9
bne t1 t2 sign
whitespace:
addi a0 a0 1
j skip
sign:
li t2 45
bne t1 t2 digit
li t3 1
addi a0 a0 1
digit:
beq a0 a1 intdone
lbu t1 a0 0
addi t1 t1 -48
li t2 10
bgeu t1 t2 intdone
beq t4 zero error
addi t4 t4 -1
slli t2 t0 3
add t2 t2 t0
add t2 t2 t0
add t0 t2 t1
addi a0 a0 1
j digit
intdone:
beq t3 zero positive
sub t0 zero t0
positive:
ret
# File destinations have a larger capacity than transient pipe buffers.
textcap:
lui t0 16
bgeu a1 t0 textplain
lw t0 a1 0
li t1 1
beq t0 t1 wcstring
li t1 3
beq t0 t1 bptext
textplain:
li a4 127
lui t0 16
bltu a1 t0 textready
li a4 1523
textready:
j 0x584
charcap:
lui t0 16
bgeu a1 t0 charplain
lw t0 a1 0
li t1 1
beq t0 t1 wcchar
li t1 3
beq t0 t1 bpchar
charplain:
li a3 127
lui t0 16
bltu a1 t0 charready
li a3 1523
charready:
j 0x5ec
streamcap:
lui t0 16
bgeu s1 t0 streamplain
lw t1 s1 0
li t2 1
beq t1 t2 wcspan
li t2 3
beq t1 t2 bpspan
# A single large cat write can lend the backing record to a reader.
li t2 2
bne t1 t2 streamplain
li t2 128
bgeu t2 s0 streamplain
addi t2 a1 -12
bltu t2 t0 streamplain
lui t0 28
bgeu t2 t0 streamplain
lw t0 t2 8
bne t0 s0 streamplain
sw t2 s1 4
j 0x1b00
streamplain:
li a3 128
lui t0 16
bltu s1 t0 streamready
li a3 1524
streamready:
j 0x1aa4
# A file-backed stdout span can be sent as a block. Other sources
# continue through the stock byte UART.
transmit:
lui a0 6
lui t0 16
bltu a1 t0 byteuart
lui t0 28
bgeu a1 t0 byteuart
sw a1 a0 -1004
sw s0 a0 -1000
j 0x1b00
byteuart:
j 0x1ac0
# source has a 129-byte local array even on the enlarged volume.
scriptcap:
li t0 128
bltu t0 a1 badscript
addi a0 a0 12
j 0x6d18
badscript:
j 0x6cd4

# The pinned dispatch() has already validated stage syntax. s8 points to
# the current 32-byte stage, a0 is its output. Pipes use two unused name
# words for type and borrowed record. File objects keep their own names.
planpipe:
bgeu s0 s2 planned
sw zero a0 0
sw zero a0 4
lw t0 s8 32
lbu t1 t0 0
li t2 'w'
bne t1 t2 canlend
lbu t1 t0 1
li t2 'c'
bne t1 t2 planned
lbu t1 t0 2
bne t1 zero planned
# wc consumes writes immediately. Keep only lines/words/bytes/in-word.
li t1 1
sw t1 a0 0
sw zero a0 12
sw zero a0 16
sw zero a0 20
sw zero a0 24
j planned
canlend:
# A bare terminal cat can be called repeatedly on complete 128-byte
# blocks. Only the last consumer owns the display. A file redirection
# must stay on the normal path to preserve open and truncation order.
addi t2 s0 1
bne t2 s2 tryloan
lbu t2 s8 44
bne t2 zero tryloan
li t2 'c'
bne t1 t2 tryloan
lbu t2 t0 1
li t3 'a'
bne t2 t3 tryloan
lbu t2 t0 2
li t3 't'
bne t2 t3 tryloan
lbu t2 t0 3
bne t2 zero tryloan
li t1 3
sw t1 a0 0
j planned
tryloan:
# No truncation or mutation while a borrowed file is in use.
lbu t2 s8 44
bne t2 zero planned
lw t3 s8 0
lbu t2 t3 0
li t4 'c'
bne t2 t4 planned
lbu t2 t3 1
li t4 'a'
bne t2 t4 planned
lbu t2 t3 2
li t4 't'
bne t2 t4 planned
lbu t2 t3 3
beq t2 zero readers
li t4 32
bne t2 t4 planned
readers:
readergrep:
lbu t2 t0 0
li t3 'g'
bne t2 t3 aftergrep
lbu t2 t0 1
li t3 'r'
bne t2 t3 aftergrep
lbu t2 t0 2
li t3 'e'
bne t2 t3 aftergrep
lbu t2 t0 3
li t3 'p'
bne t2 t3 aftergrep
lbu t2 t0 4
beq t2 zero lend
li t3 32
beq t2 t3 lend
aftergrep:
readersed:
lbu t2 t0 0
li t3 's'
bne t2 t3 aftersed
lbu t2 t0 1
li t3 'e'
bne t2 t3 aftersed
lbu t2 t0 2
li t3 'd'
bne t2 t3 aftersed
lbu t2 t0 3
beq t2 zero lend
li t3 32
beq t2 t3 lend
aftersed:
readersort:
lbu t2 t0 0
li t3 's'
bne t2 t3 aftersort
lbu t2 t0 1
li t3 'o'
bne t2 t3 aftersort
lbu t2 t0 2
li t3 'r'
bne t2 t3 aftersort
lbu t2 t0 3
li t3 't'
bne t2 t3 aftersort
lbu t2 t0 4
beq t2 zero lend
li t3 32
beq t2 t3 lend
aftersort:
readeruniq:
lbu t2 t0 0
li t3 'u'
bne t2 t3 afteruniq
lbu t2 t0 1
li t3 'n'
bne t2 t3 afteruniq
lbu t2 t0 2
li t3 'i'
bne t2 t3 afteruniq
lbu t2 t0 3
li t3 'q'
bne t2 t3 afteruniq
lbu t2 t0 4
beq t2 zero lend
li t3 32
beq t2 t3 lend
afteruniq:
readerhead:
lbu t2 t0 0
li t3 'h'
bne t2 t3 afterhead
lbu t2 t0 1
li t3 'e'
bne t2 t3 afterhead
lbu t2 t0 2
li t3 'a'
bne t2 t3 afterhead
lbu t2 t0 3
li t3 'd'
bne t2 t3 afterhead
lbu t2 t0 4
beq t2 zero lend
li t3 32
beq t2 t3 lend
afterhead:
readercat:
lbu t2 t0 0
li t3 'c'
bne t2 t3 aftercat
lbu t2 t0 1
li t3 'a'
bne t2 t3 aftercat
lbu t2 t0 2
li t3 't'
bne t2 t3 aftercat
lbu t2 t0 3
beq t2 zero lend
li t3 32
beq t2 t3 lend
aftercat:
j planned
lend:
li t1 2
sw t1 a0 0
planned:
j 0x2104

# At entry stdout is already installed. A non-initial stage always
# has one of the two pipe records as stdin. A normal command at 0x2114
# uses the original ROM call and stage status handling.
runstage:
mv a0 a1
beq s4 zero ordinary
lw t0 s6 1232
lw t1 t0 0
sw zero t0 0
li t2 1
beq t1 t2 wcfinish
li t2 3
beq t1 t2 ordinary
lw t1 t0 4
sw zero t0 4
beq t1 zero ordinary
sw t1 s6 1232
ordinary:
j 0x2114
wcfinish:
# Preserve the pipe pointer across calls using dispatch's spill space.
sw t0 sp 0
lw a0 t0 12
call putu
li a0 32
call putc
lw t0 sp 0
lw a0 t0 16
call putu
li a0 32
call putc
lw t0 sp 0
lw a0 t0 20
call putu
li a0 10
call putc
lui t0 3
sw zero t0 -1016
j 0x211c

# All three guest stdout paths converge here. A word can cross calls,
# spans, and instruction slices. a7 selects the stream_write epilogue.
wcspan:
mv a0 a1
mv a1 s1
add a6 a0 s0
li a7 1
j wcstart
wcchar:
sb a0 a1 28
addi a0 a1 28
addi a6 a0 1
li a7 0
j wcstart
wcstring:
mv a6 a0
li a7 0
wcend:
lbu t0 a6 0
beq t0 zero wcstart
addi a6 a6 1
j wcend
wcstart:
lw a2 a1 12
lw a3 a1 16
lw a4 a1 20
lw a5 a1 24
sub t0 a6 a0
add a4 a4 t0
li t1 32
li t2 10
li t3 9
li t4 13
wcbyte:
beq a0 a6 wcstore
lbu t0 a0 0
addi a0 a0 1
bltu t1 t0 wcword
beq t0 t1 wcspace
beq t0 t2 wcline
beq t0 t3 wcspace
beq t0 t4 wcspace
wcword:
bne a5 zero wcbyte
addi a3 a3 1
li a5 1
j wcbyte
wcline:
addi a2 a2 1
wcspace:
li a5 0
j wcbyte
wcstore:
sw a2 a1 12
sw a3 a1 16
sw a4 a1 20
sw a5 a1 24
bne a7 zero wcwritten
ret
wcwritten:
j 0x1b00

# Type 3 pipe. No filter-specific knowledge on the producer side.
# Save the producer's continuation on the guest stack. Span writes
# can cross any number of block boundaries, including mid-line.
bpchar:
addi sp sp -16
sb a0 sp 0
mv a0 sp
li a2 1
sw ra sp 12
call bpwrite
lw ra sp 12
addi sp sp 16
ret
bptext:
mv t0 a0
bpstrlen:
lbu t1 t0 0
beq t1 zero bplen
addi t0 t0 1
j bpstrlen
bplen:
sub a2 t0 a0
j bpwrite
bpspan:
mv a0 a1
mv a1 s1
mv a2 s0
call bpwrite
j 0x1b00

# a0 source, a1 pipe, a2 remaining. Dispatch cat on full blocks, then
# return to the exact byte where the producer blocked. The ordinary
# final stage consumes the tail, including an empty tail at exact EOF.
near_find:
j find
near_putc:
j putc
bpwrite:
addi sp sp -32
sw ra sp 28
sw s0 sp 24
sw s1 sp 20
sw s2 sp 16
mv s0 a0
mv s1 a1
add s2 a0 a2
sw zero sp 0
bpnext:
lw t0 s1 8
addi t1 s1 12
add t1 t1 t0
addi t2 s1 140
bpcopy:
beq s0 s2 bptail
lbu t3 s0 0
sb t3 t1 0
addi s0 s0 1
addi t1 t1 1
bne t1 t2 bpcopy
li t0 128
sw t0 s1 8
# Temporarily install the filled pipe as stdin, route stdout to the
# UART and invoke the ROM's actual filter('c',"") on this block.
lui t0 4
lw t1 t0 1232
sw t1 sp 4
sw s1 t0 1232
sw zero t0 1216
li a0 'c'
mv a1 sp
call 0x1b18
lui t0 4
lw t1 sp 4
sw t1 t0 1232
sw s1 t0 1216
sw zero s1 8
lw t1 s1 4
addi t1 t1 1
sw t1 s1 4
j bpnext
bptail:
sub t1 t1 s1
addi t1 t1 -12
sw t1 s1 8
lw s2 sp 16
lw s1 sp 20
lw s0 sp 24
lw ra sp 28
addi sp sp 32
ret

# Larger files belong to the block interface. Never expose a truncated
# prefix as an ordinary file or let a guest stage write beyond its window.
checksize:
lw t0 s3 8
li t1 1524
bltu t1 t0 oversized
j 0x6c4
oversized:
lui t0 5
lw t1 t0 -1368
beq t1 zero rejectsize
j 0x6c4
rejectsize:
j 0x6c0
