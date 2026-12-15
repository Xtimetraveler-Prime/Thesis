/* SPDX-License-Identifier: MIT
 * Nondeployable single-use lifetime contract. Trusted internal backend only.
 * One statically allocated zero-initialized instance per cold powered boot,
 * serialized by its future built-in owner. No reset/recovery API.
 */
#ifndef M08_M085_POWERED_OWNER_H
#define M08_M085_POWERED_OWNER_H
#ifdef __KERNEL__
#include <linux/types.h>
#include <linux/string.h>
typedef u64 m085_power_u64;
#else
#include <stdint.h>
#include <string.h>
typedef uint64_t m085_power_u64;
#endif

enum m085_power_stage {
    M085_P_LIFECYCLE, M085_P_DEVICE, M085_P_CSR_REGION, M085_P_CSR_MAP,
    M085_P_MASKS, M085_P_POOL_ATTACH, M085_P_ALLOCATION, M085_P_AUTHORITY, M085_P_STAGES
};
#define M085_P_ALL ((1U << M085_P_STAGES)-1U)
enum m085_power_state {
    M085_P_NEW, M085_P_ACQUIRING, M085_P_READY, M085_P_EXPOSED,
    M085_P_CLOSED, M085_P_RETAIN_SUCCESS, M085_P_RETAIN_FAULT
};
/* Snapshot from the private platform backend, not a user receipt or authority
 * token. Device and allocation must be the same actual DMA API device. */
struct m085_power_identity {
    const char *board, *node, *compatible, *pool_node, *pool_compatible;
    const void *device, *dma_device;
    void *csr, *cpu;
    m085_power_u64 csr_start, csr_bytes, pool_phys, pool_bytes;
    m085_power_u64 translated_bus, dma_handle, allocation_bytes;
    m085_power_u64 stream_mask, coherent_mask;
    unsigned int resources, consumers, memory_regions, no_map, reusable, default_pool;
    unsigned int iommu, dma_coherent, attached, authority_epoch;
};
struct m085_power_ops {
    /* 0: acquired, 1: definitely no acquisition, anything else: uncertain.
     * An uncertain stage is retained along with all earlier resources. */
    int (*acquire)(void *, enum m085_power_stage, struct m085_power_identity *);
    /* 0: definitely released; any error stops reverse cleanup. Use the
     * backend's original acquisition ledger, not the validated snapshot. */
    int (*release)(void *, enum m085_power_stage);
    /* Independent platform/lifecycle continuity; after arm also live
     * authorization. Must return exactly 1, never a CSR status or PROT. */
    int (*live)(void *);
};
struct m085_power_owner {
    enum m085_power_state state;
    unsigned int held, ever_exposed, lost;
    struct m085_power_identity id;
    const struct m085_power_ops *ops;
    void *backend;
};
static inline int m085_p_device_valid(const struct m085_power_identity *i)
{
    return i->board && !strcmp(i->board,"xlnx,zynqmp-sk-kv260-rev2") &&
        i->node && !strcmp(i->node,"/axi/m085@a4000000") &&
        i->compatible && !strcmp(i->compatible,"thesis,m08-m085-powered-owner") &&
        i->pool_node && !strcmp(i->pool_node,"/reserved-memory/m085-ddr-pool@7fef0000") &&
        i->pool_compatible && !strcmp(i->pool_compatible,"shared-dma-pool") &&
        i->device && i->memory_regions==1 && i->resources==1 && i->csr_start==0xa4000000ULL &&
        i->csr_bytes==0x1000ULL && i->pool_phys==0x7fef0000ULL &&
        i->pool_bytes==65536ULL && i->consumers==1 && i->no_map==1 &&
        !i->reusable && !i->default_pool && !i->iommu && !i->dma_coherent &&
        i->translated_bus==0x7fef0000ULL;
}
static inline int m085_p_valid(const struct m085_power_identity *i, enum m085_power_stage s)
{
    if(s>=M085_P_DEVICE && !m085_p_device_valid(i))return 0;
    if(s>=M085_P_CSR_MAP && !i->csr)return 0;
    if(s>=M085_P_MASKS && (i->stream_mask!=0xffffffffULL || i->coherent_mask!=0xffffffffULL))return 0;
    if(s>=M085_P_POOL_ATTACH && i->attached!=1)return 0;
    if(s>=M085_P_ALLOCATION && (!i->cpu || i->dma_device!=i->device ||
       i->dma_handle!=i->translated_bus || i->allocation_bytes!=65536ULL))return 0;
    if(s>=M085_P_AUTHORITY && i->authority_epoch!=1)return 0;
    return 1;
}
static inline int m085_p_live(struct m085_power_owner *o)
{
    if(o->lost || o->ops->live(o->backend)!=1){o->lost=1;return 0;}
    return 1;
}
/* No cleanup after exposure, uncertainty, or lost lifecycle. Retain the
 * resource bits even if the external platform violated its contract. */
