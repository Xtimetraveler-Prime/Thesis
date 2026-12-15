/* SPDX-License-Identifier: MIT
 * Deliberately restricted research BL31 policy, effective from first SMC.
 * No transition, unlock, or pre-claim asynchronous request window.
 * Not a bootable stock-Linux policy. Internal PMU/secure paths remain to audit.
 */
#ifndef M085_LIFECYCLE_POLICY_H
#define M085_LIFECYCLE_POLICY_H
#include <stdint.h>
#define M085_CUSTOM_FID UINT32_C(0xc2002000)
static inline int m085_sip_pm_allowed(uint32_t fid)
{
    /* Only version queries. API_VERSION enables a callback IRQ in pinned
     * TF-A; no PMU mutation request is issued by that handler. */
    switch(fid){
    case 0x82000001U: case 0xc2000001U:
    case 0x82000a03U: case 0xc2000a03U:return 1;
    default:return 0;
    }
}
static inline int m085_psci_allowed(uint32_t fid)
{
    switch(fid){
    case 0x84000000U: /* VERSION */
    case 0x84000004U: case 0xc4000004U: /* AFFINITY_INFO */
    case 0x8400000aU: /* FEATURES; check target separately */
        return 1;
    default:return 0;
    }
}
static inline int m085_psci_feature_allowed(uint64_t target)
{
    return target<=UINT32_MAX && m085_psci_allowed((uint32_t)target);
}
static inline int m085_custom_allowed(uint32_t fid,int ns,uint64_t op,uint64_t reserved)
{
    return fid==M085_CUSTOM_FID && ns==1 && op>=1 && op<=5 && reserved==0;
}
#endif
