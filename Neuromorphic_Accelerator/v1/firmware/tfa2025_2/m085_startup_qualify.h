/* SPDX-License-Identifier: MIT
 * One-time startup qualification, NOT ARM, publication, drain or
 * lifecycle attestation. Only the EL3 boot phase calls this routine.
 */
#ifndef M085_STARTUP_QUALIFY_H
#define M085_STARTUP_QUALIFY_H
#include "m085_csr_probe.h"
#define M085_STARTUP_GATE UINT32_C(0xa40010e0)
#define M085_STARTUP_QUALIFY_WORD UINT32_C(0x4d085101)
#define M085_STARTUP_GATE_RAW_READY UINT32_C(0x4d090001)
#define M085_STARTUP_GATE_QUALIFIED UINT32_C(0x4d090003)
#define M085_STARTUP_UNQUALIFIED UINT32_C(0x4d080000)
struct m085_startup_ops {
    struct m085_probe_ops probe;
    void (*write_qualifier)(void *,uint32_t,uint32_t);
};
static inline int m085_startup_checks(const struct m085_probe_ops *io,void *ctx)
{
    const struct m085_xmpu_io x={io->read,0,io->barrier};
    return m085_probe_ps(io,ctx) && m085_hp0_policy_matches(&x,ctx,1);
}
static inline int m085_qualify_startup(const struct m085_startup_ops *io,void *ctx)
{
    const struct m085_probe_ops *p=&io->probe;
    uint32_t status,diag,gate;
    if(!m085_startup_checks(p,ctx))return 0;
    p->barrier(ctx);
    status=p->read(ctx,M085_PROBE_STATUS);
    diag=p->read(ctx,M085_PROBE_STARTUP_DIAG);
    gate=p->read(ctx,M085_STARTUP_GATE);
    p->barrier(ctx);
    if(status!=M085_PROBE_CAP || diag!=M085_STARTUP_UNQUALIFIED ||
       gate!=M085_STARTUP_GATE_RAW_READY)return 0;
    /* One fixed write. No retry, no fault clearing, no ARM command. */
    io->write_qualifier(ctx,M085_STARTUP_GATE,M085_STARTUP_QUALIFY_WORD);
    p->barrier(ctx);
    gate=p->read(ctx,M085_STARTUP_GATE);
    p->barrier(ctx);
    return gate==M085_STARTUP_GATE_QUALIFIED && m085_startup_checks(p,ctx);
}
#endif
