/* SPDX-License-Identifier: MIT
 * First bounded DDR commissioning session, source only. A distinct cold
 * session from full inference; STOP does not permit reuse or release.
 */
#ifndef M08_M085_COMMISSION_SESSION_H
#define M08_M085_COMMISSION_SESSION_H
#include "m08_m085_inference_session.h"
#define M085_COMMISSION_COMMANDS 6U
#define M085_COMMISSION_CAPTURES 2U
static inline int m085_commission_once(struct m085_session *s,
    const struct m085_session_ops *o, void *ctx, m085_u64 handle,
    m085_u64 bytes, m085_u64 generation)
{
    m085_u32 v;
    if (!s || s->state != M085_NEW || s->ever_shared || s->commands || s->captures)
        return -1;
    s->state=M085_PREPARING;
    if (!o || !o->read || !o->write || !o->prepare || !o->set_tick ||
        !o->capture || !o->pause || generation!=1 ||
        !m085_pool_bus_valid(M085_OBSERVED_BUS,handle,bytes,generation))
        return m085_fail(s);
    if (o->read(ctx,0,&v) || v!=M085_CAP ||
        o->read(ctx,4,&v) || v!=M085_ABI ||
        o->read(ctx,8,&v) || v!=0x40U ||
        o->read(ctx,12,&v) || v!=0x0eU ||
        o->read(ctx,0x34,&v) || v!=0 ||
        o->read(ctx,0x30,&v) || v!=0 || o->prepare(ctx))
        return m085_fail(s);
    s->ever_shared=1;
    s->state=M085_EXPOSED;
    if (o->write(ctx,0x10,(m085_u32)handle) ||
        o->write(ctx,0x14,(m085_u32)(handle>>32)) ||
        o->write(ctx,0x18,(m085_u32)bytes) ||
        o->write(ctx,0x1c,(m085_u32)generation) ||
        o->write(ctx,0x20,1) || m085_wait_grant(o,ctx) ||
        m085_triplet(s,o,ctx,6,0) || m085_triplet(s,o,ctx,0,0) ||
        s->commands!=M085_COMMISSION_COMMANDS ||
        s->captures!=M085_COMMISSION_CAPTURES || o->write(ctx,0x20,2))
        return m085_fail(s);
    s->state=M085_RETAIN_SUCCESS;
    return 0;
}
#endif
