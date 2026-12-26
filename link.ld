ENTRY(_start)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.text.start)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  . = 0x1000;
  .bss (NOLOAD) : { *(.bss .bss.*) *(COMMON) }
  /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) }
  ASSERT(SIZEOF(.text) + SIZEOF(.rodata) < 0x1000, "guest ROM overflow")
  ASSERT(SIZEOF(.bss) < 0x1000, "guest BSS overflow")
}
