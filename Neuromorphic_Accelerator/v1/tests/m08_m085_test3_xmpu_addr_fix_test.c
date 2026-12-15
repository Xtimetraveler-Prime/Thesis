/* Real corrected installer with independent UG1087 field-decode oracle.
 * Software model only; no claim of silicon or bus isolation proof. */
#include <assert.h>
#include <stdio.h>
#include "m085_hp0_xmpu_addr_fix.h"

struct mock { uint32_t reg[128]; unsigned writes; };
static uint32_t rd(void *p,uint32_t a)
{
    struct mock *m=p;
    assert(a>=M085_HP0_BASE && a-M085_HP0_BASE<sizeof(m->reg));
    return m->reg[(a-M085_HP0_BASE)/4U];
}
static void wr(void *p,uint32_t a,uint32_t v)
{
    struct mock *m=p;
    assert(m->reg[M085_XMPU_LOCK/4U]==0);
    m->reg[(a-M085_HP0_BASE)/4U]=v;
    m->writes++;
}
static void barrier(void *p){(void)p;}
/* Independently reconstruct PA[39:20] from register bits[27:8].
 * A one-MiB inclusive end follows UG1087/UG1085, not QEMU end math. */
static uint64_t base(uint32_t word)
{
    return ((uint64_t)((word>>8)&0xfffffU))<<20;
}
static int permits(struct mock *m,uint64_t addr,uint32_t mid,int secure,int write)
{
    uint32_t start=m->reg[0x100/4],end=m->reg[0x104/4];
    uint32_t master=m->reg[0x108/4],cfg=m->reg[0x10c/4];
    uint32_t mask=(master>>16)&0x3ffU;
    return (cfg&1U) && addr>=base(start) && addr<=base(end)+0xfffffU &&
           (mid&mask)==(master&mask) && secure && !(cfg&8U) &&
           (cfg&(write?4U:2U));
}
int main(void)
{
    struct m085_xmpu_io io={rd,wr,barrier};
    struct mock m={{0},0};
    m.reg[0]=0xb;
    assert(m085_hp0_install(&io,&m));
    assert(m.writes==7 && m.reg[0x20/4]==1);
    assert(m.reg[0x100/4]==0x7fe00 && m.reg[0x104/4]==0x7fe00);
    assert(m.reg[0x108/4]==0x03ff0280 && m.reg[0x10c/4]==7);
    assert(m.reg[0]==8 && m.reg[0xc/4]==0x100000);
    assert(base(m.reg[0x100/4])==0x7fe00000);
    assert(base(m.reg[0x104/4])+0xfffff==0x7fefffff);
    for(int w=0;w<2;w++){
        assert(permits(&m,0x7fe00000,0x280,1,w));
        assert(permits(&m,0x7fef0000,0x280,1,w));
        assert(permits(&m,0x7fefffff,0x280,1,w));
        assert(!permits(&m,0x7fdfffff,0x280,1,w));
        assert(!permits(&m,0x7ff00000,0x280,1,w));
        assert(!permits(&m,0x00700000,0x280,1,w));
        assert(!permits(&m,0x7fef0000,0x281,1,w));
        assert(!permits(&m,0x7fef0000,0x280,0,w));
    }
    assert(m085_hp0_policy_matches(&io,&m,1));
    assert(!m085_hp0_install(&io,&m) && m.writes==7);
    m.reg[0x100/4]=m.reg[0x104/4]=0x7fe;
    assert(!m085_hp0_policy_matches(&io,&m,1));
    assert(!permits(&m,0x7fef0000,0x280,1,0));
    m.reg[0x100/4]=m.reg[0x104/4]=0x7fe00;
    m.reg[0x11c/4]=1;
    assert(!m085_hp0_policy_matches(&io,&m,1));
    puts("M085_XMPU_ADDRESS_FIELD_PASS");
    return 0;
}
