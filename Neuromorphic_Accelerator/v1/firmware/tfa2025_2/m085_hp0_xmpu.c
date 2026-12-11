/* SPDX-License-Identifier: MIT
 * Actual EL3 MMIO binding for the narrow HP0 XMPU candidate.
 * No accelerator aperture access, SMC export, or global lifecycle claim.
 */
#include <stdint.h>
#include <arch_helpers.h>
#include <common/debug.h>
#include <lib/mmio.h>
#include "m085_hp0_xmpu.h"
static uint32_t read_reg(void *ctx,uint32_t a)
{
    (void)ctx;
    return mmio_read_32(a);
}
static void write_reg(void *ctx,uint32_t a,uint32_t v)
{
    (void)ctx;
    mmio_write_32(a,v);
}
static void sync_reg(void *ctx)
{
    (void)ctx;
    dsbsy();
}
int m085_hp0_boot_lock(void)
{
    const struct m085_xmpu_io io={read_reg,write_reg,sync_reg};
    int ok=m085_hp0_install(&io,0);
    NOTICE("M085 HP0 XMPU3 ctrl=%08x poison=%08x lock=%08x isr=%08x\n",
           read_reg(0,M085_HP0_BASE+M085_XMPU_CTRL),
           read_reg(0,M085_HP0_BASE+M085_XMPU_POISON),
           read_reg(0,M085_HP0_BASE+M085_XMPU_LOCK),
           read_reg(0,M085_HP0_BASE+M085_XMPU_ISR));
    return ok;
}
