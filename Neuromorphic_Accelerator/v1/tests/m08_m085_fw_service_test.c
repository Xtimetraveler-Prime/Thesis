/* Host test of actual portable EL3 service with explicit synthetic platform. */
#include <assert.h>
#include <stdio.h>
#include "m08_m085_fw_service.h"
struct model {
    unsigned status, locks, reads, writes, live_calls;
    int lock_rc, route, read_rc, command_rc, no_effect, race, lose_after;
};
static int lock(void *p){struct model *m=p;m->locks++;return m->lock_rc;}
static int live(void *p){struct model *m=p;m->live_calls++;return m->route;}
static int status(void *p,uint32_t *v){
    struct model *m=p;assert(m->route==1);m->reads++;*v=m->status;
    if(m->lose_after)m->route=0;
    return m->read_rc;
}
static int command(void *p,uint32_t v){
    struct model *m=p;assert(m->route==1 && (v==1||v==2));m->writes++;
    if(!m->no_effect)m->status=v==1?0x4b:(m->race?0x62:0x42);
    return m->command_rc;
}
static const struct m085_fw_ops ops={lock,live,status,command};
static struct m085_fw_service s;
static struct model m;
static unsigned cases;
static void fresh(void){s=(struct m085_fw_service){0};m=(struct model){.status=0x40,.route=1};}
static int call(unsigned op,uint64_t a,uint64_t b){return m085_fw_call(&s,&ops,&m,1,op,a,b);}
static void claim(void){assert(!call(M085_FW_CLAIM,0,0));assert(s.locked && s.state==M085_FW_CLAIMED);}
static void arm(void){claim();assert(!call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES));assert(s.state==M085_FW_ARMED);}
static void fault(void){
    unsigned r=m.reads,w=m.writes,l=m.locks;
    assert(s.state==M085_FW_FAULT && s.locked);
    assert(!call(M085_FW_LIVE,0,0) && !call(M085_FW_LIVE,1,0));
    assert(call(M085_FW_CLAIM,0,0) && call(M085_FW_RELEASE,0,0) &&
           call(M085_FW_REVOKE,0,0) && call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES));
    assert(m.reads==r && m.writes==w && m.locks==l);cases++;
}
int main(void){
    fresh();assert(m085_fw_call(&s,&ops,&m,0,M085_FW_CLAIM,0,0));
    assert(call(0,0,0) && call(6,0,0) && call(M085_FW_CLAIM,1,0));
    assert(!call(M085_FW_LIVE,0,0) && !call(M085_FW_LIVE,2,0));
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES) && !m.locks && !m.reads && !m.writes);cases++;
    fresh();assert(m085_fw_call(&s,NULL,&m,1,M085_FW_CLAIM,0,0)==1);
    assert(s.state==M085_FW_CLOSED && !m.locks);cases++;
    fresh();m.lock_rc=1;assert(call(M085_FW_CLAIM,0,0)==1 && !s.locked && !m.reads);
    assert(call(M085_FW_CLAIM,0,0));cases++;
    fresh();m.lock_rc=-1;assert(call(M085_FW_CLAIM,0,0)==-1 && !m.reads);fault();
    fresh();m.route=0;assert(call(M085_FW_CLAIM,0,0)==-1 && !m.reads);fault();
    fresh();m.read_rc=-1;assert(call(M085_FW_CLAIM,0,0)==-1 && m.reads==1);fault();
    fresh();m.lose_after=1;assert(call(M085_FW_CLAIM,0,0)==-1 && m.reads==1);fault();
    for(unsigned i=0;i<128;i++)if(i!=0x40){
        fresh();m.status=i;assert(call(M085_FW_CLAIM,0,0)==-1 && !m.writes);fault();
    }
    fresh();claim();assert(call(M085_FW_LIVE,0,0)==1 && !call(M085_FW_LIVE,1,0));
    assert(call(M085_FW_ARM,M085_FW_POOL+1,M085_FW_BYTES)==1);
    assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES-1)==1 && !m.writes);
    assert(!call(M085_FW_RELEASE,0,0) && s.locked && s.state==M085_FW_CLOSED);
    assert(call(M085_FW_CLAIM,0,0));cases++;
    fresh();arm();assert(call(M085_FW_LIVE,1,0)==1 && !call(M085_FW_LIVE,0,0));
    assert(!call(M085_FW_REVOKE,0,0) && m.status==0x42 && m.writes==2);
    assert(call(M085_FW_LIVE,0,0)==1 && !call(M085_FW_RELEASE,0,0));
    assert(s.locked && s.state==M085_FW_CLOSED && call(M085_FW_CLAIM,0,0));cases++;
    fresh();arm();m.status=0x6b;assert(call(M085_FW_LIVE,1,0)==1 && s.published);
    m.status=0x73;assert(call(M085_FW_LIVE,1,0)==1 && s.generation);
    assert(call(M085_FW_REVOKE,0,0) && m.writes==1);fault();
    fresh();arm();m.status=0x6b;assert(call(M085_FW_REVOKE,0,0) && m.writes==1);fault();
    fresh();arm();m.race=1;assert(call(M085_FW_REVOKE,0,0) && m.writes==2);fault();
    fresh();arm();m.status=0x6b;assert(call(M085_FW_LIVE,1,0));m.status=0x4b;
    assert(!call(M085_FW_LIVE,1,0));fault();
    fresh();arm();m.status=0x73;assert(call(M085_FW_LIVE,1,0));m.status=0x6b;
    assert(!call(M085_FW_LIVE,1,0));fault();
    for(unsigned i=0;i<128;i++)if(i!=0x4b && i!=0x6b && i!=0x73){
        fresh();arm();m.status=i;assert(!call(M085_FW_LIVE,1,0));fault();
    }
    fresh();claim();m.no_effect=1;assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1);fault();
    fresh();claim();m.command_rc=-1;assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && m.writes==1);fault();
    fresh();claim();m.route=0;assert(call(M085_FW_ARM,M085_FW_POOL,M085_FW_BYTES)==-1 && !m.writes);fault();
    fresh();arm();m.command_rc=-1;assert(call(M085_FW_REVOKE,0,0)==-1 && m.writes==2);fault();
    fresh();arm();m.no_effect=1;assert(call(M085_FW_REVOKE,0,0)==-1);fault();
    fresh();arm();assert(call(M085_FW_RELEASE,0,0)==-1 && m.writes==1);fault();
    fresh();arm();m.route=0;unsigned r=m.reads;assert(!call(M085_FW_LIVE,1,0) && m.reads==r);fault();
    fresh();arm();assert(m085_fw_call(&s,&ops,&m,0,M085_FW_REVOKE,0,0));
    assert(m085_fw_call(&s,&ops,NULL,1,M085_FW_REVOKE,0,0) && m.writes==1);
    assert(call(M085_FW_LIVE,1,0)==1);cases++;
    printf("M085_FW_SERVICE_PASS cases=%u\n",cases);
    return 0;
}
