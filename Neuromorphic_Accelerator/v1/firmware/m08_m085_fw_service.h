/* SPDX-License-Identifier: MIT
 * Portable EL3 service core; not a registered SMC service or boot image.
 * A future pinned TF-A adapter serializes ALL calls and supplies trusted
 * platform callbacks. Nonsecure kernel/admin are in TCB. No address proxy.
 * Permanent lifecycle lock is never released within this powered boot.
 * Zero-initialize one private instance ONLY after independently proven cold
 * recovery. No caller-controlled initialization, reset or retry interface.
 */
#ifndef M08_M085_FW_SERVICE_H
#define M08_M085_FW_SERVICE_H
#include <stdint.h>

enum m085_fw_op { M085_FW_CLAIM=1, M085_FW_LIVE, M085_FW_ARM,
                  M085_FW_REVOKE, M085_FW_RELEASE };
enum m085_fw_state { M085_FW_NEW, M085_FW_CLAIMED, M085_FW_ARMED,
                     M085_FW_REVOKED, M085_FW_CLOSED, M085_FW_FAULT };
#define M085_FW_POOL UINT64_C(0x7fef0000)
#define M085_FW_BYTES UINT64_C(65536)
#define M085_FW_CAP 0x40U
#define M085_FW_PUBLISHED 0x20U
#define M085_FW_GENERATION 0x10U
#define M085_FW_INITIAL 0x4bU
#define M085_FW_REVOKED_STATUS 0x42U
#define M085_FW_LIVE_PREGRANT 0x6bU
#define M085_FW_LIVE_GRANTED 0x73U
struct m085_fw_ops {
    /* Internal boot/route/lock attestation, not caller-provided flags.
     * lock: 0 definitely acquired permanently, 1 definitely not, else
     * uncertain. It must verify image, cold reset, reserved aperture,
     * clock/AFI/route and all destructive lifecycle paths before MMIO.
     * live: exactly 1 if all remain valid; no MMIO on lost route.
     */
    int (*lock)(void *);
    int (*live)(void *);
    /* Fixed addresses ONLY in future adapter: ordered secure read of
     * 0xa4001010 and write of ARM=1/REVOKE=2 to 0xa4001000.
     * Nonzero means uncertain. Completion must be established by
     * architecture-specific ordering plus readback; no retry on error.
     */
    int (*status)(void *,uint32_t *);
    int (*command)(void *,uint32_t);
};
struct m085_fw_service {
    enum m085_fw_state state;
    unsigned locked, published, generation;
    const struct m085_fw_ops *ops;
    void *ctx;
};
static inline int m085_fw_fault(struct m085_fw_service *s)
{
    s->state=M085_FW_FAULT;
    return -1;
}
static inline int m085_fw_read(struct m085_fw_service *s,uint32_t *v)
{
    if(!s->locked || s->ops->live(s->ctx)!=1 ||
       s->ops->status(s->ctx,v) || s->ops->live(s->ctx)!=1)
        return m085_fw_fault(s);
    return 0;
}
static inline int m085_fw_armed_status(struct m085_fw_service *s,uint32_t v)
{
    if(v!=M085_FW_INITIAL && v!=M085_FW_LIVE_PREGRANT &&
       v!=M085_FW_LIVE_GRANTED)return m085_fw_fault(s);
    if((s->published && !(v&M085_FW_PUBLISHED)) ||
       (s->generation && !(v&M085_FW_GENERATION)))return m085_fw_fault(s);
    s->published|=!!(v&M085_FW_PUBLISHED);
    s->generation|=!!(v&M085_FW_GENERATION);
    return 0;
}
/* Narrow fixed-purpose dispatch. caller_ok derived by trusted EL3 wrapper
 * from exception context, NOT SMC argument. Kernel owner identity is
 * software TCB policy, not authenticated by NS/AArch64 alone.
 * CLAIM/ARM: 0 acquired, 1 definitely not acquired, -1 uncertain.
 * LIVE: exactly 1 live, otherwise 0. REVOKE/RELEASE: 0 confirmed, -1 fail.
 * CLAIM takes no payload, LIVE a=expected armed (0/1), ARM exact base/size,
 * REVOKE/RELEASE no payload. No arbitrary pointer/address from caller.
 */
