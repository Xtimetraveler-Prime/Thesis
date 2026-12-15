/* SPDX-License-Identifier: MIT
 * Portable Option A runtime, shared by host tests and dedicated built-in Linux
 * owner. Caller serializes one private session, immutable model and pixels.
 * No ARM, allocation, MMIO address, reset, retry or release operation.
 */
#ifndef M08_APPLICATION_NATIVE_H
#define M08_APPLICATION_NATIVE_H
#ifdef __KERNEL__
#include <linux/types.h>
#include <linux/string.h>
typedef u8 na_u8; typedef u32 na_u32; typedef s32 na_s32; typedef s64 na_s64; typedef u64 na_u64;
#else
#include <stdint.h>
#include <string.h>
typedef uint8_t na_u8; typedef uint32_t na_u32; typedef int32_t na_s32; typedef int64_t na_s64; typedef uint64_t na_u64;
#endif
#define NA_MAX 1010U
#define NA_PAGE 256U
#define NA_PIXELS 784U
#define NA_TICKS 26U
#define NA_MAGIC 0x3150414eU
#define NA_CONFIG 0x10101U
#define NA_CURRENT 0x10102U
#define NA_LIVE 0x10103U
#define NA_TRACE 0x10104U
struct na_io {
    int (*read)(void *,na_u32,na_u32 *);
    int (*write)(void *,na_u32,na_u32);
    int (*stage)(void *,na_u32,const na_u8 *);
    int (*publish)(void *);
    int (*acquire)(void *);
    int (*result)(void *,na_u32,na_u8 *);
    int (*expired)(void *); /* 0 only while within absolute service deadline */
    void (*quarantine)(void *); /* local notification only; no hardware IO */
};
struct na_model {
    na_u32 hidden,lanes,trace;
    const na_s32 *input,*output; /* immutable, row major signed24 effective weights */
    na_u32 input_count,output_count;
    const na_u8 *records; /* actual fresh deployment records, exact 32B/row */
    na_u32 record_bytes;
};
struct na_row {na_u32 count,spike;na_s32 voltage;};
struct na_result {
    na_u32 valid,frame,prediction,counts[10],commands,reads,writes,bytes;
};
struct na_session {
    const struct na_io *io;
    void *ctx;
    struct na_model model;
    na_u32 started,failed,busy,frame,groups,frags,slots,window,polls;
    na_u32 token[3],totals[3];
    struct na_row rows[NA_MAX],next[NA_MAX];
    na_s64 currents[NA_MAX];
    na_u32 events[NA_PIXELS],prior[NA_MAX];
    na_u8 page[NA_PAGE];
};
static inline na_u32 na_get(const na_u8 *p)
{
    return (na_u32)p[0]|((na_u32)p[1]<<8)|((na_u32)p[2]<<16)|((na_u32)p[3]<<24);
}
static inline void na_put(na_u8 *p,na_u32 v)
{
    unsigned i;for(i=0;i<4;i++)p[i]=(na_u8)(v>>(8*i));
}
static inline unsigned na_min(unsigned a,unsigned b){return a<b?a:b;}
static inline unsigned na_rows(const struct na_session *s,unsigned g)
{return na_min(s->model.lanes,s->model.hidden+10-g*s->model.lanes);}
static inline int na_model_valid(const struct na_model *m)
{
    unsigned i,j;
    if(!m || (m->hidden!=32 && m->hidden!=1000) || !m->lanes || m->lanes>16 ||
       m->trace>1 || !m->input || !m->output || !m->records ||
       m->input_count!=m->hidden*NA_PIXELS || m->output_count!=10*m->hidden ||
       m->record_bytes!=32*(m->hidden+10))return 0;
    for(i=0;i<m->input_count;i++)if(m->input[i]<-8388608 || m->input[i]>8388607)return 0;
    for(i=0;i<m->output_count;i++)if(m->output[i]<-8388608 || m->output[i]>8388607)return 0;
    for(i=0;i<m->hidden+10;i++){
        const na_u8 *r=m->records+32*i;
        for(j=0;j<8;j++){
            na_u32 want=j==4?(i<m->hidden?32U:8U):j==7?0x10001000U:0;
            if(na_get(r+4*j)!=want)return 0;
        }
    }
    return 1;
}
static inline int na_fail(struct na_session *s)
{
    if(!s->failed){s->failed=1;s->io->quarantine(s->ctx);}
    return -1;
}
static inline int na_guard(struct na_session *s)
{return !s->failed && !s->io->expired(s->ctx);}
static inline int na_read(struct na_session *s,na_u32 off,na_u32 *v)
{return na_guard(s) && !s->io->read(s->ctx,off,v) && na_guard(s);}
static inline int na_expect(struct na_session *s,na_u32 off,na_u32 want)
{na_u32 v;return na_read(s,off,&v) && v==want;}
static inline int na_token(struct na_session *s,const na_u32 *t)
{return na_expect(s,20,t[0]) && na_expect(s,24,t[1]) && na_expect(s,28,t[2]);}
static inline int na_counters(struct na_session *s,const na_u32 *t)
{return na_expect(s,48,t[0]) && na_expect(s,52,t[1]) && na_expect(s,56,t[2]);}
static inline int na_idle(struct na_session *s)
{
    unsigned st=s->token[0]?3U:1U;
    return na_expect(s,16,st) && na_token(s,s->token) && na_expect(s,16,st);
}
static inline int na_init(struct na_session *s,const struct na_io *io,void *ctx,
                          const struct na_model *m,na_u32 polls)
{
    if(!s || s->started || s->failed || !io || !io->read || !io->write ||
       !io->stage || !io->publish || !io->acquire || !io->result ||
       !io->expired || !io->quarantine || !polls || polls>1000000 ||
       !na_model_valid(m))return -1;
    s->started=1;s->io=io;s->ctx=ctx;s->model=*m;s->polls=polls;
    s->groups=(m->hidden+10+m->lanes-1)/m->lanes;s->frags=(m->lanes+6)/7;
    s->slots=s->groups*s->frags;s->window=NA_PAGE*(s->slots+s->groups);
    if(!na_expect(s,0,0x3143504eU) || !na_expect(s,4,0x10000U) ||
       !na_expect(s,8,(m->hidden<<16)|(m->lanes<<8)|m->trace) ||
       !na_expect(s,12,s->window) || !na_idle(s) || !na_counters(s,s->totals))
        return na_fail(s);
    return 0;
}
static inline void na_header(na_u8 *p,na_u32 kind,na_u32 frame,na_u32 tick,
                            na_u32 group,na_u32 frag,na_u32 length)
{
    na_put(p,NA_MAGIC);na_put(p+4,kind);na_put(p+8,1);na_put(p+12,frame);
    na_put(p+16,tick);na_put(p+20,group);na_put(p+24,frag);na_put(p+28,length);
}
static inline int na_stage(struct na_session *s,unsigned slot)
{return slot<s->slots && na_guard(s) && !s->io->stage(s->ctx,slot,s->page) && na_guard(s);}
static inline int na_decode(struct na_session *s,unsigned frame,unsigned tick,unsigned g)
{
    na_u8 hdr[32];
    unsigned i,j,n=na_rows(s,g),stride=s->model.trace?4:1;
    na_header(hdr,s->model.trace?NA_TRACE:NA_LIVE,frame,tick,g,0,n*stride);
    if(memcmp(hdr,s->page,32))return 0;
    for(j=32+n*stride;j<NA_PAGE;j++)if(s->page[j])return 0;
    for(i=0;i<n;i++){
        unsigned index=g*s->model.lanes+i;
        const na_u8 *r=s->page+32+i*stride;
        struct na_row *v=&s->next[index];
        v->count=r[0]&31U;v->spike=(r[0]>>5)&1U;v->voltage=0;
        if(stride==4){
            na_u32 u=(na_u32)r[1]|((na_u32)r[2]<<8)|((na_u32)r[3]<<16);
            v->voltage=(u&0x800000U)?(na_s32)u-16777216:(na_s32)u;
        }
        if((r[0]&192U) || v->count>tick || (v->spike && (!v->count || v->voltage)) ||
           (!tick && (v->count || v->spike || v->voltage)) ||
           (tick && v->count!=s->rows[index].count+v->spike) ||
           (((tick==1 && index>=s->model.hidden) || (tick==26 && index<s->model.hidden)) &&
            (v->spike || v->voltage)))return 0;
    }
    return 1;
}
static inline int na_exchange(struct na_session *s,unsigned frame,unsigned tick,int config)
{
    unsigned g,f,i,n,nn,pages=0,poll;
    na_u32 target[3]={1,frame,config?0:tick+1},st,expect[3];
    if(!na_idle(s))return na_fail(s);
    for(g=0;g<s->groups;g++){
        n=na_rows(s,g);
        for(f=0;f<(config?(n+6)/7:1);f++){
            memset(s->page,0,NA_PAGE);
            nn=config?na_min(7,n-7*f):n;
            na_header(s->page,config?NA_CONFIG:NA_CURRENT,frame,tick,g,f,nn*(config?32:8));
            if(config)memcpy(s->page+32,s->model.records+32*(g*s->model.lanes+7*f),nn*32);
            else for(i=0;i<n;i++){
                na_u64 v=(na_u64)s->currents[g*s->model.lanes+i];
                na_put(s->page+32+8*i,(na_u32)v);na_put(s->page+36+8*i,(na_u32)(v>>32));
            }
            if(!na_stage(s,config?g*s->frags+f:g))return na_fail(s);
            pages++;
        }
    }
    if(!na_guard(s) || s->io->publish(s->ctx) || !na_idle(s) ||
       s->io->write(s->ctx,32,frame) ||
       !na_expect(s,16,(s->token[0]?3U:1U)|16U) ||
       !na_guard(s) || s->io->write(s->ctx,36,config?0:256U|tick))return na_fail(s);
    for(poll=0;poll<s->polls;poll++){
        if(!na_read(s,16,&st))return na_fail(s);
        if(st==3){
            if(!na_token(s,target) || !na_expect(s,16,3))return na_fail(s);
            break;
        }
        if(st!=0)return na_fail(s);
    }
    if(poll==s->polls || !na_guard(s) || s->io->acquire(s->ctx))return na_fail(s);
    for(g=0;g<s->groups;g++)
        if(!na_guard(s) || s->io->result(s->ctx,s->slots+g,s->page) ||
           !na_decode(s,frame,target[2],g))return na_fail(s);
    expect[0]=s->totals[0]+pages+s->groups;
    expect[1]=s->totals[1]+s->groups;
    expect[2]=s->totals[2]+256U*(pages+2*s->groups);
    if(!na_expect(s,16,3) || !na_token(s,target) || !na_expect(s,16,3) ||
       !na_counters(s,expect) || !na_guard(s))return na_fail(s);
    memcpy(s->rows,s->next,sizeof(s->rows));
    memcpy(s->token,target,sizeof(target));memcpy(s->totals,expect,sizeof(expect));
    return 0;
}
static inline void na_currents(struct na_session *s,const na_u8 *pixels,unsigned tick)
{
    unsigned i,j,n=0,h=s->model.hidden,k=0;
    if(tick<25)for(i=0;i<NA_PIXELS;i++){
        unsigned phase=(tick+17*i)%25;
        if((phase+1)*pixels[i]/255>phase*pixels[i]/255)s->events[n++]=i;
    }
    for(i=0;i<h;i++){
        na_s64 sum=0;
        if(s->rows[i].spike)s->prior[k++]=i;
        for(j=0;j<n;j++)sum+=s->model.input[i*NA_PIXELS+s->events[j]];
        s->currents[i]=sum;
    }
    for(i=0;i<10;i++){
        na_s64 sum=0;
        for(j=0;j<k;j++)sum+=s->model.output[i*h+s->prior[j]];
        s->currents[h+i]=sum;
    }
}
/* Capture is private workspace, usable only when out.valid==1. No capture
 * callback that could publish partial results or modify the input lease.
 * Trace-disabled voltage is stored as zero placeholder, not measured.
 */
