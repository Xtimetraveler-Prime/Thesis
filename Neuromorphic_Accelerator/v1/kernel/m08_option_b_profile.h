/* SPDX-License-Identifier: MIT
 * Distinct source-only Option B profile; no change to accepted runtime.
 * Exclusive software-wall spans, not PL-only/SMC-only measurements.
 */
#ifndef M08_OPTION_B_PROFILE_H
#define M08_OPTION_B_PROFILE_H
#include "m08_option_b_timed.h"
enum nbp_bucket {
    NBP_RESIDUAL, NBP_DEADLINE, NBP_ENCODE, NBP_LIVE,
    NBP_INPUT_WRITE, NBP_CONTROL_WRITE, NBP_POLL,
    NBP_READ_CHECK, NBP_PRIVATE_COMMIT, NBP_BUCKETS
};
struct nb_profile {
    const struct nb_meter *meter;
    void *ctx;
    na_u64 start,last,ns[NBP_BUCKETS],samples;
    na_u32 calls[NBP_BUCKETS];
    unsigned bad,active;
};
static inline void nbp_stamp(struct nb_profile *p,unsigned bucket)
{
    na_u64 now=p->meter->raw_ns(p->ctx);
    p->samples++;
    if(now<p->last){p->bad=1;return;}
    p->ns[bucket]+=now-p->last;p->last=now;
}
static inline void nbp_enter(struct nb_profile *p,unsigned bucket)
{
    nbp_stamp(p,NBP_RESIDUAL);
    if(p->calls[bucket]==0xffffffffU)p->bad=1;
    else p->calls[bucket]++;
}
static inline int nbp_live(struct nb_profile *p,struct nb_session *s)
{
    int rc;nbp_enter(p,NBP_LIVE);rc=nb_live(s);nbp_stamp(p,NBP_LIVE);return rc;
}
static inline int nbp_expect(struct nb_profile *p,struct nb_session *s,na_u32 off,na_u32 v)
{
    int rc;nbp_enter(p,NBP_READ_CHECK);rc=nb_expect(s,off,v);nbp_stamp(p,NBP_READ_CHECK);return rc;
}
static inline int nbp_read(struct nb_profile *p,struct nb_session *s,na_u32 off,na_u32 *v)
{
    int rc;nbp_enter(p,NBP_READ_CHECK);rc=nb_read(s,off,v);nbp_stamp(p,NBP_READ_CHECK);return rc;
}
static inline int nbp_write(struct nb_profile *p,struct nb_session *s,na_u32 off,na_u32 v)
{
    unsigned b=off==0x30?NBP_INPUT_WRITE:NBP_CONTROL_WRITE;
    int rc;nbp_enter(p,b);rc=nb_write(s,off,v);nbp_stamp(p,b);return rc;
}
static inline int nbp_wait(struct nb_profile *p,struct nb_session *s,na_u32 want)
{
    int rc;nbp_enter(p,NBP_POLL);rc=nb_wait(s,want);nbp_stamp(p,NBP_POLL);return rc;
}
static inline int nbp_encode(struct nb_profile *p,const na_u8 *pixels,unsigned tick,na_u8 *row)
{
    int rc;nbp_enter(p,NBP_ENCODE);rc=nb_encode(pixels,tick,row);nbp_stamp(p,NBP_ENCODE);return rc;
}
/* Derived verbatim from nb_run except the named wrappers above.
 * Timed entry below admits trace-off only. Regression checks projection. */