static inline int m085_fw_call(struct m085_fw_service *s,
    const struct m085_fw_ops *ops,void *ctx,int caller_ok,
    unsigned op,uint64_t a,uint64_t b)
{
    uint32_t v;
    int rc;
    if(!s || caller_ok!=1 || op<M085_FW_CLAIM || op>M085_FW_RELEASE)
        return op==M085_FW_LIVE?0:-1;
    if((op==M085_FW_LIVE && (a>1 || b)) ||
       (op!=M085_FW_ARM && op!=M085_FW_LIVE && (a||b)))
        return op==M085_FW_LIVE?0:-1;
    if(op==M085_FW_CLAIM){
        if(s->state!=M085_FW_NEW || s->locked || s->published || s->generation)
            return -1;
        if(!ops || !ops->lock || !ops->live || !ops->status || !ops->command){
            s->state=M085_FW_CLOSED;return 1;
        }
        s->ops=ops;s->ctx=ctx;
        rc=ops->lock(ctx);
        if(rc==1){s->state=M085_FW_CLOSED;return 1;}
        s->locked=1; /* uncertain acquisition retained */
        if(rc || m085_fw_read(s,&v) || v!=M085_FW_CAP)return m085_fw_fault(s);
        s->state=M085_FW_CLAIMED;return 0;
    }
    if(s->state==M085_FW_NEW || s->state==M085_FW_CLOSED ||
       s->state==M085_FW_FAULT || !s->locked || s->ops!=ops || s->ctx!=ctx)
        return op==M085_FW_LIVE?0:-1;
    if(op==M085_FW_LIVE){
        if((a && s->state!=M085_FW_ARMED) ||
           (!a && s->state!=M085_FW_CLAIMED && s->state!=M085_FW_REVOKED))
            return 0;
        if(m085_fw_read(s,&v))return 0;
        if(a)return m085_fw_armed_status(s,v)==0;
        if(v!=(s->state==M085_FW_CLAIMED?M085_FW_CAP:M085_FW_REVOKED_STATUS)){
            m085_fw_fault(s);return 0;
        }
        return 1;
    }
    if(op==M085_FW_ARM){
        if(s->state!=M085_FW_CLAIMED)return -1;
        if(a!=M085_FW_POOL || b!=M085_FW_BYTES)return 1;
        if(m085_fw_read(s,&v) || v!=M085_FW_CAP)return m085_fw_fault(s);
        /* Hardware ARM only after all platform prerequisites and actual
         * DMA API allocation attested by the trusted Linux singleton. */
        if(s->ops->command(s->ctx,1) || m085_fw_read(s,&v) ||
           v!=M085_FW_INITIAL)return m085_fw_fault(s);
        s->state=M085_FW_ARMED;return 0;
    }
    if(op==M085_FW_REVOKE){
        if(s->state!=M085_FW_ARMED || m085_fw_read(s,&v) ||
           m085_fw_armed_status(s,v) || v!=M085_FW_INITIAL)
            return m085_fw_fault(s);
        /* After ARM, only a proven no-publication revoke may authorize
         * pre-exposure cleanup. Secure/normal writes are serialized by HPM.
         * Even racing normal publication must appear in post-revoke status.
         */
        if(s->ops->command(s->ctx,2) || m085_fw_read(s,&v) ||
           v!=M085_FW_REVOKED_STATUS)return m085_fw_fault(s);
        s->state=M085_FW_REVOKED;return 0;
    }
    if(op==M085_FW_RELEASE){
        if((s->state!=M085_FW_CLAIMED && s->state!=M085_FW_REVOKED) ||
           s->published || s->generation || m085_fw_read(s,&v) ||
           v!=(s->state==M085_FW_CLAIMED?M085_FW_CAP:M085_FW_REVOKED_STATUS))
            return m085_fw_fault(s);
        /* Logical release only. Keep platform lifecycle lock permanently.
         * No physical reset, reconfiguration, rearm or RAM reuse implied. */
        s->state=M085_FW_CLOSED;return 0;
    }
    return -1;
}
#endif
