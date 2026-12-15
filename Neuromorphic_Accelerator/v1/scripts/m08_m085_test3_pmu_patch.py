#!/usr/bin/env python3
"""Exact AMD 2025.2 PMU source -> Test3 lifetime witness candidate.

No event suppression, reset request, safety action removal or runtime ARM.
The native receipt must be reviewed before any EL3 integration/physical run.
"""
from m08_m085_boot_integration_review import git_blob

PINS={
    "xpfw_core.c":"d90a25087a0662e3338b298d40208eb12dddc37f",
    "xpfw_mod_pm.c":"9f6e157498326b215a8549c3ff3f222fcc368435",
    "xpfw_mod_common.c":"e848252224e3f605bcca9dfd6b8cbafe63369455",
}
# Review the exact interrupt/PM FSM/ROM/safety sources actually present in
# the accepted native workspace; no changes to their code.
AUDIT_PINS={
    "xpfw_interrupts.c":"4427b31e6d0aca4df3970510e9845ad708b49062",
    "xpfw_events.h":"4d969f6e7968e2dcefea837587cf2dc36028c4b2",
    "pm_proc.c":"4360c566eeb0c7392fdb3f3c98231afa16f8fc33",
    "pm_master.c":"24bdec68e82ef4382af54510bfa80c32fa19bd8a",
    "pm_system.c":"782b729cc88c90f99e0d50a5d1be45799417e2df",
    "xpfw_mod_legacy.c":"f3afc6ff47dd39f0e06f45352d32a5c044144807",
    "xpfw_mod_dap.c":"daed0992f0f3fdfcb3d287a40c39438c1cb617d8",
    "xpfw_restart.c":"5751ed5d3308815e7f4320100868b6640cf7687f",
    "xpfw_user_startup.c":"65e3c74b8418d9137425e2ecc5417eb43e9db189",
    "xpfw_ipi_manager.c":"24d054d7794902435d9c3f358e9c2c7533faeeb7",
    "xpfw_mod_wdt.c":"4892b06a67cc469e31611324c9c7e606a23bb935",
    "xpfw_mod_extwdt.c":"196eada2673a084c698b9aadfc1b4e8a9d755657",
}
# These four already differ from vendor sources in the accepted PMU.
# Their precise bytes are checked against the accepted native manifest.
PREVIOUS_PATCHES=("pm_core.c","pm_binding.c","xpfw_config.h","xpfw_mod_em.c",
                  "xpfw_mod_overtemp.c","m085_reviewed_config.h","m085_pm_config_match.h")

def once(s,a,z):
    if s.count(a)!=1:
        raise ValueError("unexpected native PMU anchor: "+repr(a))
    return s.replace(a,z,1)

def source(name,data):
    if git_blob(data)!=PINS[name]:
        raise ValueError("PMU source differs from pinned vendor blob: "+name)
    return data.decode("ascii")

def patch_core(data):
    s=source("xpfw_core.c",data)
    s=once(s,"XStatus XPfw_CoreDispatchEvent(u32 EventId)",
        "extern void M085Test3ObserveEvent(u32);\n"
        "extern void M085Test3ObserveIpi(u32,u32,const u32 *,u8);\n\n"
        "XStatus XPfw_CoreDispatchEvent(u32 EventId)")
    s=once(s,"\tu32 CallCount = 0U;\n\tif ((CorePtr != NULL) && (EventId < XPFW_EV_MAX)) {",
        "\tu32 CallCount = 0U;\n"
        "\t/* Invalidate before dispatch; NEVER suppress a vendor event. */\n"
        "\tM085Test3ObserveEvent(EventId);\n"
        "\tif ((CorePtr != NULL) && (EventId < XPFW_EV_MAX)) {")
    s=once(s,"\t\t\t/* Dispatch based on IPI ID (MSB 16 bits of Word-0) of the module */",
        "\t\t\tM085Test3ObserveIpi(IpiNum,\n"
        "\t\t\t\tIpi0InstPtr->Config.TargetList[MaskIndex].Mask,\n"
        "\t\t\t\tPayload, XPFW_IPI_MAX_MSG_LEN);\n"
        "\t\t\t/* Dispatch based on IPI ID (MSB 16 bits of Word-0) of the module */")
    return s.encode("ascii")

