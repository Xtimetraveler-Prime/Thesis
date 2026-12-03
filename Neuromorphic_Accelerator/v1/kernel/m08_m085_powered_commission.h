/* SPDX-License-Identifier: MIT
 * Nondeployable glue to the unchanged bounded commissioning adapter.
 * No production platform backend, registration, MMIO mapping or allocation.
 */
#ifndef M08_M085_POWERED_COMMISSION_H
#define M08_M085_POWERED_COMMISSION_H
#include "m08_m085_powered_owner.h"
#include "m08_m085_commission_adapter.h"

struct m085_powered_commission {
    struct m085_power_owner owner;
    struct m085_commission_adapter adapter;
    const struct m085_commission_io *io;
    void *backend;
};
static inline int m085_pc_read(void *p,unsigned int off,m085_u32 *v)
{
    struct m085_powered_commission *c=p;
    return !m085_power_can_io(&c->owner) || c->io->read32(c->backend,off,v) ? -1:0;
}
static inline int m085_pc_write(void *p,unsigned int off,m085_u32 v)
{
    struct m085_powered_commission *c=p;
    if(!c->adapter.session.ever_shared || c->adapter.session.state!=M085_EXPOSED ||
       !c->adapter.prepared)return -1;
    if(c->owner.state==M085_P_READY){
        if(off!=0x10 || v!=(m085_u32)c->owner.id.dma_handle ||
           m085_power_expose(&c->owner))return -1;
    }
    if(c->owner.state!=M085_P_EXPOSED || !m085_power_can_io(&c->owner))return -1;
    return c->io->write32(c->backend,off,v);
}
static inline void m085_pc_publish(void *p)
{
    struct m085_powered_commission *c=p;
    if(m085_power_can_io(&c->owner))c->io->publish(c->backend);
}
static inline void m085_pc_consume(void *p)
{
    struct m085_powered_commission *c=p;
    if(m085_power_can_io(&c->owner))c->io->consume(c->backend);
}
static inline int m085_pc_expired(void *p)
{
    struct m085_powered_commission *c=p;
    return !m085_power_can_io(&c->owner) || c->io->expired(c->backend);
}
static inline int m085_pc_pause(void *p)
{
    struct m085_powered_commission *c=p;
    return !m085_power_can_io(&c->owner) || c->io->pause(c->backend);
}
/* Private built-in backend must serialize the singleton, validate all actual
 * Linux resources and enforce lifecycle. Test callbacks cannot prove these.
 * The lifetime decision is independent of STOP, capture validity and errno. */
static inline int m085_powered_commission_once(struct m085_powered_commission *c,
    const struct m085_power_ops *power, const struct m085_commission_io *io,
    void *backend,const unsigned char *input,unsigned int input_bytes,
    unsigned char *output,unsigned int output_bytes)
{
    static const struct m085_commission_io guarded={m085_pc_read,m085_pc_write,
        m085_pc_publish,m085_pc_consume,m085_pc_expired,m085_pc_pause};
    int rc;
    if(!c || c->owner.state!=M085_P_NEW)return -1;
    if(!io || !io->read32 || !io->write32 || !io->publish || !io->consume ||
       !io->expired || !io->pause){c->owner.state=M085_P_CLOSED;return -1;}
    if(m085_power_begin(&c->owner,power,backend))return -1;
    c->io=io;c->backend=backend;
    c->adapter.io=&guarded;c->adapter.backend=c;
    c->adapter.pool=c->owner.id.cpu;c->adapter.pool_bytes=(unsigned int)c->owner.id.allocation_bytes;
    c->adapter.input=input;c->adapter.input_bytes=input_bytes;
    c->adapter.output=output;c->adapter.output_bytes=output_bytes;
    rc=m085_commission_adapter_once(&c->adapter,c->owner.id.csr_start,
        c->owner.id.csr_bytes,c->owner.id.dma_handle);
    /* The adapter may mark shared before a deadline prevents the first
     * backend write. Conservatively retain even then. */
    if(c->adapter.session.ever_shared && c->owner.state==M085_P_READY)
        (void)m085_power_expose(&c->owner);
    rc=m085_power_finish(&c->owner,!rc && c->adapter.output_valid);
    if(rc)c->adapter.output_valid=0;
    return rc;
}
#endif
