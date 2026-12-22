/* Actual unchanged portable provider and PMU protocol, synthetic callbacks.
 * A single omitted exchange is emulated ONLY inside this test callback.
 * No patched provider or native/physical authorization. */
#define main original_provider_main
#include "m08_application_provider_test.c"
#undef main
#include "m085_test3_lifetime.h"

struct omission {
    struct fixture f;
    struct m085_t3_lifetime pmu;
    struct m085_t3_client client;
    unsigned active, slots, delivered, actions, fault_slot, omit_slot;
};
static int exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    struct omission *m=ctx;
    int ready=!(m->active && m->slots==m->fault_slot);
    if(m->active)m->delivered++;
    m085_t3_request(&m->pmu,1,ready,req,7,res);
    return 0;
}
static int acq(void *ctx,const struct nps_binding *b)
{
    struct omission *m=ctx;
    if(acquire(&m->f,b))return -1;
    return m085_t3_client_call(&m->client,exchange,m,M085_T3_SEAL)?0:-1;
}
static int lifetime(void *ctx,const struct nps_binding *b)
{
    struct omission *m=ctx;
    if(m->active && ++m->slots==m->omit_slot)return 1;
    return live(&m->f,b) && m085_t3_client_call(&m->client,exchange,m,M085_T3_LIVE);
}
static int own(void *ctx,const struct nps_binding *b)
{
    struct omission *m=ctx;
    if(m->active)m->actions++;
    return owner(&m->f,b);
}
static int rd(void *ctx,uint32_t a,uint32_t *v)
{
    struct omission *m=ctx;
    if(m->active)m->actions++;
    return read32(&m->f,a,v);
}
static int mb(void *ctx)
{
    struct omission *m=ctx;
    if(m->active)m->actions++;
    return barrier(&m->f);
}
static int arm_cb(void *ctx){return arm(&((struct omission *)ctx)->f);}
static const struct nps_platform model={acq,lifetime,own,rd,mb,arm_cb};
static int invoke(struct omission *m,unsigned op,uint64_t a,uint64_t b)
{
    return nps_call(&m->f.p,&model,m,&m->f.binding,1,NPS_FID,op,a,b,0);
}
static void setup(struct omission *m,unsigned hidden)
{
    memset(m,0,sizeof(*m));init(&m->f,hidden,8,0);
    assert(invoke(m,NPS_CLAIM,0,0)==0 && m->client.sequence==95);
    assert(invoke(m,NPS_ARM,NPS_POOL,NPS_RESERVATION)==0 && m->client.sequence==297);
    assert(m->pmu.sequence==297 && !m->f.p.published);
    m->f.status=0x73; /* Publication is observed only after complete LIVE. */
    m->active=1;
}
int main(void)
{
    struct omission m;
    unsigned track,slot,detected=0,missed=0,healthy=0;
    for(track=0;track<2;track++){
        unsigned hidden=track?1000U:32U;
        setup(&m,hidden);
        assert(invoke(&m,NPS_LIVE,0,0)==1 && m.f.p.published);
        assert(m.slots==96 && m.delivered==96 && m.actions==48);
        healthy++;
        for(slot=1;slot<=96;slot++){
            setup(&m,hidden);m.fault_slot=slot;
            assert(invoke(&m,NPS_LIVE,0,0)==0 && !m.f.p.published);
            assert(m.slots==slot && m.delivered==slot && m.actions==slot/2);
            assert(m.pmu.state==M085_T3_FAILED && m.pmu.reason==M085_T3_NOT_READY);
            assert(m.client.failed && m.f.p.state==NPS_TERMINAL);
            assert(invoke(&m,NPS_LIVE,0,0)==0);
            assert(invoke(&m,NPS_ARM,NPS_POOL,NPS_RESERVATION)==-1);
            assert(m.slots==slot && m.actions==slot/2 && m.f.arms==1);
            detected++;
            setup(&m,hidden);m.fault_slot=slot;m.omit_slot=slot;
            assert(invoke(&m,NPS_LIVE,0,0)==1 && m.f.p.published);
            assert(m.slots==96 && m.delivered==95 && m.actions==48);
            assert(m.client.sequence==392 && m.pmu.sequence==392);
            assert(m.pmu.state==M085_T3_HELD && !m.client.failed);
            missed++;
        }
    }
    printf("M08_PHASE3_SINGLE_OMISSION_C_PASS healthy=%u detected=%u missed=%u slots=96 tracks=2\n",
           healthy,detected,missed);
    return 0;
}
