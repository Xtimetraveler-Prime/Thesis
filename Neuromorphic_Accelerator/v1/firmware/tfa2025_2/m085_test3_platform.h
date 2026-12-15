/* SPDX-License-Identifier: MIT
 * Compiled ONLY into the explicit native Test3 build candidate. The
 * old deny-only profile is unmodified. The private PMU seal is an event
 * continuity witness, not atomic with MMIO or a system-wide lock.
 */
#ifndef M085_TEST3_PLATFORM_H
#define M085_TEST3_PLATFORM_H
#include <plat/common/platform.h>
#include "m085_test3_profile.h"

extern int m085_test3_exchange_fixed(const uint32_t req[7],uint32_t res[7]);
static struct m085_test3_profile t3;
static int t3_exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    (void)ctx;
    int rc=m085_test3_exchange_fixed(req,res);
    if(rc || res[0] || res[1]!=M085_T3_MAGIC || res[2]!=req[2] ||
       res[3]!=req[3] || res[4]!=M085_T3_HELD || res[5] || res[6]){
        ERROR("M085_TEST3 PMU_FAILED seq=%u rc=%d status=%08x state=%u reason=%u event=%u\n",
              req[3],rc,res[0],res[4],res[5],res[6]);
    } else if(req[2]==M085_T3_SEAL){
        NOTICE("M085_TEST3 PMU_SEAL seq=%u state=%u\n",res[3],res[4]);
    }
    return rc;
}
static int t3_acquire(void *ctx)
{
    (void)ctx;
    if(!t3.boot_ready || plat_my_core_pos()!=0)return 1;
    /* An uncertain acquisition is never retried or released. */
    return m085_t3_client_call(&t3.client,t3_exchange,0,M085_T3_SEAL)?0:-1;
}
static int t3_live(void *ctx)
{
    (void)ctx;
    return t3.boot_ready && plat_my_core_pos()==0 &&
           m085_t3_client_call(&t3.client,t3_exchange,0,M085_T3_LIVE);
}
static uint32_t t3_read(void *ctx,uint32_t address)
{
    static uint32_t last_status=UINT32_MAX;
    (void)ctx;
    uint32_t v=mmio_read_32(address);
    if(address==M085_PROBE_STATUS && v!=last_status){
        last_status=v;
        NOTICE("M085_TEST3 STATUS %08x seq=%u\n",v,t3.client.sequence);
    }
    return v;
}
static void t3_barrier(void *ctx){(void)ctx;dsbsy();}
static int t3_command(void *ctx,uint32_t word)
{
    (void)ctx;
    if(!m085_test3_arm_word(&t3,word))return -1;
    NOTICE("M085_TEST3 ARM_WRITE a4001000 00000001 seq=%u\n",t3.client.sequence);
    dsbsy();
    mmio_write_32(M085_PROVIDER_COMMAND,1U);
    dsbsy();
    return 0;
}
static const struct m085_provider_platform t3_platform={
    t3_acquire,t3_live,{t3_read,t3_barrier},t3_command
};
static struct m085_bounded_provider t3_provider={.platform=&t3_platform};
#endif
