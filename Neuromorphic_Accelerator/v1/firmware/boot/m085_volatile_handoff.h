/* SPDX-License-Identifier: MIT
 * Volatile JTAG diagnostic handshake. Debugger is trusted operator, not
 * an attested master. This record never authorizes accelerator ARM.
 * Separate magic from the ordinary XLNX boot record.
 */
#ifndef M085_VOLATILE_HANDOFF_H
#define M085_VOLATILE_HANDOFF_H
#include "m085_boot_handoff.h"
#define M085_JTAG_RELEASE UINT64_C(0x4d303835) /* one aligned 32-bit release word */
#define M085_JTAG_WAIT_SECONDS 300U
static inline void m085_jtag_record(volatile struct m085_xbl_params *p, uint8_t state)
{
    unsigned i;
    p->magic[0]=0;
    p->count=1;
    for(i=0;i<8;i++){
        p->entry[i].pc=0;
        p->entry[i].flags=0;
    }
    p->entry[0].pc=M085_BL33_ENTRY;
    p->entry[0].flags=0x10U;
    p->magic[1]='0';p->magic[2]='8';p->magic[3]=state;
    p->magic[0]='M';
}
static inline int m085_jtag_exact(uint64_t address, const volatile struct m085_xbl_params *p,
                                  uint8_t state,uint64_t release)
{
    unsigned i;
    if(address!=M085_HANDOFF_ADDRESS || !p || p->magic[0]!='M' ||
       p->magic[1]!='0' || p->magic[2]!='8' || p->magic[3]!=state ||
       p->count!=1 || p->entry[0].pc!=M085_BL33_ENTRY || p->entry[0].flags!=0x10U)
        return 0;
    for(i=1;i<8;i++)
        if(p->entry[i].pc!=0 || p->entry[i].flags!=(i==7?release:0U))
            return 0;
    return 1;
}
static inline int m085_jtag_handoff_valid(uint64_t address,const volatile struct m085_xbl_params *p)
{
    return m085_jtag_exact(address,p,'5',0);
}
#endif
