/* SPDX-License-Identifier: MIT
 * Included only by the explicit startup qualification build of the
 * deny-only probe service, after probe_read and probe_barrier.
 */
#ifndef M085_STARTUP_QUALIFY_PLATFORM_H
#define M085_STARTUP_QUALIFY_PLATFORM_H
#include "m085_startup_qualify.h"
static void write_startup_qualifier(void *p,uint32_t a,uint32_t v)
{
    (void)p;
    if(a!=M085_STARTUP_GATE || v!=M085_STARTUP_QUALIFY_WORD)panic();
    NOTICE("M085_STARTUP_QUALIFY WRITE %08x %08x\n",a,v);
    mmio_write_32(M085_STARTUP_GATE,M085_STARTUP_QUALIFY_WORD);
}
static const struct m085_startup_ops startup_ops={
    {probe_read,probe_barrier},write_startup_qualifier
};
static void qualify_once(void)
{
    NOTICE("M085_STARTUP_QUALIFY BEGIN; ARM disabled\n");
    if(!m085_qualify_startup(&startup_ops,0)){
        ERROR("M085_STARTUP_QUALIFY FAILED; ARM disabled\n");
        panic();
    }
    NOTICE("M085_STARTUP_QUALIFY PASS; ARM disabled\n");
}
#endif
