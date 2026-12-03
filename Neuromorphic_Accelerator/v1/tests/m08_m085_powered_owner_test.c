/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdio.h>
#include "m08_m085_powered_owner.h"
struct sim { int fail, uncertain, release_fail, loss, bad; unsigned acquired,released; };
static int dev, csr, cpu;
static int acquire(void *ctx,enum m085_power_stage s,struct m085_power_identity *i)
{
    struct sim *b=ctx;
    assert(b->acquired==((1U<<s)-1U));
    if((int)s==b->fail)return 1;
    b->acquired|=1U<<s;
    if((int)s==b->uncertain)return -1;
    if(s==M085_P_DEVICE){
        i->board="xlnx,zynqmp-sk-kv260-rev2";i->node="/axi/m085@a4000000";
        i->compatible="thesis,m08-m085-powered-owner";i->pool_node="/reserved-memory/m085-ddr-pool@7fef0000";
        i->pool_compatible="shared-dma-pool";i->memory_regions=1;
        i->device=&dev;i->resources=1;i->csr_start=0xa4000000;i->csr_bytes=4096;
        i->pool_phys=0x7fef0000;i->pool_bytes=65536;i->consumers=1;i->no_map=1;
        i->translated_bus=0x7fef0000;
        switch(b->bad){
        case 1:i->board="wrong";break;case 2:i->node="wrong";break;
        case 3:i->compatible="thesis,m08-m085-pool-check";break;case 4:i->pool_node="wrong";break;
        case 5:i->device=NULL;break;case 6:i->resources=2;break;case 7:i->csr_start++;break;
        case 8:i->csr_bytes--;break;case 9:i->pool_phys++;break;case 10:i->pool_bytes--;break;
        case 11:i->consumers=2;break;case 12:i->no_map=0;break;case 13:i->reusable=1;break;
        case 14:i->default_pool=1;break;case 15:i->iommu=1;break;case 16:i->dma_coherent=1;break;
        case 17:i->translated_bus++;break;
        case 26:i->pool_compatible="wrong";break;case 27:i->memory_regions=2;break;
        }
    }
    if(s==M085_P_CSR_MAP)i->csr=b->bad==18?NULL:&csr;
    if(s==M085_P_MASKS){i->stream_mask=b->bad==19?0x7fffffff:0xffffffff;
        i->coherent_mask=b->bad==20?0x7fffffff:0xffffffff;}
    if(s==M085_P_POOL_ATTACH)i->attached=b->bad==21?0:1;
    if(s==M085_P_ALLOCATION){i->cpu=b->bad==22?NULL:&cpu;i->dma_device=b->bad==23?&csr:&dev;
        i->dma_handle=b->bad==24?0x7fee0000:0x7fef0000;i->allocation_bytes=b->bad==25?1792:65536;}
    if(s==M085_P_AUTHORITY)i->authority_epoch=b->bad==30?2:1;
    if(s==M085_P_MASKS && b->bad==28)i->device=&csr;
    if(s==M085_P_POOL_ATTACH && b->bad==29)i->csr=&cpu;
    return 0;
}
static int release(void *ctx,enum m085_power_stage s)
{
    struct sim *b=ctx;
    assert((b->acquired&~b->released)>>s==1);
    if((int)s==b->release_fail)return -1;
    b->released|=1U<<s;return 0;
}
static int live(void *ctx){struct sim *b=ctx;return !b->loss;}
static const struct m085_power_ops ops={acquire,release,live};
static struct sim fresh(void){return (struct sim){.fail=-1,.uncertain=-1,.release_fail=-1};}
static void no_retry(struct m085_power_owner *o,struct sim *b){
    unsigned a=b->acquired,r=b->released;
    assert(m085_power_begin(o,&ops,b));assert(m085_power_expose(o));assert(m085_power_finish(o,1));
    assert(!m085_power_can_io(o));assert(a==b->acquired && r==b->released);
}
int main(void){
    int s,mode;unsigned cases=0;
    for(s=0;s<M085_P_STAGES;s++){
        struct m085_power_owner o={0};struct sim b=fresh();b.fail=s;
        assert(m085_power_begin(&o,&ops,&b));assert(o.state==M085_P_CLOSED && !o.held);
        assert(b.acquired==b.released && !o.ever_exposed);no_retry(&o,&b);cases++;
    }
    for(s=0;s<M085_P_STAGES;s++){
        struct m085_power_owner o={0};struct sim b=fresh();b.uncertain=s;
        assert(m085_power_begin(&o,&ops,&b));assert(o.state==M085_P_RETAIN_FAULT && o.lost);
        assert(o.held==((1U<<(s+1))-1U) && !b.released);no_retry(&o,&b);cases++;
    }
    for(s=0;s<M085_P_STAGES;s++){
        struct m085_power_owner o={0};struct sim b=fresh();b.release_fail=s;
        assert(!m085_power_begin(&o,&ops,&b));assert(m085_power_finish(&o,0));
        assert(o.state==M085_P_RETAIN_FAULT && o.held==((1U<<(s+1))-1U));no_retry(&o,&b);cases++;
    }
    for(s=1;s<=27;s++){
        struct m085_power_owner o={0};struct sim b=fresh();b.bad=s;
        assert(m085_power_begin(&o,&ops,&b));assert(o.state==M085_P_CLOSED && !o.held);
        assert(b.acquired==b.released);no_retry(&o,&b);cases++;
    }
    for(s=28;s<=29;s++){
        struct m085_power_owner o={0};struct sim b=fresh();b.bad=s;
        assert(m085_power_begin(&o,&ops,&b));assert(o.state==M085_P_RETAIN_FAULT && o.lost);
        assert(o.held==b.acquired && !b.released);no_retry(&o,&b);cases++;
    }
    {struct m085_power_owner o={0};struct sim b=fresh();b.bad=30;
     assert(m085_power_begin(&o,&ops,&b));assert(o.state==M085_P_CLOSED && b.acquired==b.released);
     no_retry(&o,&b);cases++;}
    for(mode=0;mode<5;mode++){
        struct m085_power_owner o={0};struct sim b=fresh();
        assert(!m085_power_begin(&o,&ops,&b));assert(m085_power_begin(&o,&ops,&b));
        if(mode==3)b.loss=1;
        assert(m085_power_expose(&o)==(mode==3?-1:0));assert(o.ever_exposed);
        assert(m085_power_expose(&o));
        if(mode==4)b.loss=1;
        assert(m085_power_finish(&o,mode==0||mode==4)==(mode==0?0:-1));
        assert(o.state==(mode==0?M085_P_RETAIN_SUCCESS:M085_P_RETAIN_FAULT));
        assert(o.held==M085_P_ALL && !b.released);no_retry(&o,&b);cases++;
    }
    {struct m085_power_owner o={0};struct sim b=fresh();
     assert(!m085_power_begin(&o,&ops,&b));b.loss=1;assert(!m085_power_can_io(&o));b.loss=0;
     assert(!m085_power_can_io(&o));assert(m085_power_finish(&o,0));assert(o.lost && !b.released);
     no_retry(&o,&b);cases++;}
    printf("M085_POWERED_OWNER_PASS cases=%u\n",cases);return 0;
}
