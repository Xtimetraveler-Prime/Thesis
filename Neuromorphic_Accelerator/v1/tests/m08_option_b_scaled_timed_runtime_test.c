/* Exercise actual unchanged runtime with model callbacks, not hardware. */
#define main original_runtime_main
#include "m08_option_b_runtime_test.c"
#undef main
#include "m08_option_b_scaled_timed.h"
struct clock_fixture {na_u64 now;unsigned calls,bad;};
static na_u64 raw_ns(void *x)
{
    struct clock_fixture *c=x;
    c->calls++;
    if(c->bad&&!(c->calls%2))return c->now-1;
    return ++c->now;
}
static void deadline(void *x){(void)x;}
static const struct nb_meter meter={raw_ns,deadline};
int main(void)
{
    struct fixture f;
    struct clock_fixture c={100,0,0};
    na_u8 p[NB_TIMED_BYTES];unsigned i;
    init(&f,1000,1);
    for(i=0;i<1024;i++){
        assert(!nb_timed_frame(&f.s,f.pixels,i,p,&meter,&c));
        assert(na_get(p)==i+1&&na_get(p+48)==1&&na_get(p+52)==3);
        assert(na_get(p+60)==80&&!na_get(p+64)&&!f.mode);
        assert(na_get(p+76)>na_get(p+68));
    }
    assert(f.s.frame==1024&&f.s.bytes==81920&&f.quarantines==0);
    init(&f,1000,1);c.bad=1;c.calls=0;
    assert(nb_timed_frame(&f.s,f.pixels,0,p,&meter,&c)==-1&&f.quarantines==1);
    for(i=0;i<sizeof(p);i++)assert(!p[i]);
    assert(nb_timed_frame(&f.s,f.pixels,1,p,&meter,&c)==-1&&f.quarantines==1);
    init(&f,1000,1);c.bad=0;f.lost=f.calls+30;
    assert(nb_timed_frame(&f.s,f.pixels,0,p,&meter,&c)==-1&&f.quarantines==1);
    for(i=0;i<sizeof(p);i++)assert(!p[i]);
    init(&f,1000,1);
    assert(nb_timed_frame(&f.s,f.pixels,1,p,&meter,&c)==-1&&f.quarantines==1);
    puts("M08_OPTION_B_SCALED_TIMED_RUNTIME_PASS frames=1024 negatives=3");return 0;
}
