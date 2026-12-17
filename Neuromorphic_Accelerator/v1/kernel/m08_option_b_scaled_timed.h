/* SPDX-License-Identifier: MIT
 * Timed compact population frame; private until the complete owner accepts.
 * Raw ns clock is supplied by the owner, not PL cycles. No new authority.
 */
#ifndef M08_OPTION_B_SCALED_TIMED_H
#define M08_OPTION_B_SCALED_TIMED_H
#include "m08_option_b_runtime.h"
#define NB_TIMED_BYTES 84U
#define NB_SERVICE_LIMIT_NS 5000000000ULL
struct nb_meter {
    na_u64 (*raw_ns)(void *);
    void (*deadline)(void *);
};
static inline void nb_put64(na_u8 *p,na_u64 v)
{
    na_put(p,(na_u32)v);na_put(p+4,(na_u32)(v>>32));
}
static inline int nb_timed_frame(struct nb_session *s,const na_u8 *pixels,
    unsigned index,na_u8 *p,const struct nb_meter *meter,void *ctx)
{
    struct nb_result r;
    unsigned i;
    na_u64 start,end;
    if(!p)return -1;
    memset(p,0,NB_TIMED_BYTES);
    if(!s||!s->started||s->failed)return -1;
    if(!meter||!meter->raw_ns||!meter->deadline||index>=1024||
       s->frame!=index||s->hidden!=1000||s->trace_cap!=1)return nb_fail(s);
    start=meter->raw_ns(ctx);
    meter->deadline(ctx);
    if(nb_run(s,pixels,784,&r,NULL,0)||!r.valid||r.frame!=index+1||
       !nb_live(s))goto fail;
    na_put(p,r.frame);na_put(p+4,r.prediction);
    for(i=0;i<10;i++)na_put(p+8+4*i,r.counts[i]);
    na_put(p+48,1);na_put(p+52,r.reads);na_put(p+56,0);
    na_put(p+60,r.bytes);na_put(p+64,0);
    end=meter->raw_ns(ctx);
    if(!start||end<=start||end-start>NB_SERVICE_LIMIT_NS||!nb_guard(s))goto fail;
    nb_put64(p+68,start);nb_put64(p+76,end);return 0;
fail:
    memset(p,0,NB_TIMED_BYTES);return nb_fail(s);
}
#endif
