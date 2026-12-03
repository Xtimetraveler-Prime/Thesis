/* SPDX-License-Identifier: MIT
 * ZynqMP UG1085/UG1087: HP0/DP share DDR port 3, XMPU3 at FD030000.
 * HP0 has MID 0x280 | AXI ID. The actual capture engine emits ID zero,
 * PROT=000. DDR XMPU granularity is 1 MiB, inclusive end in MiB units.
 * DISTINCT Test3 DDR address-field correction. UG1087 ADDR[27:8]
 * maps to PA[39:20]; the low eight bits of the register are zero.
 * Keep the original exact secure MID, default deny and one-time lock.
 * Installed as m085_hp0_xmpu.h only in the new native build overlay.
 */
#ifndef M085_HP0_XMPU_H
#define M085_HP0_XMPU_H
#include <stdint.h>
#define M085_HP0_BASE UINT32_C(0xfd030000)
#define M085_HP0_LO UINT32_C(0x7fe00000)
#define M085_HP0_END UINT32_C(0x7ff00000)
#define M085_POOL_LO UINT32_C(0x7fef0000)
#define M085_HP0_GRANULE UINT32_C(0x100000)
#define M085_XMPU_START_WORD (M085_HP0_LO >> 12)
#define M085_XMPU_END_WORD ((M085_HP0_END-M085_HP0_GRANULE) >> 12)
_Static_assert((M085_HP0_LO & (M085_HP0_GRANULE-1U))==0 &&
               (M085_HP0_END & (M085_HP0_GRANULE-1U))==0 &&
               M085_HP0_END-M085_HP0_LO==M085_HP0_GRANULE,
               "exact one aligned DDR granule");
_Static_assert(M085_XMPU_START_WORD==UINT32_C(0x0007fe00) &&
               M085_XMPU_END_WORD==UINT32_C(0x0007fe00),
               "UG1087 DDR region address encoding");
#define M085_XMPU_CTRL 0x00U
#define M085_XMPU_POISON 0x0cU
#define M085_XMPU_ISR 0x10U
#define M085_XMPU_LOCK 0x20U
#define M085_XMPU_REGION(n) (0x100U+16U*(n))
#define M085_XMPU_MID UINT32_C(0x03ff0280)
#define M085_XMPU_SECURE_RW 7U
#define M085_XMPU_CTRL_RESET 0x0bU
#define M085_XMPU_CTRL_DENY 0x08U
#define M085_XMPU_POISON_ATTR 0x00100000U
_Static_assert(M085_POOL_LO >= M085_HP0_LO && M085_POOL_LO+0x10000U==M085_HP0_END,
               "pool inside XMPU granule");
struct m085_xmpu_io {
    uint32_t (*read)(void *,uint32_t);
    void (*write)(void *,uint32_t,uint32_t);
    void (*barrier)(void *);
};
static inline uint32_t m085_xr(const struct m085_xmpu_io *io,void *ctx,uint32_t off)
{
    return io->read(ctx,M085_HP0_BASE+off);
}
static inline int m085_xw(const struct m085_xmpu_io *io,void *ctx,uint32_t off,uint32_t val)
{
    io->write(ctx,M085_HP0_BASE+off,val);
    io->barrier(ctx);
    return m085_xr(io,ctx,off)==val;
}
static inline int m085_hp0_policy_matches(const struct m085_xmpu_io *io,void *ctx,
                                           uint32_t lock)
{
    unsigned i;
    if(m085_xr(io,ctx,M085_XMPU_CTRL)!=M085_XMPU_CTRL_DENY ||
       m085_xr(io,ctx,M085_XMPU_POISON)!=M085_XMPU_POISON_ATTR ||
       m085_xr(io,ctx,M085_XMPU_LOCK)!=lock ||
       m085_xr(io,ctx,M085_XMPU_ISR)!=0U ||
       m085_xr(io,ctx,M085_XMPU_REGION(0))!=(M085_XMPU_START_WORD) ||
       m085_xr(io,ctx,M085_XMPU_REGION(0)+4U)!=(M085_XMPU_END_WORD) ||
       m085_xr(io,ctx,M085_XMPU_REGION(0)+8U)!=M085_XMPU_MID ||
       m085_xr(io,ctx,M085_XMPU_REGION(0)+12U)!=M085_XMPU_SECURE_RW)
        return 0;
    for(i=1;i<16;i++)
        if(m085_xr(io,ctx,M085_XMPU_REGION(i)+12U)&1U)
            return 0;
    return 1;
}
/* Only from the reviewed boot-stage, before nonsecure execution, with the
 * PL master not authorized and DP unused. Refuse prior state or any fault;
 * do not clear status, retry, unlock, or restore permissive defaults.
 * A register mismatch means caller must stop the boot; not recover in place.
 */
static inline int m085_hp0_install(const struct m085_xmpu_io *io,void *ctx)
{
    unsigned i;
    if(!io || !io->read || !io->write || !io->barrier)
        return 0;
    if(m085_xr(io,ctx,M085_XMPU_CTRL)!=M085_XMPU_CTRL_RESET ||
       m085_xr(io,ctx,M085_XMPU_POISON)!=0U ||
       m085_xr(io,ctx,M085_XMPU_LOCK)!=0U ||
       m085_xr(io,ctx,M085_XMPU_ISR)!=0U)
        return 0;
    for(i=0;i<16;i++)
        if(m085_xr(io,ctx,M085_XMPU_REGION(i)+12U)&1U)
            return 0;
    if(!m085_xw(io,ctx,M085_XMPU_POISON,M085_XMPU_POISON_ATTR) ||
       !m085_xw(io,ctx,M085_XMPU_CTRL,M085_XMPU_CTRL_DENY) ||
       !m085_xw(io,ctx,M085_XMPU_REGION(0),M085_XMPU_START_WORD) ||
       !m085_xw(io,ctx,M085_XMPU_REGION(0)+4U,M085_XMPU_END_WORD) ||
       !m085_xw(io,ctx,M085_XMPU_REGION(0)+8U,M085_XMPU_MID) ||
       !m085_xw(io,ctx,M085_XMPU_REGION(0)+12U,M085_XMPU_SECURE_RW) ||
       !m085_hp0_policy_matches(io,ctx,0U))
        return 0;
    return m085_xw(io,ctx,M085_XMPU_LOCK,1U) &&
           m085_hp0_policy_matches(io,ctx,1U);
}
#endif
