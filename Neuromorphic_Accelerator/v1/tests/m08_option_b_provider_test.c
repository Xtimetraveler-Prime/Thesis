/* Host execution of the actual provider core; platform/owner witnesses are fixtures. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m08_option_b_provider.h"

struct fixture {
    struct nbo_provider p;
    struct nbo_binding binding;
    unsigned acquire_calls, reads, pl_reads, barriers, arms, live_calls, owner_calls;
    unsigned lost_at, status_reads, after_arm_reads;
    uint32_t bad_addr, bad_value, status;
    int acquire_rc, live, owner, read_error, barrier_error, arm_error, mode;
};
static void init(struct fixture *f,unsigned hidden,unsigned lanes,unsigned trace)
{
    memset(f,0,sizeof(*f));
    f->binding.hidden=hidden;f->binding.lanes=lanes;f->binding.trace=trace;
    f->binding.window=NBO_RESERVATION;
    f->binding.base=NBO_POOL;f->binding.reservation=NBO_RESERVATION;
    f->binding.package_sha256[0]=0x42;
    f->live=1;f->owner=1;f->status=0x40;
}
static int acquire(void *ctx,const struct nbo_binding *b)
{
    struct fixture *f=ctx;
    f->acquire_calls++;
    assert(b->base==NBO_POOL && b->reservation==NBO_RESERVATION);
    if(memcmp(b->package_sha256,f->binding.package_sha256,32))return 1;
    return f->acquire_rc;
}
static int live(void *ctx,const struct nbo_binding *b)
{
    struct fixture *f=ctx;
    f->live_calls++;
    if(f->lost_at && f->live_calls>=f->lost_at)return 0;
    return f->live && !memcmp(b->package_sha256,f->binding.package_sha256,32);
}
static int owner(void *ctx,const struct nbo_binding *b)
{
    struct fixture *f=ctx;
    f->owner_calls++;
    assert(b->base==NBO_POOL && b->reservation==NBO_RESERVATION);
    return f->owner;
}
static int read32(void *ctx,uint32_t addr,uint32_t *out)
{
    struct fixture *f=ctx;
    unsigned i;
    uint32_t v=0;
    f->reads++;
    if(addr>=0xa4001000U && addr<0xa4002000U)f->pl_reads++;
    if(addr==f->bad_addr){
        if(f->read_error)return -1;
        *out=f->bad_value;return 0;
    }
    for(i=0;i<M085_PS_ROUTE_COUNT;i++)
        if(addr==m085_ps_route_checks[i].address){
            *out=m085_ps_route_checks[i].expected;return 0;
        }
    switch(addr){
    case 0xffd80048U:v=0;break;
    case 0xffca3010U:v=8;break;
    case M085_HP0_BASE+M085_XMPU_CTRL:v=M085_XMPU_CTRL_DENY;break;
    case M085_HP0_BASE+M085_XMPU_POISON:v=M085_XMPU_POISON_ATTR;break;
    case M085_HP0_BASE+M085_XMPU_LOCK:v=1;break;
    case M085_HP0_BASE+M085_XMPU_ISR:v=0;break;
    case M085_HP0_BASE+M085_XMPU_REGION(0):v=0x7fe00;break;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+4:v=0x7fe00;break;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+8:v=M085_XMPU_MID;break;
    case M085_HP0_BASE+M085_XMPU_REGION(0)+12:v=M085_XMPU_SECURE_RW;break;
    case M085_PROBE_STARTUP_DIAG:v=M085_PROBE_STARTUP_READY;break;
    case M085_STARTUP_GATE:v=M085_STARTUP_GATE_QUALIFIED;break;
    case 0xa4001020U:v=NBO_MAGIC;break;
    case 0xa4001030U:v=NBO_VERSION;break;
    case 0xa4001040U:v=(f->binding.hidden<<16)|(f->binding.lanes<<8)|f->binding.trace;break;
    case 0xa4001050U:v=f->binding.window;break;
    case 0xa4001060U:v=(uint32_t)f->binding.base;break;
    case 0xa4001070U:v=(uint32_t)(f->binding.base>>32);break;
    case 0xa4001080U:v=NBO_PROFILE;break;
    case M085_PROBE_STATUS:
        f->status_reads++;
        if(f->arms && f->mode==1 && f->after_arm_reads<2){
            v=f->after_arm_reads++?0x43:0x4b;
        } else v=f->status;
        break;
    default:
        for(i=1;i<16;i++)
            if(addr==M085_HP0_BASE+M085_XMPU_REGION(i)+12){*out=0;return 0;}
        assert(!"unexpected MMIO");
    }
    *out=v;return 0;
}
static int barrier(void *ctx)
{
    struct fixture *f=ctx;f->barriers++;return f->barrier_error;
}
static int arm(void *ctx)
{
    struct fixture *f=ctx;
    f->arms++;
    assert(f->p.arm_attempted && f->p.state==NBO_ARMING && f->owner==1);
    f->status=f->mode==2?0x4b:f->mode==3?0x73:f->mode==4?0x46:0x53;
    return f->arm_error;
}
static const struct nbo_platform ops={acquire,live,owner,read32,barrier,arm};
static int call(struct fixture *f,unsigned op,uint64_t a,uint64_t b)
{
    return nbo_call(&f->p,&ops,f,&f->binding,1,NBO_FID,op,a,b,0);
}
static int claim(struct fixture *f){return call(f,NBO_CLAIM,0,0);}
static int grant(struct fixture *f){return call(f,NBO_ARM,NBO_POOL,NBO_RESERVATION);}
static void terminal(struct fixture *f)
{
    unsigned reads=f->reads,arms=f->arms,acq=f->acquire_calls,barriers=f->barriers;
    assert(f->p.state==NBO_TERMINAL);
    assert(call(f,NBO_LIVE,0,0)==0 && claim(f)==-1 && grant(f)==-1);
    assert(f->reads==reads && f->arms==arms && f->acquire_calls==acq && f->barriers==barriers);
}
int main(void)
{
    struct fixture f;
    unsigned i,negative=0,positive=0;
    /* Exact layouts and immediate/transitional hardware ARM completion. */
    for(i=0;i<3;i++){
        init(&f,i==2?1000:32,16,i!=2);
        assert(f.binding.window==NBO_RESERVATION);
        f.mode=(int)(i==1);
        assert(claim(&f)==0 && f.p.retained && f.p.state==NBO_CLAIMED && !f.arms);
        assert(call(&f,NBO_LIVE,0,0)==0);
        assert(grant(&f)==0 && f.p.state==NBO_ARMED && f.arms==1);
        assert(call(&f,NBO_LIVE,0,0)==1);
        f.status=0x73;
        assert(call(&f,NBO_LIVE,0,0)==1 && f.p.published);
        positive++;
        f.status=0x53;assert(call(&f,NBO_LIVE,0,0)==0);terminal(&f);negative++;
    }
    /* Old service FID, wrong caller, reserved bits and unsupported op. */
    init(&f,32,16,1);
    assert(nbo_call(&f.p,&ops,&f,&f.binding,1,0xc2002001U,NBO_CLAIM,0,0,0)==-1);
    assert(nbo_call(&f.p,&ops,&f,&f.binding,0,NBO_FID,NBO_CLAIM,0,0,0)==-1);
    assert(nbo_call(&f.p,&ops,&f,&f.binding,1,NBO_FID,NBO_CLAIM,0,0,1)==-1);
    assert(call(&f,4,0,0)==-1 && call(&f,5,0,0)==-1);
    assert(!f.acquire_calls && !f.reads && !f.arms);negative+=5;
    for(i=0;i<8;i++){
        init(&f,32,16,1);
        switch(i){
        case 0:f.binding.hidden=31;break;
        case 1:f.binding.lanes=0;break;
        case 2:f.binding.lanes=17;break;
        case 3:f.binding.trace=2;break;
        case 4:f.binding.window++;break;
        case 5:f.binding.base=0x7fef0000;break;
        case 6:f.binding.reservation=65536;break;
        case 7:memset(f.binding.package_sha256,0,32);break;
        }
        assert(claim(&f)==-1 && !f.acquire_calls && !f.reads);terminal(&f);negative++;
    }
    init(&f,32,16,1);f.acquire_rc=1;
    assert(claim(&f)==1 && !f.p.retained && !f.reads);terminal(&f);negative++;
    init(&f,32,16,1);f.acquire_rc=-1;
    assert(claim(&f)==-1 && f.p.retained && !f.reads);terminal(&f);negative++;
    init(&f,32,16,1);f.live=0;
    assert(claim(&f)==-1 && !f.reads);terminal(&f);negative++;
    /* Fail before any PL read if PS, XMPU, or register access is invalid. */
    const uint32_t bad_pre[]={0xffd80000U,0xffd80048U,0xffca3010U,
        M085_HP0_BASE+M085_XMPU_CTRL,M085_HP0_BASE+M085_XMPU_LOCK,
        M085_HP0_BASE+M085_XMPU_ISR,M085_HP0_BASE+M085_XMPU_REGION(0),
        M085_HP0_BASE+M085_XMPU_REGION(0)+4,M085_HP0_BASE+M085_XMPU_REGION(0)+8,
        M085_HP0_BASE+M085_XMPU_REGION(0)+12,M085_HP0_BASE+M085_XMPU_REGION(3)+12};
    for(i=0;i<sizeof(bad_pre)/sizeof(bad_pre[0]);i++){
        init(&f,32,16,1);f.bad_addr=bad_pre[i];f.bad_value=(i==1 || i==5 || i==10)?1:0;
        assert(claim(&f)==-1 && !f.pl_reads && !f.arms);terminal(&f);negative++;
    }
    init(&f,32,16,1);f.bad_addr=M085_HP0_BASE+M085_XMPU_REGION(0);f.bad_value=0x7fe;
    assert(claim(&f)==-1 && !f.pl_reads && !f.arms);terminal(&f);negative++;
    init(&f,32,16,1);f.bad_addr=0xffd80048U;f.read_error=1;
    assert(claim(&f)==-1 && !f.pl_reads);terminal(&f);negative++;
    init(&f,32,16,1);f.barrier_error=1;
    assert(claim(&f)==-1 && !f.pl_reads);terminal(&f);negative++;
    init(&f,32,16,1);f.lost_at=3;
    assert(claim(&f)==-1 && f.reads==1 && !f.pl_reads);terminal(&f);negative++;
    init(&f,32,16,1);f.bad_addr=0xa4001020U;f.bad_value=0x3153504eU;
    assert(claim(&f)==-1 && !f.arms);terminal(&f);negative++;
    init(&f,32,16,1);f.bad_addr=0xa4001080U;f.bad_value=0x00010100U;
    assert(claim(&f)==-1 && !f.arms);terminal(&f);negative++;
    /* Missing/incorrect app descriptor fields and startup state. */
    const uint32_t bad_desc[]={0xa4001020U,0xa4001030U,0xa4001040U,0xa4001050U,
        0xa4001060U,0xa4001070U,0xa4001080U,M085_PROBE_STARTUP_DIAG,
        M085_STARTUP_GATE,M085_PROBE_STATUS};
    for(i=0;i<sizeof(bad_desc)/sizeof(bad_desc[0]);i++){
        init(&f,32,16,1);f.bad_addr=bad_desc[i];f.bad_value=1;
        assert(claim(&f)==-1 && !f.arms);terminal(&f);negative++;
    }
    init(&f,32,16,1);assert(claim(&f)==0);f.owner=0;
    assert(grant(&f)==-1 && !f.arms);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0);
    assert(call(&f,NBO_ARM,NBO_POOL,4608)==-1 && !f.arms);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0);
    assert(call(&f,NBO_ARM,0x7fef0000,NBO_RESERVATION)==-1 && !f.arms);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0);
    f.binding.package_sha256[1]=1;
    assert(grant(&f)==-1 && !f.arms);terminal(&f);negative++;
    for(i=0;i<4;i++){
        init(&f,32,16,1);assert(claim(&f)==0);
        if(i==0)f.arm_error=1;else f.mode=(int)i+1;
        assert(grant(&f)==-1 && f.arms==1 && f.p.arm_attempted);terminal(&f);negative++;
    }
    init(&f,32,16,1);assert(claim(&f)==0 && grant(&f)==0);
    assert(grant(&f)==-1 && f.arms==1);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0 && grant(&f)==0);
    f.owner=0;assert(call(&f,NBO_LIVE,0,0)==0);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0 && grant(&f)==0);
    f.live=0;assert(call(&f,NBO_LIVE,0,0)==0);terminal(&f);negative++;
    init(&f,32,16,1);assert(claim(&f)==0 && grant(&f)==0);
    f.status=0x46;assert(call(&f,NBO_LIVE,0,0)==0);terminal(&f);negative++;
    printf("M08_OPTION_B_PROVIDER_PASS layouts=%u negatives=%u\n",positive,negative);
    return 0;
}
