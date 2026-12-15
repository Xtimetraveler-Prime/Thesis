/* SPDX-License-Identifier: MIT
 * NBO1 Option B provider core. Source-only, private serialized EL3 state.
 * No registered SMC, physical MMIO, allocation, PMU seal or boot attestation
 * implementation here. Neither old NPS1 nor Test4 may authorize this ABI.
 */
#ifndef M08_OPTION_B_PROVIDER_H
#define M08_OPTION_B_PROVIDER_H
#include <stdint.h>
#include "m085_csr_probe.h"
#include "m085_startup_qualify.h"

#define NBO_FID UINT32_C(0xc2002002)
#define NBO_MAGIC UINT32_C(0x314f424e)
#define NBO_VERSION UINT32_C(0x00010000)
#define NBO_PROFILE UINT32_C(0x00020100)
#define NBO_COMMAND UINT32_C(0xa4001000)
#define NBO_ARM_WORD UINT32_C(0x4e424f01)
#define NBO_POOL UINT64_C(0x7fe00000)
#define NBO_RESERVATION UINT64_C(0x100000)
#define NBO_ARM_POLLS 64U
enum nbo_op { NBO_CLAIM=1, NBO_LIVE=2, NBO_ARM=3 };
enum nbo_state { NBO_NEW, NBO_CLAIMED, NBO_ARMING, NBO_ARMED, NBO_TERMINAL };

/* Private generated reviewed package binding, not copied from SMC or DT.
 * Digest is a reviewed manifest digest, not a digest fabricated by this core.
 * Platform acquisition must compare actual verified boot/package/owner/route
 * against this exact binding and exclude all other owners and mutation paths.
 * Reserve the entire XMPU granule, not merely the weight-payload extent.
 */
struct nbo_binding {
    uint8_t package_sha256[32];
    uint32_t hidden, lanes, trace, window;
    uint64_t base, reservation;
};
struct nbo_platform {
    /* 0 acquired, 1 definitely unavailable, other uncertain; never release. */
    int (*acquire)(void *, const struct nbo_binding *);
    int (*lifetime_live)(void *, const struct nbo_binding *);
    /* Verify actual exact whole reservation allocation, CPU/bus identity,
     * dedicated trusted owner and exclusivity, not merely caller a/b. */
    int (*owner_live)(void *, const struct nbo_binding *);
    int (*read32)(void *, uint32_t, uint32_t *);
    int (*barrier)(void *);
    /* Fixed secure ARM CSR only. No arbitrary word/address or retry. */
    int (*arm_once)(void *);
};
struct nbo_provider {
    enum nbo_state state;
    unsigned attempted, retained, arm_attempted, published;
    struct nbo_binding binding;
    const struct nbo_platform *ops;
    void *ctx;
};

static inline int nbo_binding_valid(const struct nbo_binding *b)
{
    unsigned i,nonzero=0;
    if(!b || (b->hidden!=32 && b->hidden!=1000) ||
       b->lanes!=16 || b->trace>1 ||
       b->base!=NBO_POOL || b->reservation!=NBO_RESERVATION)return 0;
    for(i=0;i<32;i++)nonzero|=b->package_sha256[i];
    return nonzero && b->window==NBO_RESERVATION &&
           b->window<=b->reservation && b->base+b->reservation==UINT64_C(0x7ff00000);
}
static inline int nbo_fail(struct nbo_provider *s)
{
    s->state=NBO_TERMINAL;return -1;
}
static inline int nbo_lifetime(struct nbo_provider *s)
{
    if(!s->retained || s->state==NBO_TERMINAL ||
       s->ops->lifetime_live(s->ctx,&s->binding)!=1){
        nbo_fail(s);return 0;
    }
    return 1;
}
static inline int nbo_read(struct nbo_provider *s,uint32_t addr,uint32_t *value)
{
    if(!nbo_lifetime(s) || s->ops->read32(s->ctx,addr,value) ||
       !nbo_lifetime(s)){nbo_fail(s);return 0;}
    return 1;
}
static inline int nbo_expect(struct nbo_provider *s,uint32_t addr,uint32_t mask,uint32_t expected)
{
    uint32_t v;
    if(!nbo_read(s,addr,&v) || (v&mask)!=expected){nbo_fail(s);return 0;}
    return 1;
}
static inline int nbo_barrier(struct nbo_provider *s)
{
    if(!nbo_lifetime(s) || s->ops->barrier(s->ctx) || !nbo_lifetime(s)){
        nbo_fail(s);return 0;
    }
    return 1;
}
static inline int nbo_health(struct nbo_provider *s)
{
    unsigned i;
    const struct nbo_binding *b=&s->binding;
    /* PS + locked HP0 policy before any PL access. Retain entire 1MiB
     * permitted granule; the old Test4 64KiB allocation is insufficient.
     * UG1087 ADDR[27:8]=PA[39:20], corrected physical Test4 encoding. */
    for(i=0;i<M085_PS_ROUTE_COUNT;i++){
        const struct m085_ps_check *c=&m085_ps_route_checks[i];
        if(!nbo_expect(s,c->address,c->mask,c->expected))return 0;
    }
    if(!nbo_expect(s,0xffd80048U,UINT32_MAX,0) ||
       !nbo_expect(s,0xffca3010U,8,8) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_CTRL,UINT32_MAX,M085_XMPU_CTRL_DENY) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_POISON,UINT32_MAX,M085_XMPU_POISON_ATTR) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_LOCK,UINT32_MAX,1) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_ISR,UINT32_MAX,0) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0),UINT32_MAX,(uint32_t)(b->base>>12)) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+4,UINT32_MAX,(uint32_t)((b->base+b->reservation-UINT64_C(0x100000))>>12)) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+8,UINT32_MAX,M085_XMPU_MID) ||
       !nbo_expect(s,M085_HP0_BASE+M085_XMPU_REGION(0)+12,UINT32_MAX,M085_XMPU_SECURE_RW))return 0;
    for(i=1;i<16;i++)
        if(!nbo_expect(s,M085_HP0_BASE+M085_XMPU_REGION(i)+12,1,0))return 0;
    return nbo_barrier(s) &&
        nbo_expect(s,M085_PROBE_STARTUP_DIAG,UINT32_MAX,M085_PROBE_STARTUP_READY) &&
        nbo_expect(s,M085_STARTUP_GATE,UINT32_MAX,M085_STARTUP_GATE_QUALIFIED) &&
        nbo_expect(s,0xa4001020U,UINT32_MAX,NBO_MAGIC) &&
        nbo_expect(s,0xa4001030U,UINT32_MAX,NBO_VERSION) &&
        nbo_expect(s,0xa4001040U,UINT32_MAX,(b->hidden<<16)|(b->lanes<<8)|b->trace) &&
        nbo_expect(s,0xa4001050U,UINT32_MAX,b->window) &&
        nbo_expect(s,0xa4001060U,UINT32_MAX,(uint32_t)b->base) &&
        nbo_expect(s,0xa4001070U,UINT32_MAX,(uint32_t)(b->base>>32)) &&
        nbo_expect(s,0xa4001080U,UINT32_MAX,NBO_PROFILE) && nbo_barrier(s);
}
static inline int nbo_owner(struct nbo_provider *s)
{
    if(!nbo_lifetime(s) || s->ops->owner_live(s->ctx,&s->binding)!=1 ||
       !nbo_lifetime(s)){nbo_fail(s);return 0;}
    return 1;
}
/* CLAIM: no args; ARM: actual whole allocation bus/base and reservation
 * from trusted singleton owner (independent owner callback also mandatory).
 * LIVE: no args, exactly 1 only after ARM. No RELEASE/REVOKE/RESET entry.
 * Caller authorization derives from trusted exception context plus static
 * kernel TCB, not NS alone. FID is a candidate, not registered with TF-A.
 */
