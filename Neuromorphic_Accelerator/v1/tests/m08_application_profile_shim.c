/* Real generated C runtime; deterministic fake clock, not timing evidence. */
#include <stdlib.h>
#include "m08_application_native.h"
static na_u64 clock_tick=100;
static na_u64 fake_clock(void){return ++clock_tick;}
struct na_session *new_session(void){return calloc(1,sizeof(struct na_session));}
void delete_session(struct na_session *s){free(s);}
int init_session(struct na_session *s,const struct na_io *io,void *ctx,
                 const struct na_model *m,na_u32 polls){return na_init(s,io,ctx,m,polls);}
int run_session(struct na_session *s,const na_u8 *p,unsigned n,struct na_result *r,
                struct na_row *rows,unsigned count)
{
    int rc;
    np_begin(fake_clock(),fake_clock);
    rc=na_run(s,p,n,r,rows,count);
    if(rc){np_abort();return rc;}
    if(!np_finish(fake_clock()) || np.entries[NP_ENCODE]!=26 ||
       np.entries[NP_ACCUM]!=26 || np.entries[NP_WAIT]!=27 ||
       np.entries[NP_DECODE]!=27*s->groups)return -2;
    return 0;
}
int failed_session(struct na_session *s){return s->failed;}
int accounting(void)
{
    unsigned a,b;
    struct np_cal c;
    clock_tick=100;
    np_begin(100,fake_clock);
    a=np_enter(NP_WAIT);b=np_enter(NP_MMIO);
    np_leave(b);np_leave(a);
    if(!np_finish(fake_clock()) || np.ns[NP_WAIT]!=2 || np.ns[NP_MMIO]!=1 ||
       np.ns[NP_RESIDUAL]!=2 || np.samples!=6)return 1;
    np_begin(100,fake_clock);a=np_enter(NP_SMC);
    if(np_finish(fake_clock()))return 2;
    np_begin(100,fake_clock);a=np_enter(NP_WAIT);b=np_enter(NP_MMIO);
    np_leave(a);np_leave(b);if(np_finish(fake_clock()))return 3;
    np_begin(clock_tick+10,fake_clock);np_enter(NP_SMC);
    if(np_finish(clock_tick+20))return 4;
    np_begin(clock_tick,fake_clock);np_enter(NP_WAIT);np_abort();
    if(np_finish(fake_clock()))return 5;
    if(!np_calibrate(&c,fake_clock) || c.min!=1 || c.max!=1 || c.sum!=128)return 6;
    return 0;
}
