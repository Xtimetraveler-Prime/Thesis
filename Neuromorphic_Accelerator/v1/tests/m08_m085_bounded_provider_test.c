/* Actual portable provider + service core; synthetic platform only. */
#include <assert.h>
#include <stdio.h>
#include "m085_bounded_provider.h"

struct model {
    uint32_t status, diag, gate, bad_address;
    unsigned acquire, reads, secure_reads, writes, barriers, live_calls;
    int acquire_rc, live, write_rc, no_effect, race, lose_after_write;
};
static struct model m;
static struct m085_bounded_provider p;
static struct m085_fw_service svc;
static unsigned cases;

static int acquire(void *ctx)
{
    struct model *a=ctx;a->acquire++;return a->acquire_rc;
}
static int live(void *ctx)
{
    struct model *a=ctx;a->live_calls++;return a->live;
}
static uint32_t read32(void *ctx,uint32_t addr)
{
    struct model *a=ctx;
    unsigned i;
    assert(a->live==1);
    a->reads++;
    if(addr==M085_PROBE_STATUS || addr==M085_PROBE_STARTUP_DIAG ||
       addr==M085_STARTUP_GATE)a->secure_reads++;
    if(addr==a->bad_address){
        for(i=0;i<M085_PS_ROUTE_COUNT;i++)
            if(addr==m085_ps_route_checks[i].address)
                return m085_ps_route_checks[i].expected ^ m085_ps_route_checks[i].mask;
        if(addr==0xffca3010U)return 0;
        return UINT32_C(0xffffffff);
    }
    for(i=0;i<M085_PS_ROUTE_COUNT;i++)
        if(addr==m085_ps_route_checks[i].address)return m085_ps_route_checks[i].expected;
    switch(addr){
    case 0xffd80048U:return 0;
    case 0xffca3010U:return 8;
    case M085_HP0_BASE+M085_XMPU_CTRL:return M085_XMPU_CTRL_DENY;
    case M085_HP0_BASE+M085_XMPU_POISON:return M085_XMPU_POISON_ATTR;
    case M085_HP0_BASE+M085_XMPU_LOCK:return 1;
    case M085_HP0_BASE+M085_XMPU_ISR:return 0;
    case M085_HP0_BASE+M085_XMPU_REGION(0):return 0x7fe;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+4:return 0x7fe;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+8:return M085_XMPU_MID;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+12:return 7;
    case M085_PROBE_STATUS:return a->status;
    case M085_PROBE_STARTUP_DIAG:return a->diag;
    case M085_STARTUP_GATE:return a->gate;
    default:
        for(i=1;i<16;i++)
            if(addr==M085_HP0_BASE+M085_XMPU_REGION(i)+12)return 8;
        assert(!"unexpected MMIO read");return 0;
    }
}
static void barrier(void *ctx){((struct model *)ctx)->barriers++;}
static int write_command(void *ctx,uint32_t word)
{
    struct model *a=ctx;
    assert(a->live==1 && (word==1 || word==2));
    a->writes++;
    if(!a->no_effect)a->status=word==1?M085_FW_INITIAL:
        (a->race?0x62U:M085_FW_REVOKED_STATUS);
    if(a->lose_after_write)a->live=0;
    return a->write_rc;
}
static const struct m085_provider_platform platform={
    acquire,live,{read32,barrier},write_command
};
static void fresh(void)
{
    m=(struct model){.status=M085_FW_CAP,.diag=M085_PROBE_STARTUP_READY,
                      .gate=M085_STARTUP_GATE_QUALIFIED,.live=1};
    p=(struct m085_bounded_provider){.platform=&platform,.ctx=&m};
    svc=(struct m085_fw_service){0};
}
static int call(unsigned op,uint64_t a,uint64_t b)
{
    return m085_fw_call(&svc,&m085_bounded_provider_ops,&p,1,op,a,b);
}
static void claim(void)
{
    assert(call(M085_FW_CLAIM,0,0)==0 && p.held && svc.locked);
    assert(m.acquire==1 && m.writes==0);
}
static void arm(void)
{
    claim();
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==0);
    assert(p.arm_attempted && m.writes==1 && svc.state==M085_FW_ARMED);
}
static void no_more_io(void)
{
    unsigned reads=m.reads,writes=m.writes,acquires=m.acquire;
    assert(call(M085_FW_LIVE,0,0)==0 && call(M085_FW_LIVE,1,0)==0);
    assert(call(M085_FW_CLAIM,0,0) && call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES));
    assert(call(M085_FW_REVOKE,0,0) && call(M085_FW_RELEASE,0,0));
    assert(reads==m.reads && writes==m.writes && acquires==m.acquire);
    cases++;
}
int main(void)
{
    fresh();p.platform=0;
    assert(call(M085_FW_CLAIM,0,0)==1 && !m.reads && !m.writes);
    no_more_io();
    fresh();m.acquire_rc=1;
    assert(call(M085_FW_CLAIM,0,0)==1 && !p.held && !m.reads);
    no_more_io();
    fresh();m.acquire_rc=-1;
    assert(call(M085_FW_CLAIM,0,0)==-1 && p.held && p.failed && !m.reads);
    no_more_io();
    fresh();m.live=0;
    assert(call(M085_FW_CLAIM,0,0)==-1 && !m.reads);
    no_more_io();
    /* Each PS/XMPU prerequisite is rejected before the first PL access.
     * The fixture flips the expected mask for each PS register. */
    for(unsigned i=0;i<M085_PS_ROUTE_COUNT;i++){
        fresh();m.bad_address=m085_ps_route_checks[i].address;
        assert(call(M085_FW_CLAIM,0,0)==-1 && !m.secure_reads && !m.writes);
        no_more_io();
    }
    const uint32_t policy[]={0xffd80048U,0xffca3010U,
        M085_HP0_BASE+M085_XMPU_CTRL,M085_HP0_BASE+M085_XMPU_POISON,
        M085_HP0_BASE+M085_XMPU_LOCK,M085_HP0_BASE+M085_XMPU_ISR,
        M085_HP0_BASE+M085_XMPU_REGION(0),M085_HP0_BASE+M085_XMPU_REGION(0)+4,
        M085_HP0_BASE+M085_XMPU_REGION(0)+8,M085_HP0_BASE+M085_XMPU_REGION(0)+12};
    for(unsigned i=0;i<sizeof(policy)/sizeof(policy[0]);i++){
        fresh();m.bad_address=policy[i];
        assert(call(M085_FW_CLAIM,0,0)==-1 && !m.secure_reads && !m.writes);
        no_more_io();
    }
    for(unsigned i=1;i<16;i++){
        fresh();m.bad_address=M085_HP0_BASE+M085_XMPU_REGION(i)+12;
        assert(call(M085_FW_CLAIM,0,0)==-1 && !m.secure_reads && !m.writes);
        no_more_io();
    }
    fresh();m.diag=0x4d086408U;
    assert(call(M085_FW_CLAIM,0,0)==-1 && !m.writes);no_more_io();
    fresh();m.gate=0x4d090001U;
    assert(call(M085_FW_CLAIM,0,0)==-1 && !m.writes);no_more_io();
    fresh();m.status=0x46U;
    assert(call(M085_FW_CLAIM,0,0)==-1 && !m.writes);no_more_io();
    fresh();claim();
    assert(call(M085_FW_ARM,M085_FW_POOL+1,M085_FW_BYTES)==1);
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES-1)==1);
    assert(!m.writes && !p.arm_attempted);
    assert(!call(M085_FW_RELEASE,0,0));no_more_io();
    fresh();claim();m.bad_address=M085_HP0_BASE+M085_XMPU_LOCK;
    unsigned secure=m.secure_reads;
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && m.secure_reads==secure && !m.writes);
    no_more_io();
    fresh();claim();m.no_effect=1;
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && p.arm_attempted && m.writes==1);
    no_more_io();
    fresh();claim();m.write_rc=-1;
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && p.failed && m.writes==1);
    no_more_io();
    fresh();claim();m.lose_after_write=1;
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && p.failed && m.writes==1);
    no_more_io();
    fresh();arm();
    assert(call(M085_FW_LIVE,1,0)==1);
    assert(m085_provider_command(&p,1)==-1 && m.writes==1);
    assert(m085_provider_command(&p,3)==-1 && m.writes==1);
    assert(call(M085_FW_REVOKE,0,0)==0 && p.revoke_attempted && m.writes==2);
    assert(m085_provider_command(&p,2)==-1 && m.writes==2);
    assert(call(M085_FW_RELEASE,0,0)==0 && p.held);no_more_io();
    fresh();arm();m.status=M085_FW_LIVE_PREGRANT;
    assert(call(M085_FW_LIVE,1,0)==1);
    m.status=M085_FW_LIVE_GRANTED;assert(call(M085_FW_LIVE,1,0)==1);
    assert(call(M085_FW_REVOKE,0,0)==-1 && m.writes==1);no_more_io();
    fresh();arm();m.race=1;
    assert(call(M085_FW_REVOKE,0,0)==-1 && m.writes==2 && p.failed);no_more_io();
    fresh();arm();m.live=0;
    assert(call(M085_FW_LIVE,1,0)==0);no_more_io();
    fresh();arm();m.diag=0x4d086408U;
    assert(call(M085_FW_LIVE,1,0)==0);no_more_io();
    printf("M085_BOUNDED_PROVIDER_PASS cases=%u\n",cases);
    return 0;
}