static inline int nbp_run(struct nb_profile *p,struct nb_session *s,const na_u8 *pixels,unsigned bytes,
                         struct nb_result *out,struct nb_observation *trace,unsigned trace_rows)
{
    unsigned t,w,i,best=0,mode=trace!=0;
    na_u32 frame,reads,transferred,counts[10];
    if(!out)return -1;
    memset(out,0,sizeof(*out));
    if(!s||!s->started||s->failed)return -1;
    if(s->busy||!pixels||bytes!=784||s->frame==0xffffffffU||
       (mode?(!s->trace_cap||trace_rows!=26*(s->hidden+10)):trace_rows!=0))
        return nb_fail(s);
    s->busy=1;frame=s->frame+1;memset(s->counts,0,sizeof(s->counts));
    if(!nbp_live(p,s)||!nbp_expect(p,s,NB_STATUS,NB_READY)||!nbp_expect(p,s,20,1)||
       !nbp_expect(p,s,0x40,s->reads)||!nbp_expect(p,s,0x48,s->bytes)||
       !nbp_write(p,s,0x20,frame)||!nbp_live(p,s)||!nbp_write(p,s,0x24,mode))goto fail;
    for(t=0;t<NB_ROWS;t++){
        if(!nbp_live(p,s)||!nbp_encode(p,pixels,t,s->bitmap)||!nbp_wait(p,s,NB_LOAD))goto fail;
        for(w=0;w<NB_WORDS;w++){
            if(t==24&&w==27&&!nbp_live(p,s))goto fail;
            if(!nbp_write(p,s,0x30,na_get(s->bitmap+4*w)))goto fail;
        }
    }
    if(mode)for(t=0;t<26;t++)
        if(!nb_trace_tick(s,t,trace+t*(s->hidden+10)))goto fail;
    if(!nbp_wait(p,s,NB_RESULT)||!nbp_live(p,s)||!nbp_expect(p,s,20,1)||
       !nbp_expect(p,s,24,frame)||!nbp_expect(p,s,28,25))goto fail;
    for(i=0;i<10;i++){
        if(!nbp_read(p,s,0x50+4*i,&counts[i])||counts[i]>25||
           (mode&&counts[i]!=s->counts[s->hidden+i]))goto fail;
        if(counts[i]>counts[best])best=i;
    }
    if(!nbp_expect(p,s,0x78,best))goto fail;
    for(i=0;i<32;i++)if(!nbp_expect(p,s,0x100+4*i,0))goto fail; /* empty drain hidden */
    if(!nbp_read(p,s,0x40,&reads)||reads<s->reads||!nbp_expect(p,s,0x44,0)||
       !nbp_read(p,s,0x48,&transferred)||transferred<s->bytes||
       (transferred-s->bytes)%16||
       reads-s->reads>(transferred-s->bytes)/16||
       (transferred-s->bytes)/16>16ULL*(reads-s->reads)||
       !nbp_expect(p,s,NB_STATUS,NB_RESULT)||!nbp_expect(p,s,24,frame)||
       !nbp_live(p,s)||!nbp_write(p,s,0x7c,frame)||!nbp_wait(p,s,NB_READY)||!nbp_live(p,s))goto fail;
    out->frame=frame;out->prediction=best;memcpy(out->counts,counts,sizeof(counts));
    out->reads=reads-s->reads;out->bytes=transferred-s->bytes;
    s->reads=reads;s->bytes=transferred;s->frame=frame;s->busy=0;out->valid=1;return 0;
fail:
    if(mode)memset(trace,0,trace_rows*sizeof(*trace));
    memset(out,0,sizeof(*out));return nb_fail(s);
}
static inline int nbp_finish(struct nb_profile *p)
{
    na_u64 sum=0,calls=0;
    unsigned i;
    nbp_stamp(p,NBP_RESIDUAL);
    p->active=0;
    if(p->bad||!p->start||p->last<=p->start||
       p->last-p->start>NB_SERVICE_LIMIT_NS)return 0;
    for(i=0;i<NBP_BUCKETS;i++){sum+=p->ns[i];calls+=p->calls[i];}
    return sum==p->last-p->start && p->samples==2+2*calls &&
        !p->calls[NBP_RESIDUAL] && p->calls[NBP_DEADLINE]==1 &&
        p->calls[NBP_ENCODE]==25 && p->calls[NBP_LIVE]==32 &&
        p->calls[NBP_INPUT_WRITE]==700 && p->calls[NBP_CONTROL_WRITE]==3 &&
        p->calls[NBP_POLL]==27 && p->calls[NBP_READ_CHECK]==55 &&
        p->calls[NBP_PRIVATE_COMMIT]==1;
}
/* Distinct private sidecar: original 84B numeric+timestamp prefix,
 * then 9 LE u64 exclusive ns, 9 LE u32 calls, LE u64 sample count. */
#define NBP_FRAME_BYTES (NB_TIMED_BYTES+12U*NBP_BUCKETS+8U)
static inline int nbp_timed_frame(struct nb_session *s,const na_u8 *pixels,
    unsigned index,na_u8 *out,const struct nb_meter *meter,void *ctx)
{
    struct nb_profile p;
    struct nb_result r;
    unsigned i;
    if(!out)return -1;
    memset(out,0,NBP_FRAME_BYTES);
    if(!s||!s->started||s->failed)return -1;
    if(!meter||!meter->raw_ns||!meter->deadline||index>=1024||
       s->frame!=index||(s->hidden!=32&&s->hidden!=1000)||s->trace_cap!=1)
        return nb_fail(s);
    memset(&p,0,sizeof(p));p.meter=meter;p.ctx=ctx;
    p.start=p.last=meter->raw_ns(ctx);p.samples=1;p.active=1;
    nbp_enter(&p,NBP_DEADLINE);meter->deadline(ctx);nbp_stamp(&p,NBP_DEADLINE);
    if(nbp_run(&p,s,pixels,784,&r,NULL,0)||!r.valid||r.frame!=index+1||
       !nbp_live(&p,s))goto fail;
    nbp_enter(&p,NBP_PRIVATE_COMMIT);
    na_put(out,r.frame);na_put(out+4,r.prediction);
    for(i=0;i<10;i++)na_put(out+8+4*i,r.counts[i]);
    na_put(out+48,1);na_put(out+52,r.reads);na_put(out+56,0);
    na_put(out+60,r.bytes);na_put(out+64,0);
    /* Last clock read in nbp_finish is the service end. Profile
     * bookkeeping after this cut and final guard remain outside. */
    nbp_stamp(&p,NBP_PRIVATE_COMMIT);
    if(!nbp_finish(&p)||!nb_guard(s))goto fail;
    nb_put64(out+68,p.start);nb_put64(out+76,p.last);
    for(i=0;i<NBP_BUCKETS;i++){
        nb_put64(out+84+8*i,p.ns[i]);
        na_put(out+84+8*NBP_BUCKETS+4*i,p.calls[i]);
    }
    nb_put64(out+84+12*NBP_BUCKETS,p.samples);
    return 0;
fail:
    memset(out,0,NBP_FRAME_BYTES);return nb_fail(s);
}
#endif
