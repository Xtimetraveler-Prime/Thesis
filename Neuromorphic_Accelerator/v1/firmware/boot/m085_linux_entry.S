/* Offline BL33 candidate. No MMIO, SMC, firmware loading or recovery. */
#ifndef M085_KERNEL_ENTRY
#error M085_KERNEL_ENTRY must come from reviewed Image header
#endif
.section .text.entry,"ax",%progbits
.global m085_linux_entry
.type m085_linux_entry,%function
m085_linux_entry:
    msr daifset, #0xf
    mrs x9, CurrentEL
    cmp x9, #8
    b.ne .Lstop
    mrs x9, mpidr_el1
    and x10, x9, #0xffffff
    ubfx x9, x9, #32, #8
    orr x10, x10, x9
    cbnz x10, .Lstop
    mrs x9, sctlr_el2
    tbnz x9, #0, .Lstop
    tbnz x9, #2, .Lstop
    tbnz x9, #25, .Lstop
    ldr x0, =0x06000000
    ldr w9, [x0]
    ldr w10, =0xedfe0dd0
    cmp w9, w10
    b.ne .Lstop
    ldr x16, =M085_KERNEL_ENTRY
    ldr w9, [x16, #56]
    ldr w10, =0x644d5241
    cmp w9, w10
    b.ne .Lstop
    /* Loader must have cleaned all loaded ranges to PoC already. */
    dsb sy
    ic iallu
    dsb sy
    isb
    mov x1, xzr
    mov x2, xzr
    mov x3, xzr
    br x16
.Lstop:
    /* No WFI, reset or retry on invalid entry state. */
    b .Lstop
.size m085_linux_entry, .-m085_linux_entry
