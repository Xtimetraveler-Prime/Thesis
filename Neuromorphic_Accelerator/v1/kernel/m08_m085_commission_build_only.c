// SPDX-License-Identifier: GPL-2.0-only
/*
 * BUILD ONLY: compiled kernel I/O backend for the bounded commissioning
 * sequence. No probe, device registration, mapping, allocation or release.
 * No callers. Loading explicitly fails. A future independently reviewed
 * lifetime owner must supply exclusive protected resource + coherent DMA
 * mapping and keep both across success and fault. No flag here establishes
 * that authority. Do not install or load.
 */
#include <linux/module.h>
#include <linux/io.h>
#include <linux/dma-mapping.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include "m08_m085_commission_adapter.h"

struct m085_kernel_backend {
    void __iomem *csr;
    ktime_t deadline;
};
static int m085_kr(void *p,unsigned int off,m085_u32 *v)
{
    struct m085_kernel_backend *b=p;
    *v=readl((u8 __iomem *)b->csr+off);
    return 0;
}
static int m085_kw(void *p,unsigned int off,m085_u32 v)
{
    struct m085_kernel_backend *b=p;
    writel(v,(u8 __iomem *)b->csr+off);
    return 0;
}
static void m085_publish(void *p){ (void)p; dma_wmb(); }
static void m085_consume(void *p){ (void)p; dma_rmb(); }
static int m085_expired(void *p)
{
    struct m085_kernel_backend *b=p;
    return ktime_compare(ktime_get(),b->deadline)>=0;
}
static int m085_pause(void *p)
{
    if(m085_expired(p))return -1;
    usleep_range(50,100);
    return m085_expired(p)?-1:0;
}
static const struct m085_commission_io m085_kernel_io={
    m085_kr,m085_kw,m085_publish,m085_consume,m085_expired,m085_pause
};
/* Kept in the compiled object to typecheck real Linux APIs. Unreachable
 * from module initialization; no exported symbol or device entry point.
 * No claim that readl can time out if an AXI route hangs. */
static int __used m085_compile_adapter(struct m085_commission_adapter *a,
    struct m085_kernel_backend *b,m085_u64 start,m085_u64 length,m085_u64 handle)
{
    if(!a || !b || !b->csr)return -EINVAL;
    a->io=&m085_kernel_io;
    a->backend=b;
    b->deadline=ktime_add_ms(ktime_get(),5000);
    return m085_commission_adapter_once(a,start,length,handle);
}
static int __init m085_commission_init(void)
{
    pr_err("M08.5 commissioning BUILD ONLY: load prohibited\n");
    return -EPERM;
}
module_init(m085_commission_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("M08.5 bounded commissioning adapter BUILD ONLY; load refused");
