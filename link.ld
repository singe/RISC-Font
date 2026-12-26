ENTRY(_start)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.text.start)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  . = 0x1c00;
  .bss (NOLOAD) : { *(.bss .bss.*) *(COMMON) }
  . = 0x2300;
  .session (NOLOAD) : { KEEP(*(.session)) }
  /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) }
  ASSERT(SIZEOF(.text) + SIZEOF(.rodata) < 0x1b80, "guest ROM overflow")
  ASSERT(SIZEOF(.bss) <= 0x700, "guest BSS overflow")
  ASSERT(SIZEOF(.session) <= 0x500, "checkpoint state overflow")
}
