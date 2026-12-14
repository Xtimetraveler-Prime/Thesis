/* Actual unchanged general NPS1 provider; modeled platform witnesses only. */
#define main existing_provider_regression
#include "m08_application_provider_test.c"
#undef main

static void ready(struct fixture *f)
{
    init(f,1000,8,0);
    assert(f->binding.window==97536U && NPS_VERSION==0x10000U);
    assert(claim(f)==0 && grant(f)==0);
}
int main(void)
{
    struct fixture f;
    unsigned before,i;
    ready(&f);
    before=f.live_calls;
    assert(call(&f,NPS_LIVE,0,0)==1);
    assert(f.live_calls-before==96U);
    f.status=0x73;
    before=f.live_calls;
    assert(call(&f,NPS_LIVE,0,0)==1);
    assert(f.live_calls-before==96U);
    for(i=1;i<=96U;i++){
        ready(&f);
        before=f.live_calls;
        f.lost_at=before+i;
        assert(call(&f,NPS_LIVE,0,0)==0);
        assert(f.live_calls==before+i);
        terminal(&f);
    }
    puts("M08_TRACK_B_TRACE_OFF_LIFETIME_PASS live=96 fault_positions=96");
    return 0;
}
