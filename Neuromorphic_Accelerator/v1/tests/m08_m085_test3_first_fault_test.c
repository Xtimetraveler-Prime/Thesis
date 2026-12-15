/* Actual portable first-fault latch, terminal protocol and client. */
#include <assert.h>
#include <stdio.h>
#include "m085_test3_first_fault.h"
static unsigned reads;
static uint32_t read_word(uint32_t address){
    reads++;
    if(address==0xfd030004U)return 0x07fef060U;
    if(address==0xfd030008U)return 0x280U;
    assert(!"unexpected diagnostic register");return 0;
}
struct model {struct m085_t3_lifetime s;struct m085_t3_fault f;unsigned calls,corrupt;};
static void start(struct model *m,uint32_t event,uint32_t status){
    *m=(struct model){.s={.state=M085_T3_HELD,.sequence=1433}};
    m085_t3_fault_begin(&m->f,&m->s,event);
    m085_t3_observe(&m->s,M085_T3_EVENT,event);
    m085_t3_fault_status(&m->f,event==5?1:2,status);
}
static int exchange(void *ctx,const uint32_t req[7],uint32_t res[7]){
    struct model *m=ctx;m->calls++;
    m085_t3_fault_page(&m->f,&m->s,req,7,res);
    if(m->corrupt)res[3]^=1;
    return 0;
}
static void failed(struct model *m,uint32_t req[7],uint32_t res[7]){
    m085_t3_request(&m->s,1,1,req,7,res);
    assert(res[0]==1 && m->s.state==M085_T3_FAILED);
    m085_t3_fault_note_failure(&m->f,&m->s,req,7,res);
}
int main(void){
    struct model m;
    uint32_t req[7]={0,M085_T3_MAGIC,M085_T3_LIVE,1434,~1434U,0,0},res[7];
    struct m085_t3_fault_report out={0};
    start(&m,5,M085_T3_XPU_MASK);
    m085_t3_fault_xpu(&m.f,0xfd030000U,0,read_word);
    m085_t3_fault_xpu(&m.f,0xdead0000U,4,read_word);
    assert(!reads);
    m085_t3_fault_xpu(&m.f,0xfd030000U,4,read_word);
    assert(reads==2);
    m085_t3_fault_xpu(&m.f,0xfd020000U,2,read_word);
    m085_t3_fault_status(&m.f,1,0);
    m085_t3_fault_close(&m.f,1);
    m085_t3_fault_begin(&m.f,&m.s,4);
    assert(reads==2 && m.f.event==5 && m.f.status==M085_T3_XPU_MASK);
    assert(!m085_t3_read_fault(exchange,&m,req,(uint32_t[7]){0},&out) && !m.calls);
    failed(&m,req,res);
    assert(m085_t3_read_fault(exchange,&m,req,res,&out));
    assert(m.calls==2 && out.event==5 && out.sequence==1434 && out.status==M085_T3_XPU_MASK);
    assert(out.base==0xfd030000U && out.isr==4 && out.raw1==0x07fef060U && out.raw2==0x280U);
    assert(!m085_t3_read_fault(exchange,&m,req,res,&out) && m.calls==3);
    assert(m.s.state==M085_T3_FAILED && m.s.sequence==1433);
    start(&m,5,1);
    m085_t3_fault_xpu(&m.f,0xfd030000U,4,read_word);
    assert(reads==2 && !m.f.base);
    m085_t3_fault_close(&m.f,1);failed(&m,req,res);
    assert(m085_t3_read_fault(exchange,&m,req,res,&out) && out.status==1 && !out.base);
    start(&m,4,0);
    m085_t3_fault_close(&m.f,2);failed(&m,req,res);
    assert(m085_t3_read_fault(exchange,&m,req,res,&out) && out.event==4 && !out.status);
    start(&m,5,1);
    failed(&m,req,res); /* unfinished handler: do not expose partial record */
    assert(!m085_t3_read_fault(exchange,&m,req,res,&out) && m.calls==1);
    start(&m,5,1);m085_t3_fault_close(&m.f,1);failed(&m,req,res);
    m.corrupt=1;
    assert(!m085_t3_read_fault(exchange,&m,req,res,&out) && m.calls==1);
    start(&m,5,1);m085_t3_fault_close(&m.f,1);failed(&m,req,res);
    req[2]=M085_T3_DIAG1;
    m085_t3_fault_page(&m.f,&m.s,req,7,res);assert(res[0]==1);
    req[2]=M085_T3_DIAG0;req[3]++;req[4]=~req[3];
    m085_t3_fault_page(&m.f,&m.s,req,7,res);assert(res[0]==1);
    puts("M085_TEST3_FIRST_FAULT_PASS");
    return 0;
}
