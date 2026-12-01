/* SPDX-License-Identifier: MIT
 * Fixed boot handoff from accepted FSBL OCM symbol. No generic pointer,
 * JTAG fallback, BL32 or alternate NS entry. BUILD ONLY, not release.
 */
#ifndef M085_BOOT_HANDOFF_H
#define M085_BOOT_HANDOFF_H
#include <stdint.h>
#define M085_HANDOFF_ADDRESS UINT64_C(0xfffe9e00)
#define M085_BL33_ENTRY UINT64_C(0x08000000)
#define M085_BL31_ENTRY UINT64_C(0x1000)
struct m085_xbl_entry { uint64_t pc, flags; };
struct m085_xbl_params { uint8_t magic[4]; uint32_t count; struct m085_xbl_entry entry[8]; };
_Static_assert(sizeof(struct m085_xbl_params)==136,"FSBL handoff ABI");
static inline int m085_handoff_valid(uint64_t address, const struct m085_xbl_params *p)
{
    unsigned int i, ns=0, el3=0;
    if (address!=M085_HANDOFF_ADDRESS || !p)
        return 0;
    if (p->magic[0]!='X' || p->magic[1]!='L' || p->magic[2]!='N' || p->magic[3]!='X' ||
        p->count<1 || p->count>2)
        return 0;
    for (i=0;i<p->count;i++) {
        if (p->entry[i].pc==M085_BL33_ENTRY && p->entry[i].flags==0x10U)
            ns++;
        else if (p->entry[i].pc==M085_BL31_ENTRY && p->entry[i].flags==0x1cU)
            el3++;
        else
            return 0;
    }
    return ns==1 && el3<=1;
}
#endif
