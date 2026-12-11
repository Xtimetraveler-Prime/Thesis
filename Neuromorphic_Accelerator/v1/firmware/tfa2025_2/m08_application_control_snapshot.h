/* SPDX-License-Identifier: MIT
 * Track A full1024 diagnostic-only snapshot. The exact static kernel
 * performs one LIVE before the population and one after the tail check.
 * This state has no influence on provider authorization or PMU responses.
 */
#ifndef M08_APPLICATION_CONTROL_SNAPSHOT_H
#define M08_APPLICATION_CONTROL_SNAPSHOT_H
#include "m08_application_control_profile.h"

#define NCS_SERVICE_LIVES (109U*1024U)
#define NCS_TOTAL_LIVES (NCS_SERVICE_LIVES+2U)
#define NCS_EXCHANGES 96U
enum ncs_window { NCS_FIRST, NCS_SERVICE, NCS_TAIL, NCS_WINDOWS };
struct ncs_session {
    uint64_t ticks[NCS_WINDOWS][NCP_SCOPES], previous[NCP_SCOPES];
    uint32_t ordinal, frequency;
    unsigned bad, reported, extra_reported;
};
static inline int ncs_boundary(uint32_t ordinal)
{
    return ordinal==1U || ordinal==NCS_TOTAL_LIVES-1U || ordinal==NCS_TOTAL_LIVES;
}
/* Called after the original ncp_leave. Frequency is sampled only at the
 * three boundaries. Return 1 once for a valid summary, -1 once for invalid
 * completion or an extra LIVE after the summary, 0 otherwise. Never use
 * this return value for anything except diagnostics.
 */
static inline int ncs_after(struct ncs_session *s,const struct ncp_stats *a,
                            uint32_t frequency,int rc)
{
    unsigned k,w;
    if(s->ordinal>=NCS_TOTAL_LIVES){
        if(!s->extra_reported){s->extra_reported=1;return -1;}
        return 0;
    }
    ++s->ordinal;
    if(rc!=1 || a->invalid || a->depth)s->bad=1;
    if(!ncs_boundary(s->ordinal))return 0;
    if(s->ordinal==1U)s->frequency=frequency;
    if(frequency<1000000U || frequency>500000000U ||
       frequency!=s->frequency ||
       !ncp_review(a,s->ordinal,(uint64_t)s->ordinal*NCS_EXCHANGES))s->bad=1;
    w=s->ordinal==1U?NCS_FIRST:s->ordinal==NCS_TOTAL_LIVES?NCS_TAIL:NCS_SERVICE;
    if(!s->bad){
        for(k=0;k<NCP_SCOPES;k++){
            uint64_t now=a->metric[k].ticks;
            if(now<s->previous[k]){s->bad=1;break;}
            s->ticks[w][k]=now-s->previous[k];s->previous[k]=now;
        }
        if(s->ticks[w][NCP_LIVE]<s->ticks[w][NCP_EXCHANGE] ||
           s->ticks[w][NCP_EXCHANGE]<s->ticks[w][NCP_PENDING] ||
           !s->ticks[w][NCP_PENDING])s->bad=1;
    }
    if(s->ordinal!=NCS_TOTAL_LIVES)return 0;
    s->reported=1;
    return s->bad?-1:1;
}
#endif
