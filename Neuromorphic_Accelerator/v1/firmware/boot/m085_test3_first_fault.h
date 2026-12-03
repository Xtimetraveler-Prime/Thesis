/* SPDX-License-Identifier: MIT
 * Diagnostic-only extension, not part of the accepted Test3 binary.
 * Capture the first error-manager status before its ORIGINAL W1C and
 * first nonzero XPU ISR before its ORIGINAL acknowledgement. No change
 * to the original safety actions, authority, reset or protection policy.
 * Two fixed response pages after a reported terminal event; never LIVE.
 */
#ifndef M085_TEST3_FIRST_FAULT_H
#define M085_TEST3_FIRST_FAULT_H
#include "m085_test3_lifetime.h"
#define M085_T3_ERROR1 5U
#define M085_T3_ERROR2 4U
#define M085_T3_DIAG0 3U
#define M085_T3_DIAG1 4U
#define M085_T3_DIAG_STATUS 2U
#define M085_T3_XPU_MASK UINT32_C(0x03000000)
#define M085_T3_XPPU UINT32_C(0xff980000)

struct m085_t3_fault {
    uint32_t event,open,valid,status,base,isr,raw1,raw2,xppu_offset;
    uint32_t failed_sequence,next_page;
};
static inline void m085_t3_fault_begin(struct m085_t3_fault *f,
    const struct m085_t3_lifetime *s,uint32_t event)
{
    /* Called before the existing invalidation, before vendor dispatch.
     * No hardware access; startup and subsequent events cannot overwrite. */
    if(s->state==M085_T3_HELD && !f->event &&
       (event==M085_T3_ERROR1 || event==M085_T3_ERROR2)){
        f->event=event;f->open=1;
    }
}
static inline unsigned m085_t3_fault_type(const struct m085_t3_fault *f)
{
    return f->event==M085_T3_ERROR1?1U:f->event==M085_T3_ERROR2?2U:0U;
}
static inline void m085_t3_fault_status(struct m085_t3_fault *f,
                                      unsigned type,uint32_t status)
{
    if(f->open && !f->valid && type && type==m085_t3_fault_type(f)){
        f->status=status;f->valid=1;
    }
}
static inline void m085_t3_fault_close(struct m085_t3_fault *f,unsigned type)
{
    if(f->open && type && type==m085_t3_fault_type(f))f->open=0;
}
static inline int m085_t3_xpu_base(uint32_t base)
{
    return (base>=0xfd000000U && base<=0xfd050000U && !(base&0xffffU)) ||
        base==0xfd5d0000U || base==0xffa70000U || base==M085_T3_XPPU;
}
static inline void m085_t3_fault_xpu(struct m085_t3_fault *f,uint32_t base,
    uint32_t isr,uint32_t (*read_word)(uint32_t))
{
    /* Use the vendor's existing ISR scan; do not probe other blocks or
     * read a PL CSR from an error handler. The two raw status registers
     * and XPPU offset are already used by vendor XPU debug code. */
    if(!f->open || !f->valid || f->event!=M085_T3_ERROR1 ||
       !(f->status&M085_T3_XPU_MASK) || f->base || !isr ||
       !read_word || !m085_t3_xpu_base(base))return;
    f->base=base;f->isr=isr;
    f->raw1=read_word(base+4U);f->raw2=read_word(base+8U);
    if(base==M085_T3_XPPU)f->xppu_offset=read_word(0xff9cff00U);
}
static inline int m085_t3_diag_shape(const uint32_t *w,unsigned n)
{
    return w && n>=7 && w[0]==M085_T3_HEADER && w[1]==M085_T3_MAGIC &&
        (w[2]==M085_T3_DIAG0 || w[2]==M085_T3_DIAG1) && w[3] &&
        w[4]==~w[3] && !w[5] && !w[6];
}
static inline int m085_t3_error_reply(const uint32_t req[7],const uint32_t res[7])
{
    return m085_t3_request_shape(req,7) && req[2]==M085_T3_LIVE &&
        res[0]==1U && res[1]==M085_T3_MAGIC && res[2]==req[2] &&
        res[3]==req[3] && res[4]==M085_T3_FAILED && res[5]==M085_T3_EVENT &&
        (res[6]==M085_T3_ERROR1 || res[6]==M085_T3_ERROR2);
}
static inline void m085_t3_fault_note_failure(struct m085_t3_fault *f,
    const struct m085_t3_lifetime *s,const uint32_t *req,unsigned n,
    const uint32_t res[7])
{
    /* Only after successful delivery of the original failed LIVE response.
     * Do not authorize pages on an uncertain transport or a new seal. */
    if(n>=7 && !f->failed_sequence && !f->open && f->valid &&
       s->state==M085_T3_FAILED && s->reason==M085_T3_EVENT &&
       s->event==f->event && s->sequence!=UINT32_MAX &&
       m085_t3_error_reply(req,res) && res[6]==f->event && req[3]==s->sequence+1U){
        f->failed_sequence=req[3];f->next_page=M085_T3_DIAG0;
    }
}
static inline void m085_t3_fault_page(struct m085_t3_fault *f,
    const struct m085_t3_lifetime *s,const uint32_t *req,unsigned n,uint32_t res[7])
{
    for(unsigned i=0;i<7;i++)res[i]=0;
    res[0]=1;
    if(!m085_t3_diag_shape(req,n) || !f->valid || f->open ||
       s->state!=M085_T3_FAILED || s->reason!=M085_T3_EVENT ||
       s->event!=f->event || !f->failed_sequence ||
       req[3]!=f->failed_sequence || req[2]!=f->next_page)return;
    res[0]=M085_T3_DIAG_STATUS;res[1]=M085_T3_MAGIC;
    res[2]=req[2];res[3]=req[3];
    if(req[2]==M085_T3_DIAG0){
        res[4]=f->status;res[5]=f->base;res[6]=f->isr;
        f->next_page=M085_T3_DIAG1;
    }else{
        res[4]=f->raw1;res[5]=f->raw2;res[6]=f->xppu_offset;
        f->next_page=0;
    }
}
/* Portable EL3-side decoder for the future distinct diagnostic profile.
 * Only two fixed private queries after the exact terminal reply; no
 * regrant, no state mutation and no retry. Return 0 on missing evidence. */
