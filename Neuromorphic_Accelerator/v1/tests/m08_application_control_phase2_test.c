/* Run original and study against actual portable provider and PMU protocol.
 * All timing and events modeled. No target access, no native admission.
 */
#define main original_provider_main
#include "m08_application_provider_test.c"
#undef main
#include "m085_test3_lifetime.h"

#ifndef EXPECT_CHECKS
#error select original or study
#endif
struct model {
    struct fixture f;
    struct m085_t3_lifetime pmu;
    struct m085_t3_client client;
    unsigned operations, exchanges, inject_after, inject_exchange, fault_kind;
    unsigned transient_after, transient_seen;
    uint64_t trace;
};
static void action(struct model *m,uint32_t a)
{
    m->operations++;
    m->trace=(m->trace^a)*UINT64_C(1099511628211);
    if(m->operations==m->inject_after)
        m085_t3_observe(&m->pmu,M085_T3_EVENT,82);
}
static int exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    struct model *m=ctx;
    int ready=1;
    m->exchanges++;
    /* A transient readiness failure exists only at the old immediate
     * post-operation observation. It disappears before the next pre-check.
     * Model by suppressing readiness on that sample for original only.
     * This is a counterexample to unconditional equivalence, not a
     * claim that this exact transition is feasible in physical hardware. */
    if(m->transient_after && m->operations==m->transient_after &&
       m->exchanges==2 && m->operations==1 && EXPECT_CHECKS==96){
        ready=0;m->transient_seen=1;
    }
    if(m->exchanges==m->inject_exchange && m->fault_kind==1)
        m085_t3_observe(&m->pmu,M085_T3_EVENT,82);
    m085_t3_request(&m->pmu,1,ready,req,7,res);
    if(m->exchanges==m->inject_exchange){
        if(m->fault_kind==2)res[3]--;
        if(m->fault_kind==3)res[5]^=1U;
        if(m->fault_kind==4)return -1;
    }
    return 0;
}
static int acq(void *p,const struct nps_binding *b)
{
    struct model *m=p;
    if(acquire(&m->f,b))return -1;
    return m085_t3_client_call(&m->client,exchange,m,M085_T3_SEAL)?0:-1;
}
static int lifetime(void *p,const struct nps_binding *b)
{
    struct model *m=p;
    if(!live(&m->f,b))return 0;
    return m085_t3_client_call(&m->client,exchange,m,M085_T3_LIVE);
}
static int own(void *p,const struct nps_binding *b)
{
    struct model *m=p;int r=owner(&m->f,b);action(m,1);return r;
}
static int rd(void *p,uint32_t a,uint32_t *v)
{
    struct model *m=p;int r=read32(&m->f,a,v);action(m,a);return r;
}
static int mb(void *p)
{
    struct model *m=p;int r=barrier(&m->f);action(m,2);return r;
}
static int arm_cb(void *p){return arm(&((struct model *)p)->f);}
static const struct nps_platform modeled={acq,lifetime,own,rd,mb,arm_cb};
static int invoke(struct model *m,unsigned op,uint64_t a,uint64_t b)
{
    return nps_call(&m->f.p,&modeled,m,&m->f.binding,1,NPS_FID,op,a,b,0);
}
static void setup(struct model *m)
{
    memset(m,0,sizeof(*m));init(&m->f,32,8,0);
    assert(invoke(m,NPS_CLAIM,0,0)==0 && m->exchanges==95);
    assert(invoke(m,NPS_ARM,NPS_POOL,NPS_RESERVATION)==0 && m->exchanges==297);
    m->operations=0;m->exchanges=0;m->trace=UINT64_C(14695981039346656037);
}
static void denied(struct model *m)
{
    unsigned a=m->operations,e=m->exchanges;
    assert(m->f.p.state==NPS_TERMINAL);
    assert(invoke(m,NPS_LIVE,0,0)==0 && invoke(m,NPS_ARM,NPS_POOL,NPS_RESERVATION)==-1);
    assert(m->operations==a && m->exchanges==e && m->f.arms==1);
}
int main(void)
{
    struct model m;
    unsigned i,k;
    assert(original_provider_main()==0);
    setup(&m);
    assert(invoke(&m,NPS_LIVE,0,0)==1);
    assert(m.operations==48 && m.exchanges==EXPECT_CHECKS);
    printf("TRACE %016llx\n",(unsigned long long)m.trace);
    m.f.status=0x73;
    for(i=1;i<111616U;i++)assert(invoke(&m,NPS_LIVE,0,0)==1);
    assert(m.operations==48U*111616U && m.exchanges==EXPECT_CHECKS*111616U);
    assert(m.client.sequence==m.pmu.sequence && m.pmu.sequence==297U+m.exchanges);
    /* Every delivered sticky loss between a hardware operation and the
     * next check: no subsequent hardware action or successful return. */
    for(i=1;i<=48;i++){
        setup(&m);m.inject_after=i;
        assert(invoke(&m,NPS_LIVE,0,0)==0 && m.operations==i);
        denied(&m);
    }
    for(k=1;k<=4;k++)for(i=1;i<=EXPECT_CHECKS;i++){
        setup(&m);m.inject_exchange=i;m.fault_kind=k;
        assert(invoke(&m,NPS_LIVE,0,0)==0 && m.exchanges==i);
        denied(&m);
    }
    setup(&m);m.f.bad_addr=M085_HP0_BASE+M085_XMPU_ISR;m.f.bad_value=1;
    assert(invoke(&m,NPS_LIVE,0,0)==0);denied(&m);
    setup(&m);m.f.status=0x46;assert(invoke(&m,NPS_LIVE,0,0)==0);denied(&m);
    setup(&m);m.transient_after=1;
    if(EXPECT_CHECKS==96){
        assert(invoke(&m,NPS_LIVE,0,0)==0 && m.transient_seen);
        denied(&m);
    }else assert(invoke(&m,NPS_LIVE,0,0)==1 && !m.transient_seen);
    printf("M08_PHASE2_LIVE_STUDY checks=%u actions=48 sticky=48 injected=%u transient_detected=%u\n",
        EXPECT_CHECKS,4U*EXPECT_CHECKS,EXPECT_CHECKS==96);
    return 0;
}
