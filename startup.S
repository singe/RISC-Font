.section .text.start,"ax"
.globl _start
_start:
  li sp, 0x5000
  call shell
  ebreak
