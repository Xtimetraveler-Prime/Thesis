/* SPDX-License-Identifier: GPL-2.0-only
 * Fixed EL3 wire contract: no arbitrary FID, address or register proxy.
 * Kernel calls only; no proof of physical lifecycle or firmware identity.
 */
#ifndef M08_M085_STATIC_SMC_H
#define M08_M085_STATIC_SMC_H
#define M085_SMC_FID 0xc2002000UL
enum m085_smc_op { M085_SMC_CLAIM=1, M085_SMC_LIVE, M085_SMC_ARM,
                    M085_SMC_REVOKE, M085_SMC_RELEASE };
static inline int m085_smc_payload(unsigned int op,unsigned long a,unsigned long b)
{
    switch(op){
    case M085_SMC_ARM:return a==0x7fef0000UL && b==65536UL;
    case M085_SMC_LIVE:return a<=1 && b==0;
    case M085_SMC_CLAIM:case M085_SMC_REVOKE:case M085_SMC_RELEASE:return !a && !b;
    default:return 0;
    }
}
static inline int m085_smc_result(unsigned int op,unsigned long value)
{
    /* Do not truncate high bits or interpret SMCCC_UNKNOWN as success. */
    switch(op){
    case M085_SMC_LIVE:return value==1UL;
    case M085_SMC_CLAIM:case M085_SMC_ARM:
        if(value==1UL)return 1;
        return value==0UL?0:-1;
    case M085_SMC_REVOKE:case M085_SMC_RELEASE:return value==0UL?0:-1;
    default:return -1;
    }
}
#endif
