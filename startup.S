.section .text.start,"ax"
.globl _start
_start:
  li sp, 0x3c00
  call shell
  ebreak
