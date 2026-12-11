/* SPDX-License-Identifier: MIT
 * Diagnostic-only EL3 inclusive control timing, serialized on the existing
 * service lock. No authorization, hardware access, retry or NS interface.
 */
#ifndef M08_APPLICATION_CONTROL_PROFILE_H
#define M08_APPLICATION_CONTROL_PROFILE_H
#include <stdint.h>

enum ncp_scope { NCP_LIVE, NCP_EXCHANGE, NCP_PENDING, NCP_SCOPES };
struct ncp_metric { uint64_t calls, ticks, failures; };
struct ncp_stats {
    struct ncp_metric metric[NCP_SCOPES];
    uint64_t start[NCP_SCOPES], last;
    unsigned depth, invalid, seen;
};
static inline void ncp_enter(struct ncp_stats *s, unsigned scope, uint64_t now)
{
    if(s->invalid || (scope!=NCP_LIVE && !s->depth))return;
    if(scope>=NCP_SCOPES || scope!=s->depth || (s->seen && now<s->last)){
        s->invalid=1;return;
    }
    s->start[scope]=s->last=now;s->seen=1;s->depth++;
}
static inline void ncp_leave(struct ncp_stats *s,unsigned scope,uint64_t now,int failed)
{
    struct ncp_metric *m;
    uint64_t dt;
    if(s->invalid || (scope!=NCP_LIVE && !s->depth))return;
    if(scope>=NCP_SCOPES || s->depth!=scope+1 || now<s->last || now<s->start[scope]){
        s->invalid=1;return;
    }
    dt=now-s->start[scope];m=&s->metric[scope];
    if(m->calls==UINT64_MAX || m->ticks>UINT64_MAX-dt ||
       (failed && m->failures==UINT64_MAX)){s->invalid=1;return;}
    m->calls++;m->ticks+=dt;m->failures+=(failed!=0);
    s->last=now;s->depth--;
}
/* Validate only diagnostic snapshots, never used to allow an operation.
 * Counts include completed scopes. Panic/incomplete scopes are not a pass.
 * No per-LIVE output. Raw physical-counter ticks, not Linux ns or PL cycles.
 */
static inline int ncp_review(const struct ncp_stats *s,uint64_t lives,uint64_t exchanges)
{
    const struct ncp_metric *m=s->metric;
    return !s->invalid && !s->depth && lives && exchanges &&
        m[NCP_LIVE].calls==lives && m[NCP_EXCHANGE].calls==exchanges &&
        m[NCP_PENDING].calls==exchanges &&
        !m[NCP_LIVE].failures && !m[NCP_EXCHANGE].failures && !m[NCP_PENDING].failures &&
        m[NCP_LIVE].ticks>=m[NCP_EXCHANGE].ticks &&
        m[NCP_EXCHANGE].ticks>=m[NCP_PENDING].ticks;
}
#endif
