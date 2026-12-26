target triple = "riscv32-unknown-elf"
define void @entry() nounwind {
entry:
  %x = load volatile i8, ptr inttoptr (i32 512 to ptr), align 1
  %y = load volatile i8, ptr inttoptr (i32 513 to ptr), align 1
  %s = add i8 %x, %y
  %digit = add i8 %s, -48
  store volatile i8 %digit, ptr inttoptr (i32 768 to ptr), align 1
  call void asm sideeffect "ebreak", ""()
  unreachable
}
