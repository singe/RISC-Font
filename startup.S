.section .text.start,"ax"
.globl _start
_start:
  li sp, 0x3800
  call shell
  ebreak
