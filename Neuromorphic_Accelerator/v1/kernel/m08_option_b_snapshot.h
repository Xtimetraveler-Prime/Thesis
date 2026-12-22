/* SPDX-License-Identifier: MIT
 * Guarded Option B trace-off snapshot validation; source-only candidate.
 * Called while the result is held. No new writes, retry, or LIVE exchanges.
 */
#ifndef M08_OPTION_B_SNAPSHOT_H
#define M08_OPTION_B_SNAPSHOT_H
#include "m08_option_b_runtime.h"
static inline int nb_snapshot_valid(const na_u32 *w,unsigned hidden,
    const na_u8 *pixels,na_u32 reads,na_u32 bytes)
{
    unsigned i,groups,external=0,prior,logical,bank;
    na_u64 sum=0;
    if(!w||!pixels||(hidden!=32&&hidden!=1000)||!w[0])return 0;
    for(i=1;i<19;i++)sum+=w[i];
    if(sum!=w[0])return 0;
    for(i=19;i<31;i++)if(w[i]>w[0])return 0;
    groups=26*((hidden+15)/16+1);
    for(i=0;i<784;i++)external+=25U*pixels[i]/255U;
    prior=w[29];
    if(w[28]!=external||prior>25*hidden)return 0;
    logical=((hidden+15)/16)*external+prior;
    bank=hidden==1000?logical+groups:0;
    return w[2]==25&&w[3]==1&&w[4]==groups/26&&w[6]==groups&&
        w[14]==groups&&w[15]==groups&&w[16]==groups&&!w[17]&&w[30]==26&&
        w[19]==logical&&w[23]==logical&&w[27]==logical&&w[10]==logical&&
        bytes==16U*logical&&w[21]==reads&&reads<=logical&&logical<=16ULL*reads&&
        w[11]==(hidden==1000?logical:0)&&w[25]==bank&&w[26]==bank;
}
static inline int nb_snapshot(struct nb_session *s,const na_u8 *pixels,
    na_u32 frame,na_u32 reads,na_u32 bytes,na_u32 *w)
{
    unsigned i;
    if(!frame||!nb_expect(s,0x180,frame))return 0;
    for(i=0;i<31;i++)if(!nb_read(s,0x184+4*i,&w[i]))return 0;
    return nb_expect(s,0x180,frame)&&
        nb_snapshot_valid(w,s->hidden,pixels,reads,bytes);
}
#endif
