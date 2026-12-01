/* Real portable PMU and EL3 protocol; modeled IPI and fixed OCM reads. */
#include <assert.h>
#include <stdio.h>
#include "m085_test3_lifetime.h"

struct link {
    struct m085_t3_lifetime pmu;
    unsigned count,ready,source_ok,fail_transport,stale,corrupt;
    uint32_t last[7];
};
static int exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    struct link *l=ctx;
    l->count++;
    m085_t3_request(&l->pmu,l->source_ok,l->ready,req,7,res);
    if(l->stale)for(unsigned i=0;i<7;i++)res[i]=l->last[i];
    else for(unsigned i=0;i<7;i++)l->last[i]=res[i];
    if(l->corrupt)res[l->corrupt-1]^=1U;
    return l->fail_transport?-1:0;
}
static unsigned wrong;
static uint32_t record_word(uint32_t a)
{
    if(a==0xffd80048U)return wrong==35U?1U:0U;
    assert(a>=0xfffe9e00U && a<0xfffe9e88U && !(a&3U));
    unsigned i=(a-0xfffe9e00U)/4U;
    uint32_t v=i==0?0x3538304dU:i==1?1U:i==2?0x08000000U:i==4?0x10U:0U;
    return wrong==i+1?v^1U:v;
}
int main(void)
{
    struct link l;
    struct m085_t3_client c;
    unsigned cases=0;
    wrong=0;assert(m085_t3_final_record(record_word));
    for(wrong=1;wrong<=35;wrong++){assert(!m085_t3_final_record(record_word));cases++;}
    l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
    m085_t3_observe(&l.pmu,M085_T3_EVENT,80);
    assert(l.pmu.state==M085_T3_NEW);
    assert(m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
    for(unsigned i=0;i<20;i++)assert(m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE));
    assert(l.pmu.sequence==21 && c.sequence==21 && l.count==21);
    m085_t3_observe(&l.pmu,M085_T3_EVENT,82);
    m085_t3_observe(&l.pmu,M085_T3_IPI,1);
    assert(l.pmu.state==M085_T3_FAILED && l.pmu.reason==M085_T3_EVENT && l.pmu.event==82);
    assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE));
    assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL) && l.count==22);cases++;
    for(unsigned i=0;i<7;i++){
        uint32_t req[7]={0,M085_T3_MAGIC,M085_T3_SEAL,1,~1U,0,0},res[7];
        l=(struct link){.ready=1,.source_ok=1};req[i]^=1U;
        m085_t3_request(&l.pmu,1,1,req,7,res);
        assert(res[0] && l.pmu.state==M085_T3_FAILED);
        cases++;
    }
    for(unsigned i=0;i<7;i++){
        l=(struct link){.ready=1,.source_ok=1,.corrupt=i+1};c=(struct m085_t3_client){0};
        assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
        assert(c.failed && !c.held && l.count==1);
        assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL) && l.count==1);cases++;
    }
    for(unsigned i=0;i<3;i++){
        l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
        if(i==0)l.ready=0;else if(i==1)l.source_ok=0;else l.fail_transport=1;
        assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
        assert(c.failed && l.count==1);
        assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL) && l.count==1);cases++;
    }
    l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
    assert(m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
    l.stale=1;assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE));cases++;
    l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
    assert(m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
    l.ready=0;assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE));
    assert(l.pmu.reason==M085_T3_NOT_READY);cases++;
    l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
    assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE) && !l.count);cases++;
    l=(struct link){.ready=1,.source_ok=1};c=(struct m085_t3_client){0};
    assert(m085_t3_client_call(&c,exchange,&l,M085_T3_SEAL));
    c.sequence=UINT32_MAX;assert(!m085_t3_client_call(&c,exchange,&l,M085_T3_LIVE) && l.count==1);cases++;
    printf("M085_TEST3_LIFETIME_PASS cases=%u\n",cases);
    return 0;
}
