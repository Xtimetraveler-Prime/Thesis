#include <assert.h>
#include <string.h>
#include "m085_hp0_xmpu.h"
struct fixture {uint32_t regs[128];unsigned writes,barriers,fail;};
static uint32_t rd(void *p,uint32_t a) {
    struct fixture *f=p; assert(a>=M085_HP0_BASE && a<M085_HP0_BASE+512 && !(a&3));
    return f->regs[(a-M085_HP0_BASE)/4];
}
static void wr(void *p,uint32_t a,uint32_t v) {
    struct fixture *f=p; unsigned o=(a-M085_HP0_BASE)/4;
    assert(a>=M085_HP0_BASE && a<M085_HP0_BASE+512 && !(a&3));
    assert(o!=M085_XMPU_ISR/4 && !f->regs[M085_XMPU_LOCK/4]);
    ++f->writes;
    if(f->writes!=f->fail)f->regs[o]=v;
}
static void barrier(void *p){((struct fixture *)p)->barriers++;}
static void reset(struct fixture *f){
    memset(f,0,sizeof(*f));f->regs[0]=M085_XMPU_CTRL_RESET;
    for(unsigned i=0;i<16;i++)f->regs[(M085_XMPU_REGION(i)+12)/4]=8;
}
int main(void) {
    struct fixture f;
    const struct m085_xmpu_io io={rd,wr,barrier};
    reset(&f);
    assert(m085_hp0_install(&io,&f));
    assert(f.writes==7 && f.barriers==7 && m085_hp0_policy_matches(&io,&f,1));
    assert(f.regs[0]==8 && f.regs[3]==0x100000 && f.regs[8]==1);
    assert(f.regs[64]==0x7fe && f.regs[65]==0x7fe && f.regs[66]==0x03ff0280 && f.regs[67]==7);
    assert(!m085_hp0_install(&io,&f) && f.writes==7);
    for(unsigned i=1;i<=7;i++){
        reset(&f);f.fail=i;
        assert(!m085_hp0_install(&io,&f));assert(f.writes==i);
        assert(!f.regs[M085_XMPU_LOCK/4]);
    }
    for(unsigned i=0;i<16;i++){
        reset(&f);f.regs[(M085_XMPU_REGION(i)+12)/4]|=1;
        assert(!m085_hp0_install(&io,&f) && f.writes==0);
    }
    reset(&f);f.regs[M085_XMPU_ISR/4]=1;
    assert(!m085_hp0_install(&io,&f) && f.writes==0);
    reset(&f);f.regs[M085_XMPU_LOCK/4]=1;
    assert(!m085_hp0_install(&io,&f) && f.writes==0);
    reset(&f);assert(m085_hp0_install(&io,&f));f.regs[66]^=1;
    assert(!m085_hp0_policy_matches(&io,&f,1));
    return 0;
}
