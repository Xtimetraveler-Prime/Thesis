/* SPDX-License-Identifier: MIT
 * Test3 source candidate, NOT linked into the accepted deny-only BL31.
 * One private instance, initialized only on independently reviewed cold
 * boot; serialized by the EL3 service lock. No SMC argument selects any
 * of these callbacks. A permanent platform lifecycle gate is mandatory.
 * Readbacks are continuity checks, not that gate or a proof of AFI drain.
 */
#ifndef M085_BOUNDED_PROVIDER_H
#define M085_BOUNDED_PROVIDER_H
#include "m08_m085_fw_service.h"
#include "m085_csr_probe.h"
#include "m085_startup_qualify.h"

#define M085_PROVIDER_COMMAND UINT32_C(0xa4001000)
struct m085_provider_platform {
    /* Independent internal lifecycle acquisition: 0 permanent acquisition,
     * 1 definitely unavailable, other uncertain. live returns exactly 1.
     * Must bind cold boot, fixed reviewed image/owner/route and exclude
     * destructive mutation paths for the powered lifetime. Never supplied
     * by an SMC argument, diagnostic marker, or PS/XMPU readback alone. */
    int (*acquire_lifetime)(void *);
    int (*lifetime_live)(void *);
    struct m085_probe_ops probe;
    /* Fixed command CSR ONLY, with no caller-controlled address.
     * Return nonzero on uncertain access. No retry. */
    int (*write_command)(void *, uint32_t);
};
struct m085_bounded_provider {
    const struct m085_provider_platform *platform;
    void *ctx;
    unsigned attempted, held, failed, arm_attempted, revoke_attempted;
};

static inline int m085_provider_fault(struct m085_bounded_provider *p)
{
    p->failed=1;
    return 0;
}
static inline int m085_provider_lifetime(struct m085_bounded_provider *p)
{
    if(!p || p->failed || !p->held || !p->platform)return 0;
    if(p->platform->lifetime_live(p->ctx)!=1)return m085_provider_fault(p);
    return 1;
}
static inline int m085_provider_health(struct m085_bounded_provider *p)
{
    if(!m085_provider_lifetime(p))return 0;
    const struct m085_probe_ops *io=&p->platform->probe;
    const struct m085_xmpu_io x={io->read,0,io->barrier};
    /* Check PS and locked HP0 policy BEFORE entering the PL aperture.
     * Stop before PL accesses if a prerequisite or lifecycle check fails. */
    if(!m085_probe_ps(io,p->ctx) || !m085_hp0_policy_matches(&x,p->ctx,1) ||
       !m085_provider_lifetime(p))return m085_provider_fault(p);
    io->barrier(p->ctx);
    if(io->read(p->ctx,M085_PROBE_STARTUP_DIAG)!=M085_PROBE_STARTUP_READY ||
       !m085_provider_lifetime(p) ||
       io->read(p->ctx,M085_STARTUP_GATE)!=M085_STARTUP_GATE_QUALIFIED)
        return m085_provider_fault(p);
    io->barrier(p->ctx);
    return m085_provider_lifetime(p);
}
static inline int m085_provider_lock(void *opaque)
{
    struct m085_bounded_provider *p=opaque;
    if(!p || p->attempted || p->held || p->failed)return -1;
    p->attempted=1;
    if(!p->platform || !p->platform->acquire_lifetime ||
       !p->platform->lifetime_live || !p->platform->probe.read ||
       !p->platform->probe.barrier || !p->platform->write_command)return 1;
    int rc=p->platform->acquire_lifetime(p->ctx);
    if(rc==1)return 1;
    p->held=1; /* retain uncertain acquisition; no release callback */
    if(rc || !m085_provider_health(p)){
        p->failed=1;
        return -1;
    }
    return 0;
}
static inline int m085_provider_live(void *opaque)
{
    return m085_provider_health(opaque);
}
static inline int m085_provider_status(void *opaque,uint32_t *v)
{
    struct m085_bounded_provider *p=opaque;
    /* Service core brackets each status operation with health checks.
     * Keep this callback independently guarded as well. */
    if(!v || !m085_provider_health(p))return -1;
    const struct m085_probe_ops *io=&p->platform->probe;
    io->barrier(p->ctx);
    *v=io->read(p->ctx,M085_PROBE_STATUS);
    io->barrier(p->ctx);
    return m085_provider_lifetime(p)?0:-1;
}
static inline int m085_provider_command(void *opaque,uint32_t word)
{
    struct m085_bounded_provider *p=opaque;
    uint32_t before,after;
    if(!p || p->failed || !p->held)return -1;
    if((word==1 && p->arm_attempted) ||
       (word==2 && (!p->arm_attempted || p->revoke_attempted)) ||
       (word!=1 && word!=2))return -1;
    /* Pre-revoke requires initial unexposed state. A racing publication
     * must be reflected in retained post-write status, never accepted as
     * clean revocation. The service core separately tracks publication. */
    if(m085_provider_status(p,&before) ||
       before!=(word==1?M085_FW_CAP:M085_FW_INITIAL)){
        m085_provider_fault(p);return -1;
    }
    if(word==1)p->arm_attempted=1;
    else p->revoke_attempted=1;
    p->platform->probe.barrier(p->ctx);
    if(!m085_provider_lifetime(p) ||
       p->platform->write_command(p->ctx,word)){
        m085_provider_fault(p);return -1;
    }
    p->platform->probe.barrier(p->ctx);
    if(m085_provider_status(p,&after) ||
       after!=(word==1?M085_FW_INITIAL:M085_FW_REVOKED_STATUS)){
        m085_provider_fault(p);return -1;
    }
    return 0;
}
static const struct m085_fw_ops m085_bounded_provider_ops={
    m085_provider_lock,m085_provider_live,m085_provider_status,m085_provider_command
};
#endif
