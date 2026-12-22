/* Scaled traced NBO1 actual provider; modeled platform witnesses only. */
#define main existing_provider_regression
#include "m08_option_b_provider_test.c"
#undef main

static void ready(struct fixture *f, unsigned published)
{
    init(f,1000,16,1);
    assert(f->binding.window==1048576U && NBO_VERSION==0x10000U);
    assert(claim(f)==0 && grant(f)==0);
    if(published){
        f->status=0x73;
        assert(call(f,NBO_LIVE,0,0)==1 && f->p.published);
    }
}

int main(void)
{
    struct fixture f;
    unsigned before,i,published;
    for(published=0;published<2;published++){
        ready(&f,published);
        before=f.live_calls;
        assert(call(&f,NBO_LIVE,0,0)==1);
        assert(f.live_calls-before==96U);
        for(i=1;i<=96;i++){
            ready(&f,published);
            before=f.live_calls;
            f.lost_at=before+i;
            assert(call(&f,NBO_LIVE,0,0)==0);
            assert(f.live_calls==before+i);
            terminal(&f);
        }
    }
    /* An actual compact descriptor cannot satisfy a scaled binding. */
    init(&f,1000,16,1);
    f.bad_addr=0xa4001040U;f.bad_value=(32U<<16)|(16U<<8)|1U;
    assert(claim(&f)==-1 && !f.arms);terminal(&f);
    puts("M08_OPTION_B_TRACK_B_LIFETIME_PASS live=96 fault_positions=192");
    return 0;
}
