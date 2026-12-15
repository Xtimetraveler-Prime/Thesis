/* SPDX-License-Identifier: GPL-2.0-only
 * Exact Linux resource backend for the private powered-session owner.
 * BUILD-ONLY candidate: no platform gate implementation, binding or caller.
 * A future built-in driver must provide independently reviewed lifecycle and
 * secure firmware functions. These hooks are not an authority token or UAPI.
 */
#ifndef M08_M085_POWERED_LINUX_BACKEND_H
#define M08_M085_POWERED_LINUX_BACKEND_H
#include <linux/device.h>
#include <linux/dma-mapping.h>
#include <linux/dma-direct.h>
#include <linux/dma-map-ops.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include <linux/pm_runtime.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include "m08_m085_powered_commission.h"

#define M085_K_BASE 0x7fef0000ULL
#define M085_K_NODE "/axi/m085@a4000000"
#define M085_K_POOL "/reserved-memory/m085-ddr-pool@7fef0000"
#define M085_K_COMPAT "thesis,m08-m085-powered-owner"
#define M085_K_BOARD "xlnx,zynqmp-sk-kv260-rev2"

/* Private platform implementation, deliberately absent. claim/arm use
 * owner convention 0 acquired, 1 definitely unacquired, other uncertain.
 * live must check boot, domain/clock and lifecycle independently of CSRs.
 * revoke must prove arm withdrawn without publication; live after revoke
 * checks lifecycle, not the intentionally revoked arm. */
struct m085_k_gate {
    int (*claim)(void *, struct device *);
    int (*live)(void *, struct device *, bool armed);
    int (*arm)(void *, struct device *, dma_addr_t, size_t);
    int (*revoke)(void *, struct device *);
    int (*release)(void *, struct device *);
};
struct m085_k_backend {
    struct m085_powered_commission *session;
    struct platform_device *pdev;
    struct device_driver *expected_driver;
    const struct m085_k_gate *gate;
    void *gate_ctx;
    struct device *dev;
    struct device_node *node;
    struct resource *region;
    void __iomem *csr;
    struct dma_coherent_mem *attachment;
    void *cpu;
    dma_addr_t handle;
    u64 old_stream, old_coherent;
    unsigned int held;
    ktime_t deadline;
};

