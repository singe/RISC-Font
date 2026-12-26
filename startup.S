.section .text.start,"ax"
.globl _start
_start:
  lui sp, 3
  call shell
  ebreak
