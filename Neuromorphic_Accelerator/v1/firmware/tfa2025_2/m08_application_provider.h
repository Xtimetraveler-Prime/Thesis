/* SPDX-License-Identifier: MIT
 * NPS1 application provider core. Source-only, private serialized EL3 state.
 * No registered SMC, physical MMIO, allocation, PMU seal or boot attestation
 * implementation here. Never use the signed16 Test4 provider for NPC1.
 */
#ifndef M08_APPLICATION_PROVIDER_H
#define M08_APPLICATION_PROVIDER_H
#include <stdint.h>
#include "m085_csr_probe.h"
#include "m085_startup_qualify.h"

#define NPS_FID UINT32_C(0xc2002001)
#define NPS_MAGIC UINT32_C(0x3153504e)
#define NPS_VERSION UINT32_C(0x00010000)
#define NPS_PROFILE UINT32_C(0x00010100)
#define NPS_COMMAND UINT32_C(0xa4001000)
#define NPS_ARM_WORD UINT32_C(0x4e504101)
#define NPS_POOL UINT64_C(0x7fe00000)
#define NPS_RESERVATION UINT64_C(0x100000)
#define NPS_ARM_POLLS 64U
enum nps_op { NPS_CLAIM=1, NPS_LIVE=2, NPS_ARM=3 };
enum nps_state { NPS_NEW, NPS_CLAIMED, NPS_ARMING, NPS_ARMED, NPS_TERMINAL };

/* Private generated reviewed package binding, not copied from SMC or DT.
 * Digest is a reviewed manifest digest, not a digest fabricated by this core.
 * Platform acquisition must compare actual verified boot/package/owner/route
 * against this exact binding and exclude all other owners and mutation paths.
 * Reserve the entire XMPU granule, not merely the logical NAP1 prefix.
 */
struct nps_binding {
    uint8_t package_sha256[32];
    uint32_t hidden, lanes, trace, window;
    uint64_t base, reservation;
};
struct nps_platform {
    /* 0 acquired, 1 definitely unavailable, other uncertain; never release. */
    int (*acquire)(void *, const struct nps_binding *);
    int (*lifetime_live)(void *, const struct nps_binding *);
    /* Verify actual exact whole reservation allocation, CPU/bus identity,
     * dedicated trusted owner and exclusivity, not merely caller a/b. */
    int (*owner_live)(void *, const struct nps_binding *);
    int (*read32)(void *, uint32_t, uint32_t *);
    int (*barrier)(void *);
    /* Fixed secure ARM CSR only. No arbitrary word/address or retry. */
    int (*arm_once)(void *);
};
struct nps_provider {
    enum nps_state state;
    unsigned attempted, retained, arm_attempted, published;
    struct nps_binding binding;
    const struct nps_platform *ops;
    void *ctx;
};

static inline int nps_binding_valid(const struct nps_binding *b)
{
    unsigned i,nonzero=0;
    uint32_t groups,fragments;
    if(!b || (b->hidden!=32 && b->hidden!=1000) ||
       !b->lanes || b->lanes>16 || b->trace>1 ||
       b->base!=NPS_POOL || b->reservation!=NPS_RESERVATION)return 0;
    for(i=0;i<32;i++)nonzero|=b->package_sha256[i];
    groups=(b->hidden+10+b->lanes-1)/b->lanes;
    fragments=(b->lanes+6)/7;
    return nonzero && b->window==256U*groups*(fragments+1U) &&
           b->window<=b->reservation && b->base+b->reservation==UINT64_C(0x7ff00000);
}
static inline int nps_fail(struct nps_provider *s)
{
    s->state=NPS_TERMINAL;return -1;
}
static inline int nps_lifetime(struct nps_provider *s)
{
    if(!s->retained || s->state==NPS_TERMINAL ||
       s->ops->lifetime_live(s->ctx,&s->binding)!=1){
        nps_fail(s);return 0;
    }
    return 1;
}
static inline int nps_read(struct nps_provider *s,uint32_t addr,uint32_t *value)
{
    if(!nps_lifetime(s) || s->ops->read32(s->ctx,addr,value) ||
       !nps_lifetime(s)){nps_fail(s);return 0;}
    return 1;
}
static inline int nps_expect(struct nps_provider *s,uint32_t addr,uint32_t mask,uint32_t expected)
{
    uint32_t v;
    if(!nps_read(s,addr,&v) || (v&mask)!=expected){nps_fail(s);return 0;}
    return 1;
}
static inline int nps_barrier(struct nps_provider *s)
{
    if(!nps_lifetime(s) || s->ops->barrier(s->ctx) || !nps_lifetime(s)){
        nps_fail(s);return 0;
    }
    return 1;
}
static inline int nps_health(struct nps_provider *s)
{
    unsigned i;
    const struct nps_binding *b=&s->binding;
    /* PS + locked HP0 policy before any PL access. Retain entire 1MiB
     * permitted granule; the old Test4 64KiB allocation is insufficient.
     * UG1087 ADDR[27:8]=PA[39:20], corrected physical Test4 encoding. */
    for(i=0;i<M085_PS_ROUTE_COUNT;i++){
        const struct m085_ps_check *c=&m085_ps_route_checks[i];
        if(!nps_expect(s,c->address,c->mask,c->expected))return 0;
    }
    if(!nps_expect(s,0xffd80048U,UINT32_MAX,0) ||
       !nps_expect(s,0xffca3010U,8,8) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_CTRL,UINT32_MAX,M085_XMPU_CTRL_DENY) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_POISON,UINT32_MAX,M085_XMPU_POISON_ATTR) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_LOCK,UINT32_MAX,1) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_ISR,UINT32_MAX,0) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0),UINT32_MAX,(uint32_t)(b->base>>12)) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+4,UINT32_MAX,(uint32_t)((b->base+b->reservation-UINT64_C(0x100000))>>12)) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+8,UINT32_MAX,M085_XMPU_MID) ||
       !nps_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+12,UINT32_MAX,M085_XMPU_SECURE_RW))return 0;
    for(i=1;i<16;i++)
        if(!nps_expect(s,M085_HP0_BASE+M085_XMPU_REGION(i)+12,1,0))return 0;
    return nps_barrier(s) &&
        nps_expect(s,M085_PROBE_STARTUP_DIAG,UINT32_MAX,M085_PROBE_STARTUP_READY) &&
        nps_expect(s,M085_STARTUP_GATE,UINT32_MAX,M085_STARTUP_GATE_QUALIFIED) &&
        nps_expect(s,0xa4001020U,UINT32_MAX,NPS_MAGIC) &&
        nps_expect(s,0xa4001030U,UINT32_MAX,NPS_VERSION) &&
        nps_expect(s,0xa4001040U,UINT32_MAX,(b->hidden<<16)|(b->lanes<<8)|b->trace) &&
        nps_expect(s,0xa4001050U,UINT32_MAX,b->window) &&
        nps_expect(s,0xa4001060U,UINT32_MAX,(uint32_t)b->base) &&
        nps_expect(s,0xa4001070U,UINT32_MAX,(uint32_t)(b->base>>32)) &&
        nps_expect(s,0xa4001080U,UINT32_MAX,NPS_PROFILE) && nps_barrier(s);
}
static inline int nps_owner(struct nps_provider *s)
{
    if(!nps_lifetime(s) || s->ops->owner_live(s->ctx,&s->binding)!=1 ||
       !nps_lifetime(s)){nps_fail(s);return 0;}
    return 1;
}
/* CLAIM: no args; ARM: actual whole allocation bus/base and reservation
 * from trusted singleton owner (independent owner callback also mandatory).
 * LIVE: no args, exactly 1 only after ARM. No RELEASE/REVOKE/RESET entry.
 * Caller authorization derives from trusted exception context plus static
 * kernel TCB, not NS alone. FID is a candidate, not registered with TF-A.
 */