static inline int na_run(struct na_session *s,const na_u8 *pixels,unsigned bytes,
                         struct na_result *out,struct na_row *capture,unsigned capture_rows)
{
    unsigned t,i,frame,n;
    na_u32 before[3];
    if(!out)return -1;
    memset(out,0,sizeof(*out));
    if(!s || !s->started || s->failed || s->busy)return -1;
    n=s->model.hidden+10;
    if(!pixels || bytes!=NA_PIXELS || (capture?capture_rows!=NA_TICKS*n:capture_rows!=0) ||
       s->frame==0xffffffffU)return -1;
    s->busy=1;frame=s->frame+1;memcpy(before,s->totals,sizeof(before));
    if(na_exchange(s,frame,0,1))goto bad;
    for(t=0;t<NA_TICKS;t++){
        na_currents(s,pixels,t);
        if(na_exchange(s,frame,t,0))goto bad;
        if(capture)memcpy(capture+t*n,s->rows,n*sizeof(*capture));
    }
    for(i=0;i<10;i++){
        out->counts[i]=s->rows[s->model.hidden+i].count;
        if(out->counts[i]>out->counts[out->prediction])out->prediction=i;
    }
    out->frame=frame;out->commands=27;
    out->reads=s->totals[0]-before[0];out->writes=s->totals[1]-before[1];
    out->bytes=s->totals[2]-before[2];
    s->frame=frame;s->busy=0;out->valid=1;return 0;
bad:
    if(capture)memset(capture,0,capture_rows*sizeof(*capture));
    s->busy=0;return -1;
}
#endif
