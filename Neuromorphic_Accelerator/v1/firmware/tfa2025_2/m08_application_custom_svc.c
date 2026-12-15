/* SPDX-License-Identifier: MIT
 * Application-only AMD TF-A custom SiP candidate. Build in a distinct
 * package, never replace the accepted Test4 image in place. Trusted
 * supervised loader and pinned static kernel remain the TCB. No self
 * attestation of BL31, PMU or bitstream; outer native gate verifies bytes.
 */
#include <stdint.h>
#include <string.h>
#include <common/bl_common.h>
#include <common/debug.h>
#include <common/runtime_svc.h>
#include <lib/spinlock.h>
#include <smccc_helpers.h>
#include <custom_svc.h>
#include <plat/common/platform.h>
#include <arch_helpers.h>
#include <lib/mmio.h>
#include <lib/xlat_tables/xlat_tables_v2.h>
#include "m08_application_provider.h"
#include "m08_application_boot_hash.h"
#include "m085_test3_lifetime.h"
#include "m08_application_package.h" /* generated exact expected immutable inputs */

extern int m085_test3_exchange_fixed(const uint32_t req[7],uint32_t res[7]);
static spinlock_t app_lock;
static struct nps_provider service;
static struct m085_t3_client lifetime;
static unsigned boot_verified,owner_reported,arm_written;
static int app_exchange(void *ctx,const uint32_t req[7],uint32_t res[7])
{
    (void)ctx;
    return m085_test3_exchange_fixed(req,res);
}
static int binding_matches(const struct nps_binding *b)
{
    return b && nps_binding_valid(b) &&
        !memcmp(b->package_sha256,app_binding.package_sha256,32) &&
        b->hidden==app_binding.hidden && b->lanes==app_binding.lanes &&
        b->trace==app_binding.trace && b->window==app_binding.window &&
        b->base==app_binding.base && b->reservation==app_binding.reservation;
}
static int app_acquire(void *ctx,const struct nps_binding *b)
{
    (void)ctx;
    if(!boot_verified || plat_my_core_pos()!=0 || !binding_matches(b))return 1;
    return m085_t3_client_call(&lifetime,app_exchange,NULL,M085_T3_SEAL)?0:-1;
}
static int app_live(void *ctx,const struct nps_binding *b)
{
    (void)ctx;
    return boot_verified && plat_my_core_pos()==0 && binding_matches(b) &&
        m085_t3_client_call(&lifetime,app_exchange,NULL,M085_T3_LIVE);
}
static int app_owner(void *ctx,const struct nps_binding *b)
{
    (void)ctx;
    /* Allocation evidence comes from the hashed, reviewed, immutable
     * static Linux kernel, which checks the actual DMA object and exact
     * DT before ARM. EL3 cannot inspect Linux allocator internals.
     * This is a trusted-kernel witness, NOT hardware authentication of a
     * process or independent EL3 measurement of the DMA object. */
    return boot_verified && owner_reported && binding_matches(b) &&
        plat_my_core_pos()==0 && lifetime.held && !lifetime.failed;
}
static int app_read(void *ctx,uint32_t addr,uint32_t *value)
{
    (void)ctx;
    *value=mmio_read_32(addr);return 0;
}
static int app_barrier(void *ctx){(void)ctx;dsbsy();return 0;}
static int app_arm(void *ctx)
{
    (void)ctx;
    if(!boot_verified || !owner_reported || arm_written ||
       service.state!=NPS_ARMING || !service.arm_attempted)return -1;
    arm_written=1;
    dsbsy();mmio_write_32(NPS_COMMAND,NPS_ARM_WORD);dsbsy();
    return 0;
}
static const struct nps_platform ops={app_acquire,app_live,app_owner,app_read,app_barrier,app_arm};

static uint32_t probe_read(void *p,uint32_t a){(void)p;return mmio_read_32(a);}
static void probe_barrier(void *p){(void)p;dsbsy();}
#include "m085_startup_qualify_platform.h"
static const uint8_t *boot_map(void *ctx,uint64_t base,uint32_t bytes)
{
    (void)ctx;(void)bytes;
    return (const uint8_t *)(uintptr_t)base; /* fixed validated boot shape only */
}
uint64_t custom_smc_handler(uint32_t fid,uint64_t x1,uint64_t x2,
    uint64_t x3,uint64_t x4,void *cookie,void *handle,uint64_t flags)
{
    int rc;
    (void)cookie;
    if(fid!=NPS_FID || !is_caller_non_secure(flags) || plat_my_core_pos()!=0 ||
       x1<NPS_CLAIM || x1>NPS_ARM || x4 || !boot_verified)
        SMC_RET1(handle,SMC_UNK);
    spin_lock(&app_lock);
    /* Only the verified static kernel reaches this call in the dedicated
     * profile. It reports actual allocation after private DMA API checks.
     * No generic user SMC proxy, no alternate NS entry, no raw pointer. */
    if(x1==NPS_ARM && service.state==NPS_CLAIMED && !owner_reported &&
       x2==app_binding.base && x3==app_binding.reservation)
        owner_reported=1;
    rc=nps_call(&service,&ops,NULL,&app_binding,1,fid,(unsigned)x1,x2,x3,x4);
    if(x1!=NPS_LIVE || rc!=1)
        NOTICE("NPS1 op=%u rc=%d state=%u seq=%u\n",(unsigned)x1,rc,(unsigned)service.state,lifetime.sequence);
    spin_unlock(&app_lock);
    SMC_RET1(handle,(uint64_t)(int64_t)rc);
}
void custom_early_setup(void){}
void custom_mmap_add(void)
{
    unsigned i;
    if(!nps_binding_valid(&app_binding) || !nps_boot_shape(app_boot))panic();
    mmap_add_region(0xa4001000U,0xa4001000U,0x1000U,MT_DEVICE|MT_RW|MT_SECURE);
    mmap_add_region(0xfd030000U,0xfd030000U,0x1000U,MT_DEVICE|MT_RO|MT_SECURE);
    for(i=0;i<NPS_BOOT_COUNT;i++){
        uint64_t base=app_boot[i].base;
        uint32_t len=(app_boot[i].bytes+4095U)&~4095U;
        mmap_add_region(base,base,len,MT_MEMORY|MT_RO|MT_NS);
    }
}
void custom_runtime_setup(void)
{
    /* Must be called before NS execution by the reviewed volatile setup.
     * Loader cleaned payloads to PoC; native mapping/overlap review is
     * required. No self-hash of BL31 or runtime bitstream readback. */
    if(plat_my_core_pos()!=0 || boot_verified || !nps_binding_valid(&app_binding) ||
       !nps_boot_shape(app_boot))panic();
    dsbsy();
    if(!nps_boot_verify(app_boot,boot_map,NULL))panic();
    qualify_once();
    boot_verified=1;
    NOTICE("NPS1 boot payload hashes verified; ARM not yet attempted\n");
}