static inline bool m085_k_sole_consumer(struct device_node *owner,
                                       struct device_node *pool)
{
    struct device_node *node, *target;
    int i, n, seen=0;
    for_each_node_with_property(node,"memory-region") {
        n=of_property_count_u32_elems(node,"memory-region");
        if(n<=0){of_node_put(node);return false;}
        for(i=0;i<n;i++){
            target=of_parse_phandle(node,"memory-region",i);
            if(!target){of_node_put(node);return false;}
            if(target==pool && (++seen!=1 || node!=owner)){
                of_node_put(target);of_node_put(node);return false;
            }
            of_node_put(target);
        }
    }
    return seen==1;
}
static inline bool m085_k_device_valid(struct m085_k_backend *b,
                                      struct m085_power_identity *i)
{
    struct device *dev=&b->pdev->dev;
    struct device_node *exact,*pool,*wanted;
    struct reserved_mem *rmem;
    struct resource *res;
    bool good;
    exact=of_find_node_by_path(M085_K_NODE);
    good=exact && exact==dev->of_node && of_device_is_available(exact) &&
         of_machine_is_compatible(M085_K_BOARD) &&
         of_device_is_compatible(exact,M085_K_COMPAT);
    of_node_put(exact);
    if(!good || !device_is_registered(dev) || dev->driver!=b->expected_driver ||
       !dev->dma_mask || dev->dma_mem || device_iommu_mapped(dev) ||
       dev_is_dma_coherent(dev) || dev->dma_range_map || pm_runtime_enabled(dev) ||
       of_property_read_bool(dev->of_node,"iommus") ||
       of_property_read_bool(dev->of_node,"dma-coherent") ||
       of_property_count_u32_elems(dev->of_node,"memory-region")!=1)return false;
    res=platform_get_resource(b->pdev,IORESOURCE_MEM,0);
    if(!res || !m085_mmio_resource_valid(res->start,resource_size(res)) ||
       platform_get_resource(b->pdev,IORESOURCE_MEM,1))return false;
    pool=of_parse_phandle(dev->of_node,"memory-region",0);
    wanted=of_find_node_by_path(M085_K_POOL);
    rmem=pool?of_reserved_mem_lookup(pool):NULL;
    good=pool && pool==wanted && rmem && rmem->base==M085_K_BASE &&
        rmem->size==M085_POOL_BYTES && of_device_is_compatible(pool,"shared-dma-pool") &&
        of_property_read_bool(pool,"no-map") && of_find_property(pool,"reg",NULL) &&
        !of_property_read_bool(pool,"reusable") &&
        !of_property_read_bool(pool,"linux,cma-default") &&
        !of_property_read_bool(pool,"linux,dma-default") &&
        m085_k_sole_consumer(dev->of_node,pool);
    of_node_put(wanted);of_node_put(pool);
    if(!good || phys_to_dma(dev,(phys_addr_t)M085_K_BASE)!=M085_K_BASE ||
       phys_to_dma(dev,(phys_addr_t)(M085_K_BASE+M085_POOL_BYTES-1))!=M085_K_BASE+M085_POOL_BYTES-1 ||
       (dev->bus_dma_limit && dev->bus_dma_limit<M085_K_BASE+M085_POOL_BYTES-1))
        return false;
    i->board=M085_K_BOARD;i->node=M085_K_NODE;i->compatible=M085_K_COMPAT;
    i->pool_node=M085_K_POOL;i->pool_compatible="shared-dma-pool";
    i->csr_start=res->start;i->csr_bytes=resource_size(res);
    i->pool_phys=M085_K_BASE;i->pool_bytes=M085_POOL_BYTES;
    i->translated_bus=phys_to_dma(dev,(phys_addr_t)M085_K_BASE);
    i->resources=1;i->consumers=1;i->memory_regions=1;i->no_map=1;
    return true;
}
static inline int m085_k_live(void *ctx)
{
    struct m085_k_backend *b=ctx;
    struct device *d=&b->pdev->dev;
    if(!(b->held&(1U<<M085_P_LIFECYCLE)) ||
       b->gate->live(b->gate_ctx,d,!!(b->held&(1U<<M085_P_AUTHORITY)))!=1)
        return 0;
    if(b->dev && (b->dev!=d || d->of_node!=b->node || !device_is_registered(d) ||
       d->driver!=b->expected_driver || !d->dma_mask || d->dma_range_map ||
       device_iommu_mapped(d) || dev_is_dma_coherent(d) || pm_runtime_enabled(d)))
        return 0;
    if((b->held&(1U<<M085_P_MASKS)) &&
       (*d->dma_mask!=DMA_BIT_MASK(32) || d->coherent_dma_mask!=DMA_BIT_MASK(32)))return 0;
    if((b->held&(1U<<M085_P_POOL_ATTACH)) && (!b->attachment || d->dma_mem!=b->attachment))return 0;
    return 1;
}
static inline int m085_k_restore_masks(struct m085_k_backend *b)
{
    struct device *d=b->dev;
    int a=0,c=0;
    if(*d->dma_mask!=b->old_stream)a=dma_set_mask(d,b->old_stream);
    if(d->coherent_dma_mask!=b->old_coherent)c=dma_set_coherent_mask(d,b->old_coherent);
    return a || c || *d->dma_mask!=b->old_stream || d->coherent_dma_mask!=b->old_coherent ? -EIO:0;
}
static inline int m085_k_acquire(void *ctx,enum m085_power_stage s,
                                 struct m085_power_identity *i)
{
    struct m085_k_backend *b=ctx;
    struct device *d=&b->pdev->dev;
    int rc;
    if((unsigned int)s>=M085_P_STAGES || b->held!=((1U<<s)-1U))return -EIO;
    if(s!=M085_P_LIFECYCLE && !m085_k_live(b))return -EIO;
    switch(s){
    case M085_P_LIFECYCLE:
        rc=b->gate->claim(b->gate_ctx,d);
        if(rc)return rc;
        break;
    case M085_P_DEVICE:
        if(!m085_k_device_valid(b,i))return 1;
        b->dev=get_device(d);
        if(!b->dev)return 1;
        b->node=of_node_get(d->of_node);
        i->device=b->dev;
        if(!b->node)return -EIO;
        break;
    case M085_P_CSR_REGION:
        b->region=request_mem_region(i->csr_start,i->csr_bytes,"m08-m085-powered-owner");
        if(!b->region)return 1;
        break;
    case M085_P_CSR_MAP:
        b->csr=ioremap(i->csr_start,i->csr_bytes);
        if(!b->csr)return 1;
        i->csr=(void __force *)b->csr;
        break;
    case M085_P_MASKS:
        b->old_stream=*d->dma_mask;b->old_coherent=d->coherent_dma_mask;
        rc=dma_set_mask(d,DMA_BIT_MASK(32));
        if(!rc)rc=dma_set_coherent_mask(d,DMA_BIT_MASK(32));
        if(rc || *d->dma_mask!=DMA_BIT_MASK(32) || d->coherent_dma_mask!=DMA_BIT_MASK(32))
            return m085_k_restore_masks(b)?-EIO:1;
        i->stream_mask=*d->dma_mask;i->coherent_mask=d->coherent_dma_mask;
        break;
    case M085_P_POOL_ATTACH:
        if(d->dma_mem)return -EIO;
        rc=of_reserved_mem_device_init_by_idx(d,b->node,0);
        if(rc)return d->dma_mem?-EIO:1;
        b->attachment=d->dma_mem;
        /* v6.8 can return success without propagating assignment failure. */
        if(!b->attachment)return -EIO;
        i->attached=1;
        break;
    case M085_P_ALLOCATION:
        if(d->dma_mem!=b->attachment || !b->attachment)return -EIO;
        b->cpu=dma_alloc_coherent(d,M085_POOL_BYTES,&b->handle,GFP_KERNEL);
        if(!b->cpu)return 1;
        i->cpu=b->cpu;i->dma_device=d;i->dma_handle=b->handle;i->allocation_bytes=M085_POOL_BYTES;
        break;
    case M085_P_AUTHORITY:
        if(!m085_pool_bus_valid(M085_K_BASE,b->handle,M085_POOL_BYTES,1))return -EIO;
        rc=b->gate->arm(b->gate_ctx,d,b->handle,M085_POOL_BYTES);
        if(rc)return rc;
        i->authority_epoch=1;
        break;
    default:return -EIO;
    }
    b->held|=1U<<s;
    return 0;
}
/* Independent defense at the real cleanup boundary, even if a caller
 * bypasses the portable state machine. The exact objects, not a snapshot,
 * are released. No cleanup on uncertain authority or possible exposure. */