struct m085_t3_fault_report {
    uint32_t event,sequence,status,base,isr,raw1,raw2,xppu_offset;
};
static inline int m085_t3_read_fault(m085_t3_exchange exchange,void *ctx,
    const uint32_t failed_req[7],const uint32_t failed_res[7],
    struct m085_t3_fault_report *out)
{
    uint32_t req[7]={0},res[7]={0};
    struct m085_t3_fault_report v={0};
    if(!exchange || !out || !m085_t3_error_reply(failed_req,failed_res))return 0;
    v.event=failed_res[6];v.sequence=failed_req[3];
    req[0]=M085_T3_HEADER;req[1]=M085_T3_MAGIC;req[3]=v.sequence;req[4]=~req[3];
    for(unsigned op=M085_T3_DIAG0;op<=M085_T3_DIAG1;op++){
        req[2]=op;
        for(unsigned i=0;i<7;i++)res[i]=0;
        if(exchange(ctx,req,res) || res[0]!=M085_T3_DIAG_STATUS ||
           res[1]!=M085_T3_MAGIC || res[2]!=op || res[3]!=v.sequence)return 0;
        if(op==M085_T3_DIAG0){v.status=res[4];v.base=res[5];v.isr=res[6];}
        else{v.raw1=res[4];v.raw2=res[5];v.xppu_offset=res[6];}
    }
    if((v.base && (!m085_t3_xpu_base(v.base) || !v.isr ||
        v.event!=M085_T3_ERROR1 || !(v.status&M085_T3_XPU_MASK))) ||
       (!v.base && (v.isr || v.raw1 || v.raw2 || v.xppu_offset)) ||
       (v.base!=M085_T3_XPPU && v.xppu_offset))return 0;
    *out=v;return 1;
}
#endif
