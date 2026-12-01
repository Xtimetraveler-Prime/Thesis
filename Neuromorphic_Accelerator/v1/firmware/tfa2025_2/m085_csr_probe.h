/* SPDX-License-Identifier: MIT
 * Read-only physical diagnostic. No claim, ARM, register writes or lifecycle
 * attestation. A real status read tests the APU MID/protection hypothesis.
 */
#ifndef M085_CSR_PROBE_H
#define M085_CSR_PROBE_H
#include <stdint.h>
#include "m085_ps_route_readback.h"
#include "m085_hp0_xmpu.h"
#define M085_PROBE_STATUS UINT32_C(0xa4001010)
#define M085_PROBE_CAP UINT32_C(0x40)
#define M085_PROBE_STARTUP_DIAG UINT32_C(0xa40010f0)
#define M085_PROBE_STARTUP_READY UINT32_C(0x4d08c000)
struct m085_probe_ops {
    uint32_t (*read)(void *,uint32_t);
    void (*barrier)(void *);
};
static inline int m085_probe_ps(const struct m085_probe_ops *io,void *ctx)
{
    unsigned i;
    for(i=0;i<M085_PS_ROUTE_COUNT;i++){
        const struct m085_ps_check *c=&m085_ps_route_checks[i];
        if((io->read(ctx,c->address)&c->mask)!=c->expected)return 0;
    }
    return io->read(ctx,0xffd80048U)==0 &&
           (io->read(ctx,0xffca3010U)&8U)!=0;
}
static inline int m085_probe_sample(const struct m085_probe_ops *io,void *ctx,uint32_t *status)
{
    const struct m085_xmpu_io x={io->read,0,io->barrier};
    if(!m085_probe_ps(io,ctx) || !m085_hp0_policy_matches(&x,ctx,1))return 0;
    io->barrier(ctx);
    *status=io->read(ctx,M085_PROBE_STATUS);
    /* The physical read callback logs both words. Read the immutable
     * first cause even when status is 0x46. Never clear or authorize. */
    uint32_t startup=io->read(ctx,M085_PROBE_STARTUP_DIAG);
    io->barrier(ctx);
    return *status==M085_PROBE_CAP && startup==M085_PROBE_STARTUP_READY &&
           m085_probe_ps(io,ctx) &&
           m085_hp0_policy_matches(&x,ctx,1);
}
#endif
