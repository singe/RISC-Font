ENTRY(_start)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.text.start)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  . = 0x2300;
  .session (NOLOAD) : { KEEP(*(.session)) }
  . = 0x2c00;
  .bss (NOLOAD) : { *(.bss .bss.*) *(COMMON) }
  /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) }
  ASSERT(SIZEOF(.text) + SIZEOF(.rodata) < 0x2280, "guest ROM overflow")
  ASSERT(SIZEOF(.bss) <= 0x800, "guest BSS overflow")
  ASSERT(SIZEOF(.session) <= 0x500, "checkpoint state overflow")
}
