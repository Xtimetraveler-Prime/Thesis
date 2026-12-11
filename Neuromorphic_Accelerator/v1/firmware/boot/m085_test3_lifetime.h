/* SPDX-License-Identifier: MIT
 * Private Test3 PMU/EL3 laboratory lifetime protocol, source candidate.
 * Not a hardware firewall, cryptographic boot attestation or proof of
 * atomicity with a subsequent PL access. A delivered PMU hardware event
 * invalidates the witness BEFORE its original vendor action. Never inhibit
 * a thermal, watchdog, power or error action to keep this witness live.
 * One trusted APU0, PMU IPI0, exact fixed boot chain; no NS API for this
 * exchange, no address or reset parameter, no unseal/regrant.
 */
#ifndef M085_TEST3_LIFETIME_H
#define M085_TEST3_LIFETIME_H
#include <stdint.h>

#define M085_T3_MAGIC UINT32_C(0x4d385433)
#define M085_T3_HEADER UINT32_C(0)
#define M085_T3_WORDS 7U
#define M085_T3_SEAL 1U
#define M085_T3_LIVE 2U
#define M085_T3_NEW 0U
#define M085_T3_HELD 1U
#define M085_T3_FAILED 2U
#define M085_T3_BAD_REQUEST 1U
#define M085_T3_NOT_READY 2U
#define M085_T3_EVENT 3U
#define M085_T3_IPI 4U
#define M085_T3_RESPONSE 5U

struct m085_t3_lifetime {
    volatile uint32_t state, sequence, reason, event;
};

static inline void m085_t3_fail(struct m085_t3_lifetime *s,
                                uint32_t reason, uint32_t event)
{
    if(s->state!=M085_T3_FAILED){
        s->reason=reason;s->event=event;s->state=M085_T3_FAILED;
    }
}
static inline void m085_t3_observe(struct m085_t3_lifetime *s,
                                   uint32_t reason,uint32_t event)
{
    /* Ordinary FSBL startup may deliver events before the seal. */
    if(s->state==M085_T3_HELD)m085_t3_fail(s,reason,event);
}
static inline int m085_t3_request_shape(const uint32_t *w,unsigned n)
{
    return w && n>=M085_T3_WORDS && w[0]==M085_T3_HEADER &&
        w[1]==M085_T3_MAGIC && (w[2]==M085_T3_SEAL || w[2]==M085_T3_LIVE) &&
        w[3]!=0U && w[4]==~w[3] && w[5]==0U && w[6]==0U;
}
/* Called by the original serialized PMU IPI service. First seven data
 * words only; an optional eighth transport CRC word is not application data.
 * ready is internal PMU state, not a value supplied in the request. */
static inline void m085_t3_request(struct m085_t3_lifetime *s,
    unsigned source_ok,int ready,const uint32_t *w,unsigned n,uint32_t out[7])
{
    uint32_t op=0,seq=0;
    if(w && n>=4){op=w[2];seq=w[3];}
    if(source_ok!=1U || !m085_t3_request_shape(w,n) ||
       !((op==M085_T3_SEAL && s->state==M085_T3_NEW && seq==1U) ||
         (op==M085_T3_LIVE && s->state==M085_T3_HELD &&
          s->sequence!=UINT32_MAX && seq==s->sequence+1U))){
        m085_t3_fail(s,M085_T3_BAD_REQUEST,0);
    } else if(ready!=1){
        m085_t3_fail(s,M085_T3_NOT_READY,0);
    } else {
        s->sequence=seq;s->state=M085_T3_HELD;
    }
    out[0]=s->state==M085_T3_HELD?0U:1U;
    out[1]=M085_T3_MAGIC;out[2]=op;out[3]=seq;
    out[4]=s->state;out[5]=s->reason;out[6]=s->event;
}
/* Fixed final handoff, consumed GGS6, common startup and safety checks
 * must be established separately by the PMU native adapter. */
static inline int m085_t3_final_record(uint32_t (*read_word)(uint32_t))
{
    unsigned i;
    if(!read_word || read_word(UINT32_C(0xffd80048))!=0)return 0;
    for(i=0;i<34;i++){
        uint32_t expected=i==0?UINT32_C(0x3538304d):
            i==1?1U:i==2?UINT32_C(0x08000000):i==4?0x10U:0U;
        if(read_word(UINT32_C(0xfffe9e00)+4U*i)!=expected)return 0;
    }
    return 1;
}

/* Portable EL3 side. Transport returns 0 and all seven response words
 * (vendor status plus six values). No automatic replay on timeout/error. */
struct m085_t3_client {
    uint32_t sequence;
    unsigned attempted,held,failed;
};
typedef int (*m085_t3_exchange)(void *,const uint32_t[7],uint32_t[7]);
static inline int m085_t3_client_call(struct m085_t3_client *c,
    m085_t3_exchange exchange,void *ctx,uint32_t op)
{
    uint32_t req[7]={0},res[7]={0},seq;
    if(!c || c->failed || !exchange)return 0;
    if((op==M085_T3_SEAL && c->attempted) ||
       (op==M085_T3_LIVE && !c->held) ||
       (op!=M085_T3_SEAL && op!=M085_T3_LIVE) ||
       c->sequence==UINT32_MAX){
        c->failed=1;return 0;
    }
    c->attempted=1;seq=++c->sequence;
    req[0]=M085_T3_HEADER;req[1]=M085_T3_MAGIC;req[2]=op;
    req[3]=seq;req[4]=~seq;
    if(exchange(ctx,req,res) || res[0] || res[1]!=M085_T3_MAGIC ||
       res[2]!=op || res[3]!=seq || res[4]!=M085_T3_HELD ||
       res[5] || res[6]){
        c->failed=1;return 0;
    }
    c->held=1;return 1;
}
#endif