PM_ADAPTER=r"""
/* M08.5 Test3 candidate: preserve every original event/error action.
 * Reject incompatible recovery profiles at compile time; never change the
 * board's actual watchdog/thermal build definitions to satisfy this guard. */
#if !defined(ENABLE_EM) || !defined(ENABLE_MOD_OVERTEMP) || !defined(ENABLE_SCHEDULER)
#error Test3 requires the existing independent EM, thermal and scheduler configuration
#endif
#if defined(ENABLE_RECOVERY) || defined(ENABLE_POS) || defined(ENABLE_CUSTOM_MOD) || defined(ENABLE_RUNTIME_OVERTEMP) || defined(ENABLE_CSU_MULTIBOOT)
#error Test3 profile does not support autonomous reentry or mutable extra services
#endif
#if defined(USE_DDR_FOR_APU_RESTART) && defined(ENABLE_SECURE)
#error Test3 profile does not support DDR-backed FSBL restart
#endif
#if XPFW_IPI_MAX_MSG_LEN < M085_T3_WORDS
#error Test3 requires the fixed seven-word PMU IPI data protocol
#endif

extern u32 M085EmReady;
extern u32 M085OvertempReady(void);
extern volatile u32 M085Test3CommonReady;
static struct m085_t3_lifetime M085Test3Lifetime;

void M085Test3ObserveEvent(u32 event)
{
    m085_t3_observe(&M085Test3Lifetime,M085_T3_EVENT,event);
}

void M085Test3ObserveIpi(u32 ipi,u32 src,const u32 *payload,u8 len)
{
    /* Existing version and chip-ID queries have no lifecycle mutation.
     * Unknown requests invalidate first, then retain original dispatch. */
    if(ipi==0U && src==1U && payload && len>=M085_T3_WORDS){
        u32 api=payload[0] & ~0x01000000U;
        if(api==PM_API(PM_GET_API_VERSION) || api==PM_API(PM_GET_CHIPID) ||
           m085_t3_request_shape(payload,len))
            return;
    }
    m085_t3_observe(&M085Test3Lifetime,M085_T3_IPI,ipi);
}
static uint32_t M085Test3ReadWord(uint32_t address)
{
    return XPfw_Read32(address);
}
static int M085Test3Ready(void)
{
    const u32 complete=FSBL_COMPLETION | PMUFW_COMPLETION;
    return PmConfigObjectIsLoaded() && M085EmReady==1U &&
        M085OvertempReady()==1U && M085Test3CommonReady==1U &&
        (XPfw_Read32(PMU_GLOBAL_GLOBAL_GEN_STORAGE5)&complete)==complete &&
        m085_t3_final_record(M085Test3ReadWord);
}
static int M085Test3PrivateIpi(const XPfw_Module_t *module,u32 ipi,u32 src,
                             const u32 *payload,u8 len)
{
    uint32_t response[M085_T3_WORDS];
    /* API zero is outside XPfw_PmCheckIpiRequest's valid PM API interval.
     * Exact magic and source, no collision with an existing PM request. */
    if(!payload || len<2U || payload[0]!=M085_T3_HEADER ||
       payload[1]!=M085_T3_MAGIC)return 0;
    if(ipi!=0U || src!=1U || src!=IPI_PMU_0_IER_APU_MASK){
        m085_t3_fail(&M085Test3Lifetime,M085_T3_BAD_REQUEST,0U);
        return 1;
    }
    m085_t3_request(&M085Test3Lifetime,1U,M085Test3Ready(),payload,len,response);
    if(XST_SUCCESS!=XPfw_IpiWriteResponse(module,src,response,M085_T3_WORDS))
        m085_t3_fail(&M085Test3Lifetime,M085_T3_RESPONSE,0U);
    return 1;
}
"""

def patch_pm(data):
    s=source("xpfw_mod_pm.c",data)
    s=once(s,'#include "pm_defs.h"','#include "pm_defs.h"\n#include "pm_config.h"\n#include "m085_test3_lifetime.h"')
    s=once(s,"const XPfw_Module_t *PmModPtr;\n","const XPfw_Module_t *PmModPtr;\n"+PM_ADAPTER)
    s=once(s,"\tu32 isrVal;\n\n\tswitch (IpiNum) {",
        "\tu32 isrVal;\n\n"
        "\tif (M085Test3PrivateIpi(ModPtr,IpiNum,SrcMask,Payload,Len))\n"
        "\t\treturn;\n\n\tswitch (IpiNum) {")
    return s.encode("ascii")

def patch_common(data):
    s=source("xpfw_mod_common.c",data)
    s=once(s,"static const XPfw_Module_t *CommonModPtr;",
        "static const XPfw_Module_t *CommonModPtr;\n"
        "volatile u32 M085Test3CommonReady;\n"
        "static u32 M085Test3CommonFailed;")
    # Five distinct error branches in the original FSBL-completion task.
    # Insert sticky failure just before each original diagnostic, without
    # changing the underlying EM operation or its action.
    a=s.index("static void CheckFsblCompletion(void)")
    z=s.index("static void CommonCfgInit(",a)
    part=s[a:z]
    import re
    pattern=r'^([ \t]*)XPfw_Printf\(DEBUG_DETAILED,"Common: Set error action for "'
    part,n=re.subn(pattern,r'\1M085Test3CommonFailed = 1U;\n\g<0>',part,flags=re.M)
    if n!=5:raise ValueError("unexpected common EM action error branches")
    anchor="\t\tStatus = XPfw_CoreRemoveTask(CommonModPtr, (u32)CHECK_FSBL_COMPLETION,\n\t\t\t\t&CheckFsblCompletion);"
    part=once(part,anchor,anchor+
        "\n\t\tif (Status != XST_SUCCESS) M085Test3CommonFailed = 1U;"
        "\n\t\tif (!M085Test3CommonFailed && Status == XST_SUCCESS)\n"
        "\t\t\tM085Test3CommonReady = 1U;")
    return (s[:a]+part+s[z:]).encode("ascii")

PATCHES={"xpfw_core.c":patch_core,"xpfw_mod_pm.c":patch_pm,"xpfw_mod_common.c":patch_common}
