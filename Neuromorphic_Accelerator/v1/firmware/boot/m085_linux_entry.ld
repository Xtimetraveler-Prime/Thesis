ENTRY(m085_linux_entry)
PHDRS { code PT_LOAD FLAGS(5); }
SECTIONS {
    . = 0x08000000;
    .text : { KEEP(*(.text.entry)) } :code
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
    ASSERT(SIZEOF(.text) <= 4096, "BL33 exceeds fixed page")
}