static inline int m085_k_release(void *ctx,enum m085_power_stage s)
{
    struct m085_k_backend *b=ctx;
    struct device *d=&b->pdev->dev;
    if((unsigned int)s>=M085_P_STAGES || b->session->owner.ever_exposed ||
       b->session->adapter.session.ever_shared || b->session->owner.lost ||
       b->held!=((1U<<(s+1))-1U) || !m085_k_live(b))return -EIO;
    switch(s){
    case M085_P_AUTHORITY:
        if(b->gate->revoke(b->gate_ctx,d))return -EIO;
        break;
    case M085_P_ALLOCATION:
        dma_free_coherent(d,M085_POOL_BYTES,b->cpu,b->handle);b->cpu=NULL;
        break;
    case M085_P_POOL_ATTACH:
        of_reserved_mem_device_release(d);
        if(d->dma_mem)return -EIO;
        b->attachment=NULL;
        break;
    case M085_P_MASKS:
        if(m085_k_restore_masks(b))return -EIO;
        break;
    case M085_P_CSR_MAP:
        iounmap(b->csr);b->csr=NULL;
        break;
    case M085_P_CSR_REGION:
        release_mem_region(0xa4000000ULL,0x1000ULL);b->region=NULL;
        break;
    case M085_P_DEVICE:
        of_node_put(b->node);b->node=NULL;put_device(b->dev);b->dev=NULL;
        break;
    case M085_P_LIFECYCLE:
        if(b->gate->release(b->gate_ctx,d))return -EIO;
        break;
    default:return -EIO;
    }
    b->held&=~(1U<<s);
    return 0;
}
static const struct m085_power_ops m085_k_power={m085_k_acquire,m085_k_release,m085_k_live};

static inline int m085_k_read(void *ctx,unsigned int off,m085_u32 *v)
{
    struct m085_k_backend *b=ctx;
    if(!b->csr || !m085_power_can_io(&b->session->owner) || !v || off>0xffc || (off&3))return -EIO;
    switch(off){
    case 0:case 4:case 8:case 12:case 0x30:case 0x34:break;
    default:return -EIO;
    }
    *v=readl((u8 __iomem *)b->csr+off);return 0;
}
static inline int m085_k_write(void *ctx,unsigned int off,m085_u32 v)
{
    struct m085_k_backend *b=ctx;
    if(!b->csr || !b->session->owner.ever_exposed ||
       !b->session->adapter.session.ever_shared || !b->session->adapter.prepared ||
       b->session->adapter.session.state!=M085_EXPOSED || !m085_power_can_io(&b->session->owner) ||
       off>0xffc || (off&3))return -EIO;
    switch(off){
    case 0x10:if(v!=(m085_u32)b->handle)return -EIO;break;
    case 0x14:if(v)return -EIO;break;
    case 0x18:if(v!=M085_POOL_BYTES)return -EIO;break;
    case 0x1c:if(v!=1)return -EIO;break;
    case 0x20:if(v!=1 && v!=2)return -EIO;break;
    case 0x24:if(v!=0 && v!=6)return -EIO;break;
    case 0x28:if(v)return -EIO;break;
    case 0x2c:if(v<1 || v>3)return -EIO;break;
    default:return -EIO;
    }
    writel(v,(u8 __iomem *)b->csr+off);return 0;
}
static inline void m085_k_publish(void *ctx){(void)ctx;dma_wmb();}
static inline void m085_k_consume(void *ctx){(void)ctx;dma_rmb();}
static inline int m085_k_expired(void *ctx)
{
    struct m085_k_backend *b=ctx;
    return ktime_compare(ktime_get(),b->deadline)>=0;
}
static inline int m085_k_pause(void *ctx)
{
    if(m085_k_expired(ctx))return -EIO;
    usleep_range(50,100);return m085_k_expired(ctx)?-EIO:0;
}
static const struct m085_commission_io m085_k_io={m085_k_read,m085_k_write,
    m085_k_publish,m085_k_consume,m085_k_expired,m085_k_pause};
#endif
