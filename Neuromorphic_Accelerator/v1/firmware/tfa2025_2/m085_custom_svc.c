/* SPDX-License-Identifier: MIT
 * Actual AMD 2025.2 custom SiP ABI binding. BUILD ONLY: no secure MMIO
 * mapping or platform attestation. The real provider MUST replace the
 * refusal callbacks after physical/boot review. No flag enables ARM.
 */
#include <stdint.h>
#include <common/bl_common.h>
#include <common/debug.h>
#include <common/runtime_svc.h>
#include <lib/spinlock.h>
#include <smccc_helpers.h>
#include <custom_svc.h>
#include "m085_lifecycle_policy.h"
#include "m08_m085_fw_service.h"

static spinlock_t service_lock;
static struct m085_fw_service service;
static int unavailable_lock(void *p){(void)p;return 1;}
static int unavailable_live(void *p){(void)p;return 0;}
static int unavailable_status(void *p,uint32_t *v){(void)p;(void)v;return -1;}
static int unavailable_command(void *p,uint32_t v){(void)p;(void)v;return -1;}
static const struct m085_fw_ops ops={
    unavailable_lock,unavailable_live,unavailable_status,unavailable_command
};
uint64_t custom_smc_handler(uint32_t smc_fid,uint64_t x1,uint64_t x2,
    uint64_t x3,uint64_t x4,void *cookie,void *handle,uint64_t flags)
{
    int rc;
    (void)cookie;
    if(!m085_custom_allowed(smc_fid,is_caller_non_secure(flags),x1,x4))
        SMC_RET1(handle,SMC_UNK);
    spin_lock(&service_lock);
    rc=m085_fw_call(&service,&ops,0,1,(unsigned)x1,x2,x3);
    spin_unlock(&service_lock);
    SMC_RET1(handle,(uint64_t)(int64_t)rc);
}
void custom_early_setup(void){}
void custom_mmap_add(void){} /* no mapping of secure CSR yet */
void custom_runtime_setup(void)
{
    NOTICE("M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled\n");
}
