/* SPDX-License-Identifier: GPL-2.0-only
 * Real backend code against explicitly simulated Linux APIs. No kernel, PL,
 * firmware or DMA execution. Deliberately model failures after partial effects.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#define __iomem
#define __force
#define IORESOURCE_MEM 1
#define GFP_KERNEL 0
#define DMA_BIT_MASK(n) ((1ULL<<(n))-1ULL)
typedef uint64_t u64;
typedef uint64_t dma_addr_t;
typedef uint64_t phys_addr_t;
typedef uint8_t u8;
typedef int64_t ktime_t;
struct device_node { int id, refs; };
struct device_driver { int id; };
struct dma_coherent_mem { int id; };
struct device {
    struct device_node *of_node;
    struct device_driver *driver;
    u64 *dma_mask, coherent_dma_mask, bus_dma_limit;
    struct dma_coherent_mem *dma_mem;
    void *dma_range_map;
    int registered, iommu, coherent, runtime, refs;
};
struct platform_device { struct device dev; };
struct reserved_mem { u64 base, size; };
struct resource { u64 start,end; };
static struct device_node node,pool_node,other;
static struct device_driver driver,wrong_driver;
static struct dma_coherent_mem attach;
static struct platform_device pdev;
static struct reserved_mem rmem;
static struct resource resource,region;
static u64 stream;
static unsigned char pool[65536], csr[4096], input[65536], output[66048];
static unsigned bad, refs, region_held, mapped, alloc, frees, unmaps, detach, reads,writes;
static unsigned claimed,armed,revokes,releases,gate_loss,mask_calls;
static unsigned releases_order[16], nrelease;
static void event(unsigned n){assert(nrelease<16);releases_order[nrelease++]=n;}
static struct device_node *of_node_get(struct device_node *n){if(n)n->refs++;return n;}
static void of_node_put(struct device_node *n){if(n){assert(n->refs>0);n->refs--;}}
static struct device_node *of_find_node_by_path(const char *s)
{
    if(!strcmp(s,"/axi/m085@a4000000"))return of_node_get(bad==1?&other:&node);
    if(!strcmp(s,"/reserved-memory/m085-ddr-pool@7fef0000"))return of_node_get(&pool_node);
    return NULL;
}
static int of_device_is_available(struct device_node *n){return n==&node && bad!=2;}
static int of_machine_is_compatible(const char *s){return !strcmp(s,"xlnx,zynqmp-sk-kv260-rev2") && bad!=3;}
static int of_device_is_compatible(struct device_node *n,const char *s){
    return n==&node?(!strcmp(s,"thesis,m08-m085-powered-owner") && bad!=4):
        n==&pool_node && !strcmp(s,"shared-dma-pool") && bad!=5;
}
static int of_property_read_bool(struct device_node *n,const char *s){
    if(n==&pool_node)return (!strcmp(s,"no-map") && bad!=6) ||
        (!strcmp(s,"reusable") && bad==7) || (!strcmp(s,"linux,dma-default") && bad==8);
    return 0;
}
static void *of_find_property(struct device_node *n,const char *s,void *len){
    (void)len;return n==&pool_node && !strcmp(s,"reg") && bad!=9?n:NULL;
}
static int of_property_count_u32_elems(struct device_node *n,const char *s){
    assert(!strcmp(s,"memory-region"));return n==&node && bad==10?2:1;
}
static struct device_node *of_parse_phandle(struct device_node *n,const char *s,int i){
    (void)n;assert(!strcmp(s,"memory-region") && i>=0);
    return of_node_get(&pool_node);
}
static struct device_node *next_consumer(struct device_node *prev){
    if(!prev)return of_node_get(&node);
    of_node_put(prev);return prev==&node && bad==11?of_node_get(&other):NULL;
}
#define for_each_node_with_property(n,p) for((n)=next_consumer(NULL);(n);(n)=next_consumer(n))
static struct reserved_mem *of_reserved_mem_lookup(struct device_node *n){return n==&pool_node?&rmem:NULL;}
static int device_is_registered(struct device *d){return d->registered;}
static int device_iommu_mapped(struct device *d){return d->iommu;}
static int dev_is_dma_coherent(struct device *d){return d->coherent;}
static int pm_runtime_enabled(struct device *d){return d->runtime;}
static struct resource *platform_get_resource(struct platform_device *p,int type,int i){
    assert(p==&pdev && type==IORESOURCE_MEM);return !i || bad==12?&resource:NULL;
}
static u64 resource_size(struct resource *r){return r->end-r->start+1;}
static dma_addr_t phys_to_dma(struct device *d,phys_addr_t a){assert(d==&pdev.dev);return a+(bad==13);}
static struct device *get_device(struct device *d){refs++;d->refs++;return d;}
static void put_device(struct device *d){assert(refs && d->refs);refs--;d->refs--;event(1);}
static struct resource *request_mem_region(u64 s,u64 n,const char *name){
    assert(s==0xa4000000 && n==4096 && name && !region_held);
    if(bad==14)return NULL;
    region_held=1;return &region;
}
static void release_mem_region(u64 s,u64 n){assert(s==0xa4000000 && n==4096 && region_held);region_held=0;event(2);}
static void *ioremap(u64 s,u64 n){
    assert(s==0xa4000000 && n==4096 && region_held);
    if(bad==15)return NULL;
    mapped=1;return csr;
}
static void iounmap(void *p){assert(mapped && p==csr);mapped=0;unmaps++;event(3);}
static int dma_set_mask(struct device *d,u64 m){
    mask_calls++;
    if(bad==16 && m==0xffffffff)return -1;
    if(bad==18 && m==0x7fffffff)return -1;
    *d->dma_mask=m;return 0;
}
static int dma_set_coherent_mask(struct device *d,u64 m){
    if((bad==17||bad==18) && m==0xffffffff)return -1;
    d->coherent_dma_mask=m;return 0;
}
static int of_reserved_mem_device_init_by_idx(struct device *d,struct device_node *n,int i){
    assert(n==&node && i==0 && !d->dma_mem);
    if(bad==19)return -1;
    if(bad==20)return 0; /* success without actual assignment */
    d->dma_mem=&attach;
    return bad==21?-1:0;
}
static void of_reserved_mem_device_release(struct device *d){
    assert(d->dma_mem==&attach && !alloc);
    detach++;event(5);if(bad!=29)d->dma_mem=NULL;
}
static void *dma_alloc_coherent(struct device *d,size_t n,dma_addr_t *h,int flags){
    assert(d->dma_mem==&attach && n==sizeof pool && flags==GFP_KERNEL && !alloc);
    if(bad==22)return NULL;
    alloc=1;*h=bad==23?0x7fee0000:0x7fef0000;return pool;
}
static void dma_free_coherent(struct device *d,size_t n,void *p,dma_addr_t h){
    assert(d->dma_mem==&attach && n==sizeof pool && p==pool && alloc &&
        h==(bad==23?0x7fee0000:0x7fef0000));
    alloc=0;frees++;event(6);
}
static uint32_t readl(void *p){uint32_t v;assert(mapped && armed);reads++;memcpy(&v,p,4);return v;}
static void writel(uint32_t v,void *p){assert(mapped && armed);writes++;memcpy(p,&v,4);}
static void dma_wmb(void){}
static void dma_rmb(void){}
static ktime_t ktime_get(void){return 0;}
static int ktime_compare(ktime_t a,ktime_t b){return (a>b)-(a<b);}
static void usleep_range(unsigned a,unsigned b){assert(a<=b);}
#include "m08_m085_powered_linux_backend.h"
static int claim(void *p,struct device *d){
    (void)p;assert(d==&pdev.dev && !claimed);
    if(bad==24)return 1;
    claimed=1;return bad==25?-1:0;
}
static int live(void *p,struct device *d,bool a){
    (void)p;assert(d==&pdev.dev);return claimed && armed==(unsigned)a && !gate_loss;
}
static int arm(void *p,struct device *d,dma_addr_t h,size_t n){
    (void)p;assert(d==&pdev.dev && claimed && !armed && alloc && h==0x7fef0000 && n==65536);
    if(bad==26)return 1;
    armed=1;return bad==27?-1:0;
}
static int revoke(void *p,struct device *d){
    (void)p;assert(d==&pdev.dev && armed && alloc);revokes++;event(7);
    if(bad==28)return -1;
    armed=0;return 0;
}
static int release(void *p,struct device *d){
    (void)p;assert(d==&pdev.dev && claimed && !armed && !alloc && !refs);
    claimed=0;releases++;event(0);return 0;
}
static const struct m085_k_gate gate={claim,live,arm,revoke,release};
static void reset(unsigned mode,struct m085_powered_commission *c,struct m085_k_backend *b){
    bad=mode;refs=region_held=mapped=alloc=frees=unmaps=detach=reads=writes=0;
    claimed=armed=revokes=releases=gate_loss=mask_calls=nrelease=0;
    node=(struct device_node){.id=1};pool_node=(struct device_node){.id=2};other=(struct device_node){.id=3};
    stream=0x7fffffff;
    pdev=(struct platform_device){.dev={.of_node=&node,.driver=&driver,.dma_mask=&stream,
        .coherent_dma_mask=0x7fffffff,.registered=1}};
    resource=(struct resource){0xa4000000,0xa4000fff};rmem=(struct reserved_mem){0x7fef0000,65536};
    *c=(struct m085_powered_commission){0};
    *b=(struct m085_k_backend){.session=c,.pdev=&pdev,.expected_driver=&driver,.gate=&gate,.deadline=5000};
    if(mode==30)pdev.dev.driver=&wrong_driver;
    if(mode==31)pdev.dev.iommu=1;
    if(mode==32)pdev.dev.coherent=1;
    if(mode==33)pdev.dev.runtime=1;
    if(mode==34)pdev.dev.dma_range_map=&attach;
    if(mode==35)pdev.dev.bus_dma_limit=0x7fef0000;
    if(mode==36)resource.start++;
    if(mode==37)rmem.size--;
    memset(csr,0,sizeof csr);
}
static void clean(void){
    assert(!claimed && !armed && !alloc && !mapped && !region_held && !refs && !pdev.dev.dma_mem);
    assert(!node.refs && !pool_node.refs && !other.refs);
    assert(stream==0x7fffffff && pdev.dev.coherent_dma_mask==0x7fffffff);
}
int main(void){
    struct m085_powered_commission c;struct m085_k_backend b;unsigned cases=0;
    for(unsigned mode=1;mode<=37;mode++){
        reset(mode,&c,&b);
        int rc=m085_power_begin(&c.owner,&m085_k_power,&b);
        if(mode==28||mode==29){assert(!rc);assert(m085_power_finish(&c.owner,0));}
        else assert(rc);
        assert(!reads && !writes);
        if(mode==18||mode==20||mode==21||mode==25||mode==27||mode==28||mode==29){
            assert(c.owner.state==M085_P_RETAIN_FAULT && c.owner.lost);
            if(mode==27||mode==28)assert(alloc && !frees && armed);
            if(mode==29)assert(!alloc && frees==1 && mapped && claimed);
        }else{assert(c.owner.state==M085_P_CLOSED && !c.owner.held);clean();}
        if(mode==23)assert(frees==1);
        assert(m085_power_begin(&c.owner,&m085_k_power,&b));cases++;
    }
    reset(0,&c,&b);assert(!m085_power_begin(&c.owner,&m085_k_power,&b));
    assert(m085_k_write(&b,0x10,0x7fef0000) && !writes);
    assert(m085_power_finish(&c.owner,0));clean();
    assert(frees==1 && revokes==1 && unmaps==1 && detach==1);
    {const unsigned expected[]={7,6,5,3,2,1,0};assert(nrelease==7 && !memcmp(expected,releases_order,sizeof expected));}
    cases++;
    for(unsigned mode=0;mode<4;mode++){
        reset(0,&c,&b);assert(!m085_power_begin(&c.owner,&m085_k_power,&b));
        assert(!m085_power_expose(&c.owner));c.adapter.session.ever_shared=1;
        c.adapter.prepared=1;c.adapter.session.state=M085_EXPOSED;
        assert(m085_k_write(&b,0x10,0x7fee0000) && m085_k_write(&b,0x38,0));
        assert(!writes);
        assert(!m085_k_write(&b,0x10,0x7fef0000));
        if(mode==1)gate_loss=1;
        if(mode==2)pdev.dev.dma_mem=NULL;
        if(mode==3)stream=0x7fffffff;
        assert(m085_power_finish(&c.owner,1)==(mode?-1:0));
        assert(c.owner.held==M085_P_ALL && alloc && !frees && mapped && refs);
        for(unsigned s=0;s<M085_P_STAGES;s++)assert(m085_k_release(&b,(enum m085_power_stage)s));
        assert(!nrelease && writes==1 && m085_k_write(&b,0x10,0x7fef0000));
        cases++;
    }
    /* Unchanged commissioning sequence fails its CAP read in synthetic CSR.
     * Authority was granted, but never exposed: confirmed revoke precedes free. */
    reset(0,&c,&b);
    assert(m085_powered_commission_once(&c,&m085_k_power,&m085_k_io,&b,input,sizeof input,output,sizeof output));
    assert(reads==1 && !writes && revokes==1 && frees==1);clean();cases++;
    printf("M085_LINUX_BACKEND_MOCK_PASS cases=%u\n",cases);return 0;
}
