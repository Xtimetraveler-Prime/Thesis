/* SPDX-License-Identifier: MIT
 * Exclusive, bounded, single-owner timing for a distinct source profile.
 * No hardware access, no clock correction and no allocation. */
#ifndef M08_APPLICATION_PROFILE_H
#define M08_APPLICATION_PROFILE_H
enum np_bucket {
    NP_RESIDUAL, NP_ENCODE, NP_ACCUM, NP_SMC, NP_TRANSFER,
    NP_MMIO, NP_WAIT, NP_DECODE, NP_BUCKETS
};
#define NP_DEPTH 4U
#define NP_CAL_PAIRS 128U
#define NP_FRAME_BYTES 212U
struct np_account {
    na_u64 begin,last,ns[NP_BUCKETS],samples;
    na_u32 entries[NP_BUCKETS],stack[NP_DEPTH],depth,bucket;
    int active,bad;
    na_u64 (*now)(void);
};
static struct np_account np;
static inline void np_begin(na_u64 start,na_u64 (*now)(void))
{
    memset(&np,0,sizeof(np));
    np.begin=np.last=start;np.now=now;np.samples=1;np.active=1;
    if(!start || !now)np.bad=1;
}
static inline void np_charge(na_u64 stamp)
{
    if(stamp<np.last){np.bad=1;return;}
    np.ns[np.bucket]+=stamp-np.last;np.last=stamp;
}
static inline unsigned np_enter(unsigned bucket)
{
    if(!np.active || np.bad)return 0;
    if(!bucket || bucket>=NP_BUCKETS || np.depth==NP_DEPTH ||
       np.entries[bucket]==0xffffffffU){np.bad=1;return 0;}
    np.samples++;np_charge(np.now());
    if(np.bad)return 0;
    np.stack[np.depth++]=np.bucket;
    np.bucket=bucket;np.entries[bucket]++;
    return np.depth;
}
static inline void np_leave(unsigned token)
{
    if(!np.active || np.bad)return;
    if(!token || token!=np.depth){np.bad=1;return;}
    np.samples++;np_charge(np.now());
    if(!np.bad)np.bucket=np.stack[--np.depth];
}
static inline int np_finish(na_u64 end)
{
    na_u64 sum=0,entries=0;
    unsigned i;
    if(!np.active)return 0;
    np.active=0;np.samples++;
    if(np.bad || np.depth || np.bucket!=NP_RESIDUAL || end<=np.begin)return 0;
    np_charge(end);
    if(np.bad)return 0;
    for(i=0;i<NP_BUCKETS;i++){sum+=np.ns[i];entries+=np.entries[i];}
    return sum==end-np.begin && np.samples==2+2*entries;
}
static inline void np_abort(void){np.active=0;}
static inline int np_track_a(void)
{
    return np.entries[NP_RESIDUAL]==0 && np.entries[NP_ENCODE]==26 &&
        np.entries[NP_ACCUM]==26 && np.entries[NP_SMC]==109 &&
        np.entries[NP_TRANSFER]==383 && np.entries[NP_MMIO]>=54 &&
        np.entries[NP_WAIT]==27 && np.entries[NP_DECODE]==162;
}
/* Pair-clock calibration outside service. It measures adjacent read gaps,
 * not all profiler cost; never subtract it from reported latency. */
struct np_cal {na_u64 min,max,sum;};
static inline int np_calibrate(struct np_cal *c,na_u64 (*now)(void))
{
    unsigned i;
    memset(c,0,sizeof(*c));
    for(i=0;i<NP_CAL_PAIRS;i++){
        na_u64 a=now(),b=now(),d;
        if(b<a)return 0;
        d=b-a;
        if(c->sum>~(na_u64)0-d)return 0;
        if(!i || d<c->min)c->min=d;
        if(d>c->max)c->max=d;
        c->sum+=d;
    }
    return 1;
}
#endif
