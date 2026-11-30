/* SPDX-License-Identifier: MIT
 * Source-only exact-size buffer adapter. No allocation, mapping, authority,
 * release or user API. The future lifetime owner supplies disjoint buffers
 * and an independently protected, ordered MMIO backend. Expiry checks cannot
 * interrupt a CPU MMIO access that never returns.
 */
#ifndef M08_M085_COMMISSION_ADAPTER_H
#define M08_M085_COMMISSION_ADAPTER_H
#include "m08_m085_commission_session.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif
#define M085_COMMISSION_POOL 65536U
#define M085_COMMISSION_PAGE 256U
#define M085_COMMISSION_OUTPUT (M085_COMMISSION_POOL+2U*M085_COMMISSION_PAGE)

struct m085_commission_io {
    int (*read32)(void *, unsigned int, m085_u32 *);
    int (*write32)(void *, unsigned int, m085_u32);
    void (*publish)(void *); /* CPU stores before device access */
    void (*consume)(void *); /* observed completion before CPU reads */
    int (*expired)(void *);
    int (*pause)(void *);
};

struct m085_commission_adapter {
    struct m085_session session;
    const struct m085_commission_io *io;
    void *backend;
    unsigned char *pool;
    const unsigned char *input;
    unsigned char *output;
    unsigned int pool_bytes,input_bytes,output_bytes;
    unsigned int prepared, ticks, captured, output_valid;
};

static inline int m085_ca_live(struct m085_commission_adapter *a)
{
    return a && a->io && !a->io->expired(a->backend);
}
static inline int m085_ca_read(void *ctx,unsigned int off,m085_u32 *v)
{
    struct m085_commission_adapter *a=ctx;
    if (!m085_ca_live(a) || !v) return -1;
    switch(off) {
    case 0: case 4: case 8: case 12: case 0x30: case 0x34: break;
    default: return -1;
    }
    return a->io->read32(a->backend,off,v) || !m085_ca_live(a) ? -1 : 0;
}
static inline int m085_ca_write(void *ctx,unsigned int off,m085_u32 v)
{
    struct m085_commission_adapter *a=ctx;
    if (!m085_ca_live(a) || !a->prepared || !a->session.ever_shared ||
        a->session.state!=M085_EXPOSED) return -1;
    switch(off) {
    case 0x10: if(v!=(m085_u32)M085_OBSERVED_BUS)return -1;break;
    case 0x14: if(v!=0)return -1;break;
    case 0x18: if(v!=M085_COMMISSION_POOL)return -1;break;
    case 0x1c: if(v!=1)return -1;break;
    case 0x20: if(v!=1 && v!=2)return -1;break;
    case 0x24: if(v!=0 && v!=6)return -1;break;
    case 0x28: if(v!=0)return -1;break;
    case 0x2c: if(v<1 || v>3)return -1;break;
    default: return -1;
    }
    a->io->publish(a->backend);
    return a->io->write32(a->backend,off,v) || !m085_ca_live(a) ? -1 : 0;
}
static inline int m085_ca_prepare(void *ctx)
{
    struct m085_commission_adapter *a=ctx;
    if (!m085_ca_live(a) || a->prepared || a->session.ever_shared) return -1;
    memcpy(a->pool,a->input,M085_COMMISSION_POOL);
    a->io->publish(a->backend);
    a->prepared=1;
    return 0;
}
static inline int m085_ca_tick(void *ctx,unsigned int slot,unsigned int tick)
{
    struct m085_commission_adapter *a=ctx;
    if (!m085_ca_live(a) || !a->session.ever_shared || !a->prepared ||
        a->ticks>=2 || a->captured!=a->ticks ||
        a->session.commands!=3*a->ticks || tick!=0 ||
        slot!=(a->ticks==0?6U:0U))return -1;
    /* Both original page headers already specify tick zero. No CPU
     * mutation of shared pages after first descriptor exposure. */
    a->ticks++;
    return 0;
}
static inline int m085_ca_capture(void *ctx,unsigned int index,unsigned int slot,unsigned int tick)
{
    struct m085_commission_adapter *a=ctx;
    if (!m085_ca_live(a) || !a->session.ever_shared || index>=2 ||
        index!=a->captured || tick!=0 || slot!=(index==0?6U:0U) ||
        a->ticks!=index+1 || a->session.commands!=3*(index+1))return -1;
    a->io->consume(a->backend);
    memcpy(a->output+index*M085_COMMISSION_PAGE,
           a->pool+slot*M085_COMMISSION_PAGE,M085_COMMISSION_PAGE);
    a->captured++;
    return m085_ca_live(a)?0:-1;
}
static inline int m085_ca_pause(void *ctx)
{
    struct m085_commission_adapter *a=ctx;
    return !m085_ca_live(a) || a->io->pause(a->backend) || !m085_ca_live(a);
}
/* Compare flat kernel/host virtual buffer ranges without end overflow.
 * The lifetime owner still must ensure no distinct mappings alias DMA RAM. */
static inline int m085_ca_disjoint(const void *p,unsigned int pn,
                                   const void *q,unsigned int qn)
{
    unsigned long x=(unsigned long)p,y=(unsigned long)q;
    return x<y ? y-x>=pn : x-y>=qn;
}
static inline int m085_commission_adapter_once(struct m085_commission_adapter *a,
    m085_u64 start,m085_u64 length,m085_u64 handle)
{
    static const struct m085_session_ops ops={
        m085_ca_read,m085_ca_write,m085_ca_prepare,m085_ca_tick,
        m085_ca_capture,m085_ca_pause
    };
    if (!a || a->session.state!=M085_NEW || a->session.ever_shared ||
        a->prepared || a->ticks || a->captured || a->output_valid)return -1;
    if (!a->io || !a->io->read32 || !a->io->write32 || !a->io->publish ||
        !a->io->consume || !a->io->expired || !a->io->pause ||
        !a->pool || !a->input || !a->output ||
        !m085_ca_disjoint(a->pool,M085_COMMISSION_POOL,a->input,M085_COMMISSION_POOL) ||
        !m085_ca_disjoint(a->pool,M085_COMMISSION_POOL,a->output,M085_COMMISSION_OUTPUT) ||
        !m085_ca_disjoint(a->input,M085_COMMISSION_POOL,a->output,M085_COMMISSION_OUTPUT) ||
        a->pool_bytes!=M085_COMMISSION_POOL || a->input_bytes!=M085_COMMISSION_POOL ||
        a->output_bytes!=M085_COMMISSION_OUTPUT ||
        !m085_mmio_resource_valid(start,length) || !m085_ca_live(a))
        return m085_fail(&a->session);
    if(m085_commission_once(&a->session,&ops,a,handle,a->pool_bytes,1))
        return -1;
    /* Only after all six commands and STOP write. Not drain proof. No
     * free, reuse, reset or retry; lifetime owner retains entire mapping.
     * This copy is evidence, not authorization. */
    if(!m085_ca_live(a) || a->captured!=2)return m085_fail(&a->session);
    a->io->consume(a->backend);
    memcpy(a->output+2*M085_COMMISSION_PAGE,a->pool,M085_COMMISSION_POOL);
    if(!m085_ca_live(a))return m085_fail(&a->session);
    a->output_valid=1;
    return 0;
}
#endif
