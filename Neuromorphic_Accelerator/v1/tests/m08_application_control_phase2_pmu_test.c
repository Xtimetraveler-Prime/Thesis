/* Exact read-sequence differential of original final-record predicate
 * and direct specialization. No PMU hardware or timing claim.
 */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m085_test3_lifetime.h"
static uint32_t addresses[35];
static unsigned n, fault;
static uint32_t audit_read(uint32_t a)
{
    unsigned i=n++;
    assert(i<35);
    addresses[i]=a;
    uint32_t v=i==1?UINT32_C(0x3538304d):i==2?1U:i==3?UINT32_C(0x08000000):i==5?0x10U:0U;
    return v^(fault==i+1U?1U:0U);
}
#define XPfw_Read32 audit_read
#include "final_record.inc"
#undef XPfw_Read32
int main(void)
{
    uint32_t before[35];
    unsigned i,count;
    for(i=0;i<=35;i++){
        fault=i;n=0;
        int a=m085_t3_final_record(audit_read);
        count=n;memcpy(before,addresses,sizeof(before));
        n=0;memset(addresses,0,sizeof(addresses));
        int b=M085Test3FinalRecordFast();
        assert(a==b && a==(i==0) && n==count && count==(i?i:35));
        assert(!memcmp(before,addresses,count*sizeof(uint32_t)));
        assert(addresses[0]==0xffd80048U);
        for(unsigned j=1;j<count;j++)assert(addresses[j]==0xfffe9e00U+4U*(j-1U));
    }
    puts("M08_PHASE2_PMU_RECORD_PASS reads=35 mismatch_positions=35");
    return 0;
}
