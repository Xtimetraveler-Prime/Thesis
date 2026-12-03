/* SPDX-License-Identifier: MIT
 * Source-only TF-A adapter. Include ONLY in a separately reviewed Test3
 * profile after the private lifecycle functions below are implemented.
 * Deliberately not included in the accepted deny-only service. No stub
 * success path, no runtime flag and no generic write-address interface.
 */
#ifndef M085_BOUNDED_PROVIDER_PLATFORM_H
#define M085_BOUNDED_PROVIDER_PLATFORM_H
#include <arch_helpers.h>
#include <lib/mmio.h>
#include "m085_bounded_provider.h"

/* Implement in the reviewed secure boot/platform unit, not by returning
 * true from a diagnostic read or trusting nonsecure input. */
static int m085_platform_acquire_lifetime(void *);
static int m085_platform_lifetime_live(void *);

static uint32_t m085_provider_read_mmio(void *ctx,uint32_t address)
{
    (void)ctx;
    return mmio_read_32(address);
}
static void m085_provider_dsb(void *ctx)
{
    (void)ctx;
    dsbsy();
}
static int m085_provider_write_mmio(void *ctx,uint32_t word)
{
    (void)ctx;
    if(word!=1 && word!=2)return -1;
    dsbsy();
    mmio_write_32(M085_PROVIDER_COMMAND,word);
    dsbsy();
    /* Completion is checked by provider readback; exceptions/hangs cannot
     * be recovered here and must terminate/quarantine the powered run. */
    return 0;
}
static const struct m085_provider_platform m085_bounded_platform_ops={
    m085_platform_acquire_lifetime,m085_platform_lifetime_live,
    {m085_provider_read_mmio,m085_provider_dsb},m085_provider_write_mmio
};
#endif
