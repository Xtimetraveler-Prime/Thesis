/* SPDX-License-Identifier: MIT
 * PC-only instrumentation perturbation experiment using actual timed runtime
 * and existing independent bitmap/MMIO model. No hardware callbacks.
 */
#define _GNU_SOURCE
#include <time.h>
#include <inttypes.h>
#define main original_runtime_main
#include "m08_option_b_runtime_test.c"
#undef main
#ifndef BENCH_HIDDEN
#error "explicit geometry required"
#endif
#if BENCH_HIDDEN == 1000
#include "m08_option_b_scaled_timed.h"
/* Scaled and compact timed helpers share types and helper names. The
 * Python runner proves the only differences are guard and hidden check. */
#define M08_OPTION_B_TIMED_H
#elif BENCH_HIDDEN != 32
#error "unsupported geometry"
#endif
#include "m08_option_b_profile.h"
#define PAIRS 128U
#define WARMUP 8U
#define CAL_PAIRS 128U
#define TRACE_CAP 4096U
struct event {na_u32 kind,off,value,rc;};
struct bench {
    struct fixture f;
    struct event events[TRACE_CAP];
    unsigned log,model,ops,n,samples,deadlines;
    na_u64 now,until,budget;
};
struct measured {
    na_u8 capture[NBP_FRAME_BYTES];
    na_u64 service,outer;
    unsigned samples,ops,live,mmio,deadlines;
};
static na_u64 wall(void)
{
    struct timespec t;
    assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));
    return (na_u64)t.tv_sec*1000000000ULL+(na_u64)t.tv_nsec;
}
static void event(struct bench *b,unsigned kind,na_u32 off,na_u32 value,int rc)
{
    b->ops++;
    if(b->log){
        assert(b->n<TRACE_CAP);
        b->events[b->n++]=(struct event){kind,off,value,(na_u32)rc};
    }
}
static void advance(struct bench *b){if(b->model)b->now+=11;}
static int expired(void *x)
{
    struct bench *b=x;int rc;
    advance(b);
    rc=guard(&b->f)||(b->model?b->now:wall())>=b->until;
    event(b,1,0,0,rc);return rc;
}
static int read_cb(void *x,na_u32 off,na_u32 *v)
{
    struct bench *b=x;int rc;
    advance(b);rc=rd(&b->f,off,v);event(b,2,off,rc?0:*v,rc);return rc;
}
static int write_cb(void *x,na_u32 off,na_u32 v)
{
    struct bench *b=x;int rc;
    advance(b);rc=wr(&b->f,off,v);event(b,3,off,v,rc);return rc;
}
static int live_cb(void *x)
{
    struct bench *b=x;int rc;
    advance(b);rc=live(&b->f);event(b,4,0,0,rc);return rc;
}
static void quarantine_cb(void *x)
{
    struct bench *b=x;
    quarantine(&b->f);event(b,5,0,0,0);
}
static const struct nb_io callbacks={read_cb,write_cb,expired,live_cb,quarantine_cb};
static na_u64 clock_cb(void *x)
{
    struct bench *b=x;b->samples++;
    if(b->model){b->now+=7;return b->now;}
    return wall();
}
static void deadline_cb(void *x)
{
    struct bench *b=x;
    b->deadlines++;
    b->until=(b->model?b->now:wall())+b->budget;
    event(b,6,0,0,0);
}
static const struct nb_meter bench_meter={clock_cb,deadline_cb};
static void setup(struct bench *b,unsigned model,unsigned log,na_u64 budget)
{
    memset(b,0,sizeof(*b));init(&b->f,BENCH_HIDDEN,1);
    b->f.s.io=&callbacks;b->f.s.ctx=b;
    b->model=model;b->log=log;b->now=100;b->budget=budget;
}
static na_u64 read64(const na_u8 *p)
{return (na_u64)na_get(p)|((na_u64)na_get(p+4)<<32);}
static int call_frame(struct bench *b,unsigned profile,unsigned i,na_u8 *p)
{
    return profile?nbp_timed_frame(&b->f.s,b->f.pixels,i,p,&bench_meter,b):
        nb_timed_frame(&b->f.s,b->f.pixels,i,p,&bench_meter,b);
}
static void measure(struct bench *b,unsigned profile,unsigned i,struct measured *m)
{
    unsigned j,live_before=b->f.live_calls,mmio_before=b->f.calls;
    na_u64 begin,end;
    b->samples=b->ops=b->n=b->deadlines=0;
    for(j=0;j<784;j++)b->f.pixels[j]=(na_u8)(j*17+13+i*37);
    begin=b->model?b->now:wall();
    assert(!call_frame(b,profile,i,m->capture));
    end=b->model?b->now:wall();
    m->outer=end-begin;m->service=read64(m->capture+76)-read64(m->capture+68);
    m->samples=b->samples;m->ops=b->ops;m->deadlines=b->deadlines;
    m->live=b->f.live_calls-live_before;m->mmio=b->f.calls-mmio_before;
    assert(m->service>0&&m->outer>=m->service&&m->live==32&&m->deadlines==1);
    assert(m->samples==(profile?1690:2));
    if(profile)assert(read64(m->capture+192)==m->samples);
}
static void equal(const struct measured *a,const struct measured *b)
{
    assert(!memcmp(a->capture,b->capture,68));
    assert(a->ops==b->ops&&a->live==b->live&&a->mmio==b->mmio&&a->deadlines==b->deadlines);
}
static struct bench a,b;
static void model_check(void)
{
    struct measured x,y;
    na_u64 budget;
    unsigned i,ops;
    setup(&a,1,1,5000000000ULL);setup(&b,1,1,5000000000ULL);
    measure(&a,0,0,&x);measure(&b,1,0,&y);equal(&x,&y);
    assert(a.n==b.n&&a.n==x.ops&&a.n>0);
    assert(!memcmp(a.events,b.events,a.n*sizeof(a.events[0])));
    assert(y.service-x.service==1688U*7U&&y.outer-x.outer==1688U*7U);
    /* A positive control for observer effect: exactly enough fake deadline
     * for the baseline's final guard, deliberately not the profile.
     * This is not a proposed device deadline or measured hardware budget. */
    budget=a.now-(a.until-a.budget)+1;
    setup(&a,1,1,budget);setup(&b,1,1,budget);
    measure(&a,0,0,&x);
    memset(y.capture,0xa5,sizeof(y.capture));
    assert(call_frame(&b,1,0,y.capture)==-1&&b.f.s.failed&&b.f.quarantines==1);
    for(i=0;i<sizeof(y.capture);i++)assert(!y.capture[i]);
    ops=b.ops;
    assert(call_frame(&b,1,0,y.capture)==-1&&b.ops==ops&&b.f.quarantines==1);
    printf("MODEL %u %" PRIu64 " %u %u %u %" PRIu64 " 1\n",
           BENCH_HIDDEN,(uint64_t)(1688U*7U),x.samples,1690U,x.ops,(uint64_t)budget);
}
int main(void)
{
    struct measured x,y;
    unsigned i;
    model_check();
    setup(&a,0,0,5000000000ULL);setup(&b,0,0,5000000000ULL);
    /* Independent sessions, matched deterministic pixels, counterbalanced
     * order. Warmup excluded. Timing logging is outside service. */
    for(i=0;i<PAIRS+WARMUP;i++){
        if(i%2){measure(&b,1,i,&y);measure(&a,0,i,&x);}
        else {measure(&a,0,i,&x);measure(&b,1,i,&y);}
        equal(&x,&y);
        if(i>=WARMUP)printf("PAIR %u %u %u %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %u %u %u %u\n",
            BENCH_HIDDEN,i-WARMUP,i%2,(uint64_t)x.service,(uint64_t)y.service,
            (uint64_t)x.outer,(uint64_t)y.outer,x.samples,y.samples,x.ops,x.mmio);
    }
    assert(!a.f.quarantines&&!b.f.quarantines);
    for(i=0;i<CAL_PAIRS;i++){
        na_u64 x0=wall(),x1=wall();
        assert(x1>=x0);
        printf("CAL %u %u %" PRIu64 "\n",BENCH_HIDDEN,i,(uint64_t)(x1-x0));
    }
    printf("M08_OPTION_B_OVERHEAD_MODEL_PASS hidden=%u pairs=%u\n",BENCH_HIDDEN,PAIRS);
    return 0;
}
