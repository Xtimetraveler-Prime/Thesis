/* Exercise unchanged real provider and PMU protocol under a modeled link.
 * Timing ticks are synthetic; neither hardware nor PMU latency is measured.
 */
#define main original_provider_main
#include "m08_application_provider_test.c"
#undef main
#include "m085_test3_lifetime.h"
#include "m08_application_control_profile.h"

struct audit {
    struct fixture f;
    struct m085_t3_lifetime pmu;
    struct m085_t3_client client;
    struct ncp_stats stats;
    uint64_t tick;
    unsigned exchanges, inject, fault_kind;
    uint32_t previous[7];
};
static int wire(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    struct audit *a=ctx;
    int fail=0;
    a->exchanges++;
    ncp_enter(&a->stats,NCP_EXCHANGE,++a->tick);
    ncp_enter(&a->stats,NCP_PENDING,++a->tick);
    if(a->inject==a->exchanges && a->fault_kind==1)
        m085_t3_observe(&a->pmu,M085_T3_EVENT,82);
    m085_t3_request(&a->pmu,1,1,req,7,res);
    if(a->inject==a->exchanges && a->fault_kind==2)memcpy(res,a->previous,sizeof(a->previous));
    if(a->inject==a->exchanges && a->fault_kind==3)res[3]^=1U;
    if(a->inject==a->exchanges && a->fault_kind==4)fail=1;
    memcpy(a->previous,res,sizeof(a->previous));
    a->tick+=7;
    ncp_leave(&a->stats,NCP_PENDING,a->tick,0);
    ncp_leave(&a->stats,NCP_EXCHANGE,++a->tick,fail);
    return fail?-1:0;
}
static int acq(void *ctx,const struct nps_binding *b)
{
    struct audit *a=ctx;
    if(acquire(&a->f,b))return -1;
    return m085_t3_client_call(&a->client,wire,a,M085_T3_SEAL)?0:-1;
}
static int lifetime_live(void *ctx,const struct nps_binding *b)
{
    struct audit *a=ctx;
    if(!live(&a->f,b))return 0;
    return m085_t3_client_call(&a->client,wire,a,M085_T3_LIVE);
}
static int own(void *ctx,const struct nps_binding *b){return owner(&((struct audit *)ctx)->f,b);}
static int rd(void *ctx,uint32_t addr,uint32_t *out){return read32(&((struct audit *)ctx)->f,addr,out);}
static int mb(void *ctx){return barrier(&((struct audit *)ctx)->f);}
static int arm_cb(void *ctx){return arm(&((struct audit *)ctx)->f);}
static const struct nps_platform audit_ops={acq,lifetime_live,own,rd,mb,arm_cb};
static int run(struct audit *a,unsigned op,uint64_t x,uint64_t y)
{
    int rc;
    if(op==NPS_LIVE)ncp_enter(&a->stats,NCP_LIVE,++a->tick);
    rc=nps_call(&a->f.p,&audit_ops,a,&a->f.binding,1,NPS_FID,op,x,y,0);
    if(op==NPS_LIVE)ncp_leave(&a->stats,NCP_LIVE,++a->tick,rc!=1);
    return rc;
}
static void setup(struct audit *a)
{
    memset(a,0,sizeof(*a));init(&a->f,32,8,0);
    assert(run(a,NPS_CLAIM,0,0)==0);
    assert(a->exchanges==95);
    assert(run(a,NPS_ARM,NPS_POOL,NPS_RESERVATION)==0);
    assert(a->exchanges==297);
    assert(!a->stats.metric[NCP_EXCHANGE].calls);
}
int main(void)
{
    struct audit a;
    unsigned k,j;
    setup(&a);
    unsigned before=a.exchanges,reads=a.f.reads,barriers=a.f.barriers,owners=a.f.owner_calls;
    assert(run(&a,NPS_LIVE,0,0)==1);
    assert(a.exchanges-before==96 && a.f.reads-reads==45 &&
           a.f.barriers-barriers==2 && a.f.owner_calls-owners==1);
    a.f.status=0x73;
    for(k=1;k<109U*1024U;k++)assert(run(&a,NPS_LIVE,0,0)==1);
    assert(a.exchanges-before==10715136U);
    assert(a.client.sequence==a.pmu.sequence && a.pmu.sequence==a.exchanges);
    assert(ncp_review(&a.stats,111616,10715136));
    assert(a.stats.metric[NCP_PENDING].ticks==UINT64_C(7)*10715136);
    assert(a.stats.metric[NCP_EXCHANGE].ticks==UINT64_C(9)*10715136);
    /* Inject each type of loss at every lifetime exchange of a LIVE. */
    for(k=1;k<=4;k++)for(j=1;j<=96;j++){
        setup(&a);a.inject=a.exchanges+j;a.fault_kind=k;
        assert(run(&a,NPS_LIVE,0,0)==0);
        assert(a.exchanges==a.inject && a.f.p.state==NPS_TERMINAL && a.client.failed);
        before=a.exchanges;reads=a.f.reads;
        assert(run(&a,NPS_LIVE,0,0)==0);
        assert(a.exchanges==before && a.f.reads==reads);
        assert(!ncp_review(&a.stats,1,96));
    }
    /* Dynamic status and XMPU errors still terminal, no access on retry. */
    setup(&a);a.f.bad_addr=M085_HP0_BASE+M085_XMPU_ISR;a.f.bad_value=1;
    assert(run(&a,NPS_LIVE,0,0)==0 && a.f.p.state==NPS_TERMINAL);
    setup(&a);a.f.status=0x46;assert(run(&a,NPS_LIVE,0,0)==0 && a.f.p.state==NPS_TERMINAL);
    /* Measurement failures cannot authorize or reject actual provider calls. */
    setup(&a);a.stats.metric[NCP_LIVE].calls=UINT64_MAX;
    assert(run(&a,NPS_LIVE,0,0)==1 && a.stats.invalid);
    assert(!ncp_review(&a.stats,1,96));
    struct ncp_stats s={0};
    ncp_enter(&s,NCP_LIVE,10);ncp_enter(&s,NCP_EXCHANGE,9);assert(s.invalid);
    s=(struct ncp_stats){0};ncp_enter(&s,NCP_LIVE,10);
    ncp_leave(&s,NCP_LIVE,9,0);assert(s.invalid);
    s=(struct ncp_stats){0};ncp_enter(&s,NCP_LIVE,10);
    ncp_enter(&s,NCP_PENDING,11);assert(s.invalid);
    printf("M08_CONTROL_PATH_AUDIT_PASS lives=111616 exchanges=10715136 injected=384\n");
    return 0;
}
