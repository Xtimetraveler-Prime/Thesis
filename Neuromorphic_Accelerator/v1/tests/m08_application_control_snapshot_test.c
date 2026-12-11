/* Synthetic clock/count snapshots; real provider protocol is covered by Phase 1A. */
#include <assert.h>
#include <stdio.h>
#include "m08_application_control_snapshot.h"
static void fill(struct ncp_stats *a,unsigned count)
{
    a->metric[NCP_LIVE]=(struct ncp_metric){count,UINT64_C(100000)*count,0};
    a->metric[NCP_EXCHANGE]=(struct ncp_metric){(uint64_t)count*96,UINT64_C(90000)*count,0};
    a->metric[NCP_PENDING]=(struct ncp_metric){(uint64_t)count*96,UINT64_C(80000)*count,0};
}
static int run(struct ncs_session *s,unsigned fault)
{
    struct ncp_stats a={0};
    int rc=0;
    unsigned i;
    for(i=1;i<=NCS_TOTAL_LIVES;i++){
        fill(&a,i);
        if(fault==1 && i==1)a.metric[NCP_EXCHANGE].calls--;
        if(fault==2 && i==2)a.invalid=1;
        if(fault==3 && i==NCS_TOTAL_LIVES-1)a.metric[NCP_PENDING].ticks=a.metric[NCP_LIVE].ticks;
        if(fault==4 && i==NCS_TOTAL_LIVES)a.metric[NCP_LIVE].calls--;
        if(fault==5 && i==NCS_TOTAL_LIVES)a.metric[NCP_EXCHANGE].ticks-=100000;
        rc=ncs_after(s,&a,ncs_boundary(i)?(fault==6 && i==NCS_TOTAL_LIVES?99980000U:99990000U):0U,
                     fault==7 && i==2?0:1);
        if(i<NCS_TOTAL_LIVES)assert(rc==0);
    }
    return rc;
}
int main(void)
{
    struct ncs_session s={0};
    struct ncp_stats a={0};
    unsigned k;
    assert(run(&s,0)==1 && s.reported && !s.bad);
    assert(s.ticks[NCS_FIRST][NCP_LIVE]==100000);
    assert(s.ticks[NCS_SERVICE][NCP_LIVE]==UINT64_C(100000)*NCS_SERVICE_LIVES);
    assert(s.ticks[NCS_SERVICE][NCP_PENDING]==UINT64_C(80000)*NCS_SERVICE_LIVES);
    assert(s.ticks[NCS_TAIL][NCP_LIVE]==100000);
    assert(ncs_after(&s,&a,0,1)==-1 && ncs_after(&s,&a,0,1)==0);
    for(k=1;k<=7;k++){
        s=(struct ncs_session){0};
        assert(run(&s,k)==-1 && s.bad);
    }
    puts("M08_CONTROL_SNAPSHOT_PASS windows=3 negative=7 extra=1");
    return 0;
}
