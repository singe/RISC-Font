ENTRY(_start)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.text.start)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  . = 0x2c00;
  .session (NOLOAD) : { KEEP(*(.session)) }
  . = 0x3500;
  .catalogue (NOLOAD) : { KEEP(*(.catalogue)) }
  . = 0x4180;
  .bss (NOLOAD) : { *(.bss .bss.*) *(COMMON) }
  . = 0x6000;
  .script : { *(.script) }
  /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) }
  ASSERT(SIZEOF(.text) + SIZEOF(.rodata) < 0x2780, "guest ROM overflow")
  ASSERT(SIZEOF(.script) <= 0x1000, "script ROM overflow")
  ASSERT(SIZEOF(.catalogue) <= 0x80, "catalogue overflow")
  ASSERT(SIZEOF(.bss) <= 0x800, "guest BSS overflow")
  ASSERT(SIZEOF(.session) <= 0x500, "checkpoint state overflow")
}
