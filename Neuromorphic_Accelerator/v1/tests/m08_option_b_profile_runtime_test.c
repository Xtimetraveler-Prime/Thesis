/* Real portable C path and independent model callback fixture. */
#define main original_runtime_main
#include "m08_option_b_runtime_test.c"
#undef main
#include "m08_option_b_profile.h"
struct pclock {na_u64 now;unsigned calls,rollback;};
static na_u64 pnow(void *x)
{
    struct pclock *c=x;c->calls++;
    if(c->rollback==c->calls)return c->now-1;
    return ++c->now;
}
static void pdeadline(void *x){(void)x;}
static const struct nb_meter pm={pnow,pdeadline};
static na_u64 get64(const na_u8 *p)
{return (na_u64)na_get(p)|((na_u64)na_get(p+4)<<32);}
static void zeroed(const na_u8 *p,unsigned n)
{unsigned i;for(i=0;i<n;i++)assert(!p[i]);}
int main(void)
{
    struct fixture a,b;
    struct pclock cb;
    na_u8 plain[NB_TIMED_BYTES],out[NBP_FRAME_BYTES];
    unsigned g,i,k;na_u64 sum;
    for(g=0;g<2;g++){
        init(&a,g?1000:32,1);init(&b,g?1000:32,1);
        cb=(struct pclock){100,0,0};
        for(i=0;i<8;i++){
            /* The accepted timed helper is compact-only; compare the
             * unchanged nb_run + identical final LIVE for scaled too. */
            struct nb_result r;
            unsigned j;
            assert(!nb_run(&a.s,a.pixels,784,&r,NULL,0)&&nb_live(&a.s));
            memset(plain,0,sizeof(plain));
            na_put(plain,r.frame);na_put(plain+4,r.prediction);
            for(j=0;j<10;j++)na_put(plain+8+4*j,r.counts[j]);
            na_put(plain+48,1);na_put(plain+52,r.reads);na_put(plain+60,r.bytes);
            assert(!nbp_timed_frame(&b.s,b.pixels,i,out,&pm,&cb));
            assert(!memcmp(plain,out,68));
            /* Accepted helper performs a final guard, no MMIO or LIVE. */
            assert(a.calls==b.calls&&a.live_calls==b.live_calls);
            assert(a.frame==b.frame&&a.reads==b.reads&&a.bytes==b.bytes);
            sum=0;for(k=0;k<NBP_BUCKETS;k++)sum+=get64(out+84+8*k);
            assert(sum==get64(out+76)-get64(out+68));
            assert(na_get(out+84+8*NBP_BUCKETS+4*NBP_LIVE)==32);
            assert(get64(out+84+12*NBP_BUCKETS)>2);
        }
        assert(!b.quarantines&&b.s.frame==8);
        for(k=0;k<4;k++){
            init(&b,g?1000:32,1);cb=(struct pclock){100,0,0};
            if(k==0)cb.rollback=5;
            if(k==1)b.lost=b.calls+30;
            if(k==2)b.wrong_pred=1;
            assert(nbp_timed_frame(&b.s,b.pixels,k==3?1:0,out,&pm,&cb)==-1);
            assert(b.quarantines==1);zeroed(out,sizeof(out));
            i=b.calls;
            assert(nbp_timed_frame(&b.s,b.pixels,0,out,&pm,&cb)==-1);
            assert(b.calls==i&&b.quarantines==1);
        }
    }
    puts("M08_OPTION_B_PROFILE_RUNTIME_PASS geometries=2 frames=16 negatives=8");
    return 0;
}
