/* SPDX-License-Identifier: MIT
 * Compiled ONLY into the distinct diagnostic BL31 build candidate. The
 * old deny-only profile is unmodified. The private PMU seal is an event
 * continuity witness, not atomic with MMIO or a system-wide lock.
 */
#ifndef M085_TEST3_DIAGNOSTIC_PLATFORM_H
#define M085_TEST3_DIAGNOSTIC_PLATFORM_H
#include <plat/common/platform.h>
#include "m085_test3_profile.h"
#include "m085_test3_first_fault.h"

extern int m085_test3_diagnostic_exchange_fixed(const uint32_t req[7],uint32_t res[7]);
static struct m085_test3_profile t3;
static unsigned t3_diagnostic_attempted;
/* Internal only. The portable decoder supplies the two fixed requests. */
static int t3_diagnostic_page(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    (void)ctx;
    if(!t3_diagnostic_attempted || !t3.client.failed ||
       !m085_t3_diag_shape(req,7) || req[3]!=t3.client.sequence)return -1;
    return m085_test3_diagnostic_exchange_fixed(req,res);
}
static int t3_exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    (void)ctx;
    if(t3.client.failed || !m085_t3_request_shape(req,7))return -1;
    int rc=m085_test3_diagnostic_exchange_fixed(req,res);
    if(rc || res[0] || res[1]!=M085_T3_MAGIC || res[2]!=req[2] ||
       res[3]!=req[3] || res[4]!=M085_T3_HELD || res[5] || res[6]){
        ERROR("M085_TEST3 PMU_FAILED seq=%u rc=%d status=%08x state=%u reason=%u event=%u\n",
              req[3],rc,res[0],res[4],res[5],res[6]);
        if(!rc && !t3_diagnostic_attempted && m085_t3_error_reply(req,res)){
            struct m085_t3_fault_report fault={0};
            /* Terminal before diagnostic IO, even if it fails or panics. */
            t3.client.failed=1;
            t3_diagnostic_attempted=1;
            if(m085_t3_read_fault(t3_diagnostic_page,0,req,res,&fault)){
                ERROR("M085_DIAG COMPLETE seq=%u event=%u bank=%u status=%08x base=%08x isr=%08x raw1=%08x raw2=%08x xppu_offset=%08x\n",
                    fault.sequence,fault.event,fault.event==M085_T3_ERROR1?1U:2U,
                    fault.status,fault.base,fault.isr,fault.raw1,fault.raw2,fault.xppu_offset);
            }else{
                ERROR("M085_DIAG UNAVAILABLE seq=%u event=%u\n",req[3],res[6]);
            }
        }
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
