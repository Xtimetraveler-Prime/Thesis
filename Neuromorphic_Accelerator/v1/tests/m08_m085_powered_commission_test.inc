/* SPDX-License-Identifier: MIT
 * Appended to the unchanged existing commissioning C bus fixture (main
 * renamed by test driver). All hardware and platform callbacks simulated.
 */
#include "m08_m085_powered_commission.h"
struct powered_sim {
    struct sim bus; /* existing C bus fixture; first member */
    struct m085_powered_commission *c;
    unsigned held, released, fail_write, loss_write, expiry_before, loss;
};
static int p_acquire(void *p,enum m085_power_stage s,struct m085_power_identity *i)
{
    struct powered_sim *b=p;
    assert(b->held==((1U<<s)-1U));b->held|=1U<<s;
    if(s==M085_P_DEVICE){
        i->board="xlnx,zynqmp-sk-kv260-rev2";i->node="/axi/m085@a4000000";
        i->compatible="thesis,m08-m085-powered-owner";i->pool_node="/reserved-memory/m085-ddr-pool@7fef0000";
        i->pool_compatible="shared-dma-pool";i->memory_regions=1;
        i->device=b;i->resources=1;i->csr_start=0xa4000000;i->csr_bytes=4096;
        i->pool_phys=0x7fef0000;i->pool_bytes=65536;i->consumers=1;i->no_map=1;
        i->translated_bus=0x7fef0000;
    }
    if(s==M085_P_CSR_MAP)i->csr=&b->bus;
    if(s==M085_P_MASKS)i->stream_mask=i->coherent_mask=0xffffffff;
    if(s==M085_P_POOL_ATTACH)i->attached=1;
    if(s==M085_P_ALLOCATION){i->cpu=pool;i->dma_device=b;i->dma_handle=M085_OBSERVED_BUS;i->allocation_bytes=sizeof pool;}
    if(s==M085_P_AUTHORITY)i->authority_epoch=1;
    return 0;
}
static int p_release(void *p,enum m085_power_stage s)
{
    struct powered_sim *b=p;
    assert(!b->c->owner.ever_exposed && (b->held>>s)==1);
    b->held&=~(1U<<s);b->released|=1U<<s;return 0;
}
static int p_live(void *p){return !((struct powered_sim *)p)->loss;}
static int p_wr(void *p,unsigned off,m085_u32 v)
{
    struct powered_sim *b=p;
    assert(b->c->owner.ever_exposed && b->c->owner.state==M085_P_EXPOSED);
    assert(b->held==M085_P_ALL && b->c->owner.held==M085_P_ALL);
    int rc=wr(&b->bus,off,v); /* failure may FOLLOW an accepted write */
    if(b->loss_write && b->bus.writes==b->loss_write)b->loss=1;
    return rc || (b->fail_write && b->bus.writes==b->fail_write) ? -1:0;
}
static int p_expired(void *p){
    struct powered_sim *b=p;
    return expired(&b->bus) || (b->expiry_before && b->c->adapter.session.ever_shared && !b->bus.writes);
}
static const struct m085_power_ops p_ops={p_acquire,p_release,p_live};
static const struct m085_commission_io p_io={rd,p_wr,publish,consume,p_expired,pause_sim};
static void p_case(unsigned mode,unsigned fail_write,unsigned loss_write,unsigned expiry_before)
{
    struct m085_powered_commission c={0};
    struct powered_sim b={.c=&c,.fail_write=fail_write,.loss_write=loss_write,.expiry_before=expiry_before};
    b.bus.a=&c.adapter;b.bus.mode=mode?mode:12;
    if(mode==9)b.bus.expired=1;
    memset(pool,0,sizeof pool);memset(output,0,sizeof output);
    int rc=m085_powered_commission_once(&c,&p_ops,&p_io,&b,input,sizeof input,output,sizeof output);
    unsigned pre=(mode==1||mode==9);
    unsigned good=(!mode && !fail_write && !loss_write && !expiry_before);
    if(good){assert(!rc && c.adapter.output_valid && b.bus.writes==24 && b.bus.stopped);}
    else{assert(rc && !c.adapter.output_valid);}
    if(pre){assert(!c.owner.ever_exposed && !b.bus.writes && c.owner.state==M085_P_CLOSED);
        assert(!b.held && b.released==M085_P_ALL);}
    else{assert(c.owner.ever_exposed && c.owner.held==M085_P_ALL && b.held==M085_P_ALL && !b.released);
        assert(c.owner.state==(good?M085_P_RETAIN_SUCCESS:M085_P_RETAIN_FAULT));}
    if(fail_write)assert(b.bus.writes==fail_write);
    if(loss_write)assert(b.bus.writes==loss_write);
    if(expiry_before)assert(!b.bus.writes);
    unsigned writes=b.bus.writes;
    assert(m085_powered_commission_once(&c,&p_ops,&p_io,&b,input,sizeof input,output,sizeof output));
    assert(b.bus.writes==writes);
}
int main(void){
    unsigned i;for(i=0;i<sizeof input;i++)input[i]=(unsigned char)(i^0xA5U);
    p_case(0,0,0,0);
    for(i=1;i<=24;i++)p_case(0,i,0,0);
    for(i=1;i<=24;i++)p_case(0,0,i,0);
    p_case(1,0,0,0);p_case(3,0,0,0);p_case(4,0,0,0);
    p_case(5,0,0,0);p_case(8,0,0,0);p_case(9,0,0,0);
    p_case(0,0,0,1);
    puts("M085_POWERED_COMMISSION_PASS cases=56");return 0;
}