static inline int m085_p_abort(struct m085_power_owner *o)
{
    int s;
    o->state=M085_P_RETAIN_FAULT;
    if(o->ever_exposed || o->lost)return -1;
    for(s=M085_P_STAGES-1;s>=0;s--){
        if(!(o->held&(1U<<s)))continue;
        if(!m085_p_live(o) || o->ops->release(o->backend,(enum m085_power_stage)s)){
            o->lost=1;return -1;
        }
        o->held&=~(1U<<s);
    }
    o->state=M085_P_CLOSED;
    return -1;
}
static inline int m085_power_begin(struct m085_power_owner *o,
    const struct m085_power_ops *ops, void *backend)
{
    enum m085_power_stage s;
    int rc;
    const void *device;
    void *csr;
    if(!o || o->state!=M085_P_NEW || o->held || o->ever_exposed || o->lost)return -1;
    o->state=M085_P_ACQUIRING;
    if(!ops || !ops->acquire || !ops->release || !ops->live){o->state=M085_P_CLOSED;return -1;}
    o->ops=ops;o->backend=backend;
    for(s=M085_P_LIFECYCLE;s<M085_P_STAGES;s++){
        if(s!=M085_P_LIFECYCLE && !m085_p_live(o))return m085_p_abort(o);
        device=o->id.device;csr=o->id.csr;
        rc=ops->acquire(backend,s,&o->id);
        if(rc==1)return m085_p_abort(o);
        o->held|=1U<<s;
        if(rc || (device && device!=o->id.device) || (csr && csr!=o->id.csr)){
            o->lost=1;return m085_p_abort(o);
        }
        if(!m085_p_live(o) || !m085_p_valid(&o->id,s))return m085_p_abort(o);
    }
    o->state=M085_P_READY;
    return 0;
}
static inline int m085_power_can_io(struct m085_power_owner *o)
{
    return o && (o->state==M085_P_READY || o->state==M085_P_EXPOSED) &&
        o->held==M085_P_ALL && m085_p_live(o);
}
/* Must be called before first descriptor attempt, not after writel returns.
 * Even a failed first write or expiry following this mark retains all eight. */
static inline int m085_power_expose(struct m085_power_owner *o)
{
    if(!o || o->state!=M085_P_READY || o->held!=M085_P_ALL)return -1;
    o->ever_exposed=1;o->state=M085_P_EXPOSED;
    return m085_power_can_io(o)?0:-1;
}
static inline int m085_power_finish(struct m085_power_owner *o,int success)
{
    if(!o || (o->state!=M085_P_READY && o->state!=M085_P_EXPOSED))return -1;
    if(!o->ever_exposed)return m085_p_abort(o);
    if(success && m085_power_can_io(o)){o->state=M085_P_RETAIN_SUCCESS;return 0;}
    return m085_p_abort(o);
}
#endif