static inline int nps_call(struct nps_provider *s,const struct nps_platform *ops,
    void *ctx,const struct nps_binding *binding,int caller_ok,uint32_t fid,
    unsigned op,uint64_t a,uint64_t b,uint64_t reserved)
{
    uint32_t v;
    unsigned i;
    int rc;
    if(!s || caller_ok!=1 || fid!=NPS_FID || reserved || op<NPS_CLAIM || op>NPS_ARM)
        return op==NPS_LIVE?0:-1;
    if(s->state==NPS_TERMINAL)return op==NPS_LIVE?0:-1;
    if(op==NPS_CLAIM){
        if(s->attempted || s->state!=NPS_NEW || s->retained)return -1;
        s->attempted=1;
        if(a || b || !nps_binding_valid(binding) || !ops || !ops->acquire ||
           !ops->lifetime_live || !ops->owner_live || !ops->read32 ||
           !ops->barrier || !ops->arm_once)return nps_fail(s);
        s->binding=*binding;s->ops=ops;s->ctx=ctx;
        rc=ops->acquire(ctx,&s->binding);
        if(rc==1){s->state=NPS_TERMINAL;return 1;}
        s->retained=1; /* uncertain acquisition is retained too */
        if(rc || !nps_health(s) || !nps_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x40))
            return nps_fail(s);
        s->state=NPS_CLAIMED;return 0;
    }
    if(!s->retained || s->ops!=ops || s->ctx!=ctx)return op==NPS_LIVE?0:-1;
    if(op==NPS_ARM){
        if(s->state!=NPS_CLAIMED || s->arm_attempted || a!=s->binding.base ||
           b!=s->binding.reservation)return nps_fail(s);
        if(!nps_owner(s) || !nps_health(s) ||
           !nps_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x40) || !nps_barrier(s))
            return nps_fail(s);
        s->arm_attempted=1;s->state=NPS_ARMING;
        if(!nps_owner(s) || ops->arm_once(ctx) || !nps_barrier(s))return nps_fail(s);
        /* NPC1 consumes generation automatically after secure initial ACK.
         * Unlike Test4, 0x4b need not be visible to software. 0x43 may occur
         * between generation update and retained generation_seen latch. */
        for(i=0;i<NPS_ARM_POLLS;i++){
            if(!nps_owner(s) || !nps_read(s,M085_PROBE_STATUS,&v))return nps_fail(s);
            if(v==0x53){
                if(!nps_health(s) || !nps_owner(s) ||
                   !nps_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x53))return nps_fail(s);
                s->state=NPS_ARMED;return 0;
            }
            if(v!=0x4b && v!=0x43)return nps_fail(s);
        }
        return nps_fail(s);
    }
    if(a || b || s->state!=NPS_ARMED)return 0;
    if(!nps_owner(s) || !nps_health(s) || !nps_read(s,M085_PROBE_STATUS,&v) ||
       (v!=0x53 && v!=0x73) || (s->published && v!=0x73)){
        nps_fail(s);return 0;
    }
    s->published|=v==0x73;
    return 1;
}
#endif
