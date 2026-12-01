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
#ifdef M085_CSR_PROBE
#include <arch_helpers.h>
#include <lib/mmio.h>
#include <lib/xlat_tables/xlat_tables_v2.h>
#include "m085_csr_probe.h"
static unsigned probe_claim_seen;
static uint32_t probe_read(void *p,uint32_t a)
{
    (void)p;
    NOTICE("M085_CSR_READ_BEGIN %08x\n",a);
    uint32_t v=mmio_read_32(a);
    NOTICE("M085_CSR_READ_VALUE %08x %08x\n",a,v);
    return v;
}
static void probe_barrier(void *p){(void)p;dsbsy();}
static const struct m085_probe_ops probe_ops={probe_read,probe_barrier};
#ifdef M085_STARTUP_QUALIFY
#include "m085_startup_qualify_platform.h"
#endif
static void probe_once(const char *phase)
{
    uint32_t status=0xffffffffU;
    NOTICE("M085_CSR_PROBE %s BEGIN; ARM disabled\n",phase);
    if(!m085_probe_sample(&probe_ops,0,&status)
#ifdef M085_STARTUP_QUALIFY
       || probe_read(0,M085_STARTUP_GATE)!=M085_STARTUP_GATE_QUALIFIED
#endif
       ){
        ERROR("M085_CSR_PROBE %s FAILED status=%08x\n",phase,status);
        panic();
    }
    NOTICE("M085_CSR_PROBE %s PASS status=%08x; ARM disabled\n",phase,status);
}
#endif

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
#ifdef M085_CSR_PROBE
    /* Observe the first real Linux owner CLAIM, still return refusal. */
    if(x1==M085_FW_CLAIM && x2==0 && x3==0 && !probe_claim_seen){
        probe_claim_seen=1;
        probe_once("LINUX_CLAIM");
    }
#endif
    rc=m085_fw_call(&service,&ops,0,1,(unsigned)x1,x2,x3);
    spin_unlock(&service_lock);
    SMC_RET1(handle,(uint64_t)(int64_t)rc);
}
void custom_early_setup(void){}
void custom_mmap_add(void)
{
#ifdef M085_CSR_PROBE
#ifdef M085_STARTUP_QUALIFY
    mmap_add_region(0xa4001000U,0xa4001000U,0x1000U,MT_DEVICE|MT_RW|MT_SECURE);
#else
    mmap_add_region(0xa4001000U,0xa4001000U,0x1000U,MT_DEVICE|MT_RO|MT_SECURE);
#endif
    /* Stock CRF mapping covers AFI and HPM width registers, not XMPU3. */
    mmap_add_region(0xfd030000U,0xfd030000U,0x1000U,MT_DEVICE|MT_RO|MT_SECURE);
#endif
}
void custom_runtime_setup(void)
{
    NOTICE("M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled\n");
#ifdef M085_CSR_PROBE
#ifdef M085_STARTUP_QUALIFY
    qualify_once();
#endif
    probe_once("EL3_BOOT");
#endif
}
