/* Real full adapter and powered lifetime with simulated hardware callbacks.
 * Golden answers are never supplied to this C fixture. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m08_m085_powered_full.h"
#include "m08_m085_full_static_capture.h"
static unsigned char input[65536],pool[65536],output[M085_COMMISSION_OUTPUT];
struct sim {
    struct m085_powered_commission *c;
    unsigned writes,held,released,grant,count,op,slot,tick,busy,stop,fail,loss,expire;
    unsigned trace;
};
static int acquire(void *p,enum m085_power_stage s,struct m085_power_identity *i)
{
    struct sim *b=p;
    assert(b->held==((1U<<s)-1U));b->held|=1U<<s;
    if(s==M085_P_DEVICE){
        i->board="xlnx,zynqmp-sk-kv260-rev2";i->node="/axi/m085@a4000000";
        i->compatible="thesis,m08-m085-powered-owner";i->pool_node="/reserved-memory/m085-ddr-pool@7fef0000";
        i->pool_compatible="shared-dma-pool";i->memory_regions=1;i->device=b;i->resources=1;
        i->csr_start=0xa4000000;i->csr_bytes=4096;i->pool_phys=0x7fef0000;i->pool_bytes=65536;
        i->consumers=1;i->no_map=1;i->translated_bus=0x7fef0000;
    }
    if(s==M085_P_CSR_MAP)i->csr=b;
    if(s==M085_P_MASKS)i->stream_mask=i->coherent_mask=0xffffffff;
    if(s==M085_P_POOL_ATTACH)i->attached=1;
    if(s==M085_P_ALLOCATION){i->cpu=pool;i->dma_device=b;i->dma_handle=M085_OBSERVED_BUS;i->allocation_bytes=sizeof pool;}
    if(s==M085_P_AUTHORITY)i->authority_epoch=1;
    return 0;
}
static int release(void *p,enum m085_power_stage s)
{
    struct sim *b=p;
    assert(!b->c->owner.ever_exposed && (b->held>>s)==1U);
    b->held&=~(1U<<s);b->released++;return 0;
}
static int live(void *p){return !((struct sim *)p)->loss;}
static int read32(void *p,unsigned off,m085_u32 *v)
{
    struct sim *b=p;
    switch(off){
    case 0:*v=M085_CAP;break;
    case 4:*v=M085_ABI;break;
    case 8:*v=b->grant==2?0x82:b->grant==1?0x41:0x40;break;
    case 12:*v=0x0e;break;
    case 0x30:*v=b->op?(b->op<<6)|(b->busy?1:2):0;break;
    case 0x34:*v=b->count;break;
    default:return -1;
    }
    return 0;
}
static int write32(void *p,unsigned off,m085_u32 v)
{
    struct sim *b=p;unsigned i=b->count/3U;
    assert(b->c->owner.ever_exposed && b->c->owner.held==M085_P_ALL && !b->stop);
    b->writes++;
    if(b->trace)printf("%03x%08x\n",off,v);
    switch(off){
    case 0x10:assert(v==M085_OBSERVED_BUS && !memcmp(pool,input,sizeof pool));break;
    case 0x14:assert(!v);break;
    case 0x18:assert(v==65536);break;
    case 0x1c:assert(v==1);break;
    case 0x20:if(v==1){assert(!b->grant);b->grant=1;}
              else{assert(v==2 && b->count==75);b->stop=1;}break;
    case 0x24:b->slot=v;break;
    case 0x28:b->tick=v;break;
    case 0x2c:
        assert(b->grant==2 && !b->busy && v==b->count%3U+1U);
        assert(b->slot==(i? (i-1U)%6U:6U));
        assert(b->tick==(v==2||!i?0U:(i-1U)/6U));
        assert(pool[b->slot*256+252]==(i?(i-1U)/6U:0U));
        b->op=v;b->busy=1;break;
    default:return -1;
    }
    return b->writes==b->fail?-1:0; /* possibly accepted */
}
static void publish(void *p){(void)p;}
static void consume(void *p){assert(!((struct sim *)p)->busy);}
static int expired(void *p){return ((struct sim *)p)->expire;}
static int pause_sim(void *p)
{
    struct sim *b=p;
    if(b->grant==1)b->grant=2;
    if(b->busy){b->busy=0;b->count++;if(b->op==3 && b->slot!=6)pool[b->slot*256]^=0x55;}
    return 0;
}
static const struct m085_power_ops power={acquire,release,live};
static const struct m085_commission_io io={read32,write32,publish,consume,expired,pause_sim};
static void one(unsigned fail,unsigned trace,unsigned expire)
{
    struct m085_powered_commission c={0};
    struct sim b={.c=&c,.fail=fail,.trace=trace,.expire=expire};
    memset(pool,0,sizeof pool);memset(output,0,sizeof output);
    int rc=m085_powered_commission_once(&c,&power,&io,&b,input,sizeof input,output,sizeof output);
    if(!fail && !expire){
        assert(!rc && b.writes==231 && b.count==75 && b.stop);
        assert(c.owner.state==M085_P_RETAIN_SUCCESS && c.adapter.captured==25);
        assert(m085_capture_ready(&c,output));
        assert(!memcmp(output,input+1536,256));
        assert(!memcmp(output+6400,pool,65536));
        assert(!memcmp(pool+1792,input+1792,65536-1792));
        for(unsigned slot=0;slot<6;slot++)assert(pool[slot*256+252]==3);
        char last[2];assert(m085_capture_copy(output,last,71935,2)==1);
        assert(m085_capture_copy(output,last,71936,2)==0);
    }else{
        assert(rc && !c.adapter.output_valid && !m085_capture_ready(&c,output));
        if(fail)assert(b.writes==fail && c.owner.state==M085_P_RETAIN_FAULT);
        else assert(!b.writes && c.owner.state==M085_P_CLOSED && b.released==8);
    }
    if(!expire)assert(c.owner.ever_exposed && b.held==M085_P_ALL && !b.released);
    unsigned w=b.writes;
    assert(m085_powered_commission_once(&c,&power,&io,&b,input,sizeof input,output,sizeof output));
    assert(b.writes==w);
}
int main(void)
{
    for(unsigned i=0;i<sizeof input;i++)input[i]=(unsigned char)(i^0xa5U);
    for(unsigned i=0;i<7;i++)memset(input+i*256+252,0,4);
    one(0,1,0);
    for(unsigned i=1;i<=231;i++)one(i,0,0);
    one(0,0,1);
    return 0;
}
