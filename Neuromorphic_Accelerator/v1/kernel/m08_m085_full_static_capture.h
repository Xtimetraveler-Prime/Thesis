/* SPDX-License-Identifier: GPL-2.0-only
 * A completed private snapshot only. No hardware access, no lifecycle
 * transition, no command or release permission. Caller serializes access.
 */
#ifndef M085_FULL_STATIC_CAPTURE_H
#define M085_FULL_STATIC_CAPTURE_H
#include "m08_m085_powered_full.h"
static inline int m085_capture_ready(const struct m085_powered_commission *c,
                                    const unsigned char *snapshot)
{
    return c && snapshot && c->owner.state==M085_P_RETAIN_SUCCESS &&
        c->owner.held==M085_P_ALL && c->owner.ever_exposed==1 && !c->owner.lost &&
        c->adapter.session.state==M085_RETAIN_SUCCESS &&
        c->adapter.session.ever_shared==1 &&
        c->adapter.session.commands==M085_COMMANDS &&
        c->adapter.session.captures==M085_CAPTURES &&
        c->adapter.prepared==1 && c->adapter.ticks==M085_CAPTURES && c->adapter.captured==M085_CAPTURES &&
        c->adapter.output_valid==1 && c->adapter.output==snapshot &&
        c->adapter.output_bytes==M085_COMMISSION_OUTPUT;
}
/* Offset checked before conversion; subtraction clips without overflow. */
static inline size_t m085_capture_copy(const unsigned char *snapshot,
                                       char *buf, unsigned long long offset,
                                       size_t count)
{
    size_t n;
    if(!snapshot || !buf || offset>=M085_COMMISSION_OUTPUT)return 0;
    n=M085_COMMISSION_OUTPUT-(size_t)offset;
    if(count<n)n=count;
    memcpy(buf,snapshot+(size_t)offset,n);
    return n;
}
#endif
