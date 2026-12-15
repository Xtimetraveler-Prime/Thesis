/* SPDX-License-Identifier: MIT
 * NBC1 portable owner-side runtime, no actual allocation, MMIO, SMC,
 * mapping, ARM, retry, or publication. Callbacks must be bound to the
 * reviewed static owner and full NBO1 lifetime provider, not userspace.
 * Trace and result memory remain private until the caller accepts rc=0.
 */
#ifndef M08_OPTION_B_RUNTIME_H
#define M08_OPTION_B_RUNTIME_H
#include "m08_application_native.h" /* unchanged types, endian and integer helpers */
#define NB_MAGIC 0x3143424eU
#define NB_RESERVATION 0x100000U
#define NB_ROWS 25U
#define NB_WORDS 28U
#define NB_STATUS 0x10U
#define NB_READY 1U
#define NB_RESULT 2U
#define NB_TRACE 16U
#define NB_LOAD 32U
struct nb_io {
    int (*read)(void *,na_u32,na_u32 *);
    int (*write)(void *,na_u32,na_u32);
    int (*expired)(void *); /* includes local owner identity checks */
    int (*live)(void *); /* exactly 1 after full protected LIVE */
    void (*quarantine)(void *);
};
struct nb_observation {na_s32 received,saved_current,voltage;na_u32 refractory,count,spike;};
struct nb_result {
    na_u32 valid,frame,prediction,counts[10],reads,bytes;
};
struct nb_session {
    const struct nb_io *io;
    void *ctx;
    unsigned started,failed,busy,frame,hidden,trace_cap,polls;
    na_u32 reads,bytes;
    na_u8 bitmap[NB_WORDS*4];
    na_u32 counts[NA_MAX];
};
static inline int nb_fail(struct nb_session *s)
{
    if(!s->failed){s->failed=1;s->io->quarantine(s->ctx);}
    return -1;
}
static inline int nb_guard(struct nb_session *s)
{return !s->failed&&!s->io->expired(s->ctx);}
static inline int nb_live(struct nb_session *s)
{return nb_guard(s)&&s->io->live(s->ctx)==1&&nb_guard(s);}
static inline int nb_read(struct nb_session *s,na_u32 off,na_u32 *v)
{return nb_guard(s)&&!s->io->read(s->ctx,off,v)&&nb_guard(s);}
static inline int nb_write(struct nb_session *s,na_u32 off,na_u32 v)
{return nb_guard(s)&&!s->io->write(s->ctx,off,v)&&nb_guard(s);}
static inline int nb_expect(struct nb_session *s,na_u32 off,na_u32 v)
{na_u32 got;return nb_read(s,off,&got)&&got==v;}
static inline int nb_status(struct nb_session *s,na_u32 *v)
{return nb_read(s,NB_STATUS,v)&&!(*v&~0x33U);}
static inline int nb_wait(struct nb_session *s,na_u32 want)
{
    unsigned i;na_u32 st;
    for(i=0;i<s->polls;i++){
        if(!nb_status(s,&st))return 0;
        if(st==want)return 1;
        if(st!=0)return 0;
    }
    return 0;
}
static inline int nb_init(struct nb_session *s,const struct nb_io *io,void *ctx,
                          unsigned hidden,unsigned trace,unsigned polls)
{
    if(!s||s->started||s->failed||!io||!io->read||!io->write||!io->expired||
       !io->live||!io->quarantine||(hidden!=32&&hidden!=1000)||trace>1||
       !polls||polls>1000000)return -1;
    s->started=1;s->io=io;s->ctx=ctx;s->hidden=hidden;s->trace_cap=trace;s->polls=polls;
    if(!nb_live(s)||!nb_expect(s,0,NB_MAGIC)||!nb_expect(s,4,0x10000U)||
       !nb_expect(s,8,(hidden<<16)|(16U<<8)|trace)||
       !nb_expect(s,12,NB_RESERVATION)||!nb_expect(s,20,1)||
       !nb_expect(s,NB_STATUS,NB_READY)||!nb_expect(s,0x40,0)||
       !nb_expect(s,0x44,0)||!nb_expect(s,0x48,0)||!nb_live(s))return nb_fail(s);
    return 0;
}
static inline int nb_encode(const na_u8 *pixels,unsigned tick,na_u8 *row)
{
    unsigned i,phase;
    if(!pixels||!row||tick>=NB_ROWS)return 0;
    memset(row,0,NB_WORDS*4);
    for(i=0;i<NA_PIXELS;i++){
        phase=(tick+17*i)%25;
        if((phase+1)*pixels[i]/255>phase*pixels[i]/255)
            row[i/8]|=(na_u8)(1U<<(i%8));
    }
    return 1;
}
static inline int nb_trace_tick(struct nb_session *s,unsigned tick,struct nb_observation *out)
{
    unsigned g,j,k,d,n,l,base,index,hg=(s->hidden+15)/16;
    na_u32 v[4],mask,meta;
    if(!nb_live(s))return 0;
    for(g=0;g<=hg;g++){
        l=g==hg;d=l?0:g*16;base=l?s->hidden:d;
        n=l?10:na_min(16,s->hidden-d);mask=(1U<<n)-1U;
        meta=(mask<<16)|(d<<6)|(l<<5)|tick;
        if(!nb_wait(s,NB_TRACE)||!nb_expect(s,0x34,meta))return 0;
        for(j=0;j<16;j++){
            for(k=0;k<4;k++)if(!nb_read(s,0x80,&v[k]))return 0;
            if(j>=n){if(v[0]||v[1]||v[2]||v[3])return 0;continue;}
            index=base+j;
            na_s32 received=(na_s32)v[0],voltage=(na_s32)v[2];
            unsigned spike=v[3]>>24,count=(v[3]>>16)&255U;
            if(received < -128000 || received > 127000 || v[1] ||
               (v[3]&65535U)||spike>1||spike!=(received>(l?8:32))||
               voltage!=(spike?0:received)||count!=s->counts[index]+spike||count>26)return 0;
            s->counts[index]=count;
            out[index]=(struct nb_observation){received,0,voltage,0,count,spike};
        }
    }
    return nb_live(s);
}
static inline int nb_run(struct nb_session *s,const na_u8 *pixels,unsigned bytes,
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
    if(!nb_live(s)||!nb_expect(s,NB_STATUS,NB_READY)||!nb_expect(s,20,1)||
       !nb_expect(s,0x40,s->reads)||!nb_expect(s,0x48,s->bytes)||
       !nb_write(s,0x20,frame)||!nb_live(s)||!nb_write(s,0x24,mode))goto fail;
    for(t=0;t<NB_ROWS;t++){
        if(!nb_live(s)||!nb_encode(pixels,t,s->bitmap)||!nb_wait(s,NB_LOAD))goto fail;
        for(w=0;w<NB_WORDS;w++){
            if(t==24&&w==27&&!nb_live(s))goto fail;
            if(!nb_write(s,0x30,na_get(s->bitmap+4*w)))goto fail;
        }
    }
    if(mode)for(t=0;t<26;t++)
        if(!nb_trace_tick(s,t,trace+t*(s->hidden+10)))goto fail;
    if(!nb_wait(s,NB_RESULT)||!nb_live(s)||!nb_expect(s,20,1)||
       !nb_expect(s,24,frame)||!nb_expect(s,28,25))goto fail;
    for(i=0;i<10;i++){
        if(!nb_read(s,0x50+4*i,&counts[i])||counts[i]>25||
           (mode&&counts[i]!=s->counts[s->hidden+i]))goto fail;
        if(counts[i]>counts[best])best=i;
    }
    if(!nb_expect(s,0x78,best))goto fail;
    for(i=0;i<32;i++)if(!nb_expect(s,0x100+4*i,0))goto fail; /* empty drain hidden */
    if(!nb_read(s,0x40,&reads)||reads<s->reads||!nb_expect(s,0x44,0)||
       !nb_read(s,0x48,&transferred)||transferred<s->bytes||
       (transferred-s->bytes)%16||
       reads-s->reads>(transferred-s->bytes)/16||
       (transferred-s->bytes)/16>16ULL*(reads-s->reads)||
       !nb_expect(s,NB_STATUS,NB_RESULT)||!nb_expect(s,24,frame)||
       !nb_live(s)||!nb_write(s,0x7c,frame)||!nb_wait(s,NB_READY)||!nb_live(s))goto fail;
    out->frame=frame;out->prediction=best;memcpy(out->counts,counts,sizeof(counts));
    out->reads=reads-s->reads;out->bytes=transferred-s->bytes;
    s->reads=reads;s->bytes=transferred;s->frame=frame;s->busy=0;out->valid=1;return 0;
fail:
    if(mode)memset(trace,0,trace_rows*sizeof(*trace));
    memset(out,0,sizeof(*out));return nb_fail(s);
}
#endif
