SECTIONS {
 . = 0;
 .text : { KEEP(*(.text.ENTRYNAME)) *(.text .text.*) }
 /DISCARD/ : { *(.eh_frame*) *(.comment) }
}