static inline int nbo_call(struct nbo_provider *s,const struct nbo_platform *ops,
    void *ctx,const struct nbo_binding *binding,int caller_ok,uint32_t fid,
    unsigned op,uint64_t a,uint64_t b,uint64_t reserved)
{
    uint32_t v;
    unsigned i;
    int rc;
    if(!s || caller_ok!=1 || fid!=NBO_FID || reserved || op<NBO_CLAIM || op>NBO_ARM)
        return op==NBO_LIVE?0:-1;
    if(s->state==NBO_TERMINAL)return op==NBO_LIVE?0:-1;
    if(op==NBO_CLAIM){
        if(s->attempted || s->state!=NBO_NEW || s->retained)return -1;
        s->attempted=1;
        if(a || b || !nbo_binding_valid(binding) || !ops || !ops->acquire ||
           !ops->lifetime_live || !ops->owner_live || !ops->read32 ||
           !ops->barrier || !ops->arm_once)return nbo_fail(s);
        s->binding=*binding;s->ops=ops;s->ctx=ctx;
        rc=ops->acquire(ctx,&s->binding);
        if(rc==1){s->state=NBO_TERMINAL;return 1;}
        s->retained=1; /* uncertain acquisition is retained too */
        if(rc || !nbo_health(s) || !nbo_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x40))
            return nbo_fail(s);
        s->state=NBO_CLAIMED;return 0;
    }
    if(!s->retained || s->ops!=ops || s->ctx!=ctx)return op==NBO_LIVE?0:-1;
    if(op==NBO_ARM){
        if(s->state!=NBO_CLAIMED || s->arm_attempted || a!=s->binding.base ||
           b!=s->binding.reservation)return nbo_fail(s);
        if(!nbo_owner(s) || !nbo_health(s) ||
           !nbo_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x40) || !nbo_barrier(s))
            return nbo_fail(s);
        s->arm_attempted=1;s->state=NBO_ARMING;
        if(!nbo_owner(s) || ops->arm_once(ctx) || !nbo_barrier(s))return nbo_fail(s);
        /* NBC1 consumes generation automatically after secure initial ACK.
         * Unlike Test4, 0x4b need not be visible to software. 0x43 may occur
         * between generation update and retained generation_seen latch. */
        for(i=0;i<NBO_ARM_POLLS;i++){
            if(!nbo_owner(s) || !nbo_read(s,M085_PROBE_STATUS,&v))return nbo_fail(s);
            if(v==0x53){
                if(!nbo_health(s) || !nbo_owner(s) ||
                   !nbo_expect(s,M085_PROBE_STATUS,UINT32_MAX,0x53))return nbo_fail(s);
                s->state=NBO_ARMED;return 0;
            }
            if(v!=0x4b && v!=0x43)return nbo_fail(s);
        }
        return nbo_fail(s);
    }
    if(a || b || s->state!=NBO_ARMED)return 0;
    if(!nbo_owner(s) || !nbo_health(s) || !nbo_read(s,M085_PROBE_STATUS,&v) ||
       (v!=0x53 && v!=0x73) || (s->published && v!=0x73)){
        nbo_fail(s);return 0;
    }
    s->published|=v==0x73;
    return 1;
}
#endif
