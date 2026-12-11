#!/usr/bin/env python3
"""Exact accepted FSBL handoff source -> volatile JTAG deny-only stage."""
import hashlib
from m08_m085_boot_integration_review import sha
BASE_SHA="cabeae1d63dcb02336d36fc967eb53586b977c2537d1f1b66c8466c0bd846cbf"

def once(s,a,b):
    if s.count(a)!=1:raise ValueError("unexpected FSBL anchor: "+repr(a))
    return s.replace(a,b,1)

def patch_volatile(data):
    if sha(data)!=BASE_SHA:raise ValueError("not accepted changed FSBL handoff")
    s=data.decode()
    s=once(s,'#include "xfsbl_bs.h"','#include "xfsbl_bs.h"\n#include "m085_volatile_handoff.h"')
    anchor="\t/* Restoring the SD card detection signal */"
    s=once(s,anchor,r"""	/* Dedicated diagnostic: only A53_0 at EL3, system reset, JTAG.
	 * Never treat the debug path as a secure lifecycle witness.
	 */
	u64 mpidr, el;
	__asm__ volatile("mrs %0, mpidr_el1" : "=r"(mpidr));
	__asm__ volatile("mrs %0, CurrentEL" : "=r"(el));
	XFsbl_Out32(PMU_GLOBAL_GLOB_GEN_STORAGE6, 0U);
	__asm__ volatile("dsb sy" ::: "memory");
	if (FsblInstancePtr->PrimaryBootDevice != XFSBL_JTAG_BOOT_MODE ||
	    FsblInstancePtr->ResetReason != XFSBL_SYSTEM_RESET ||
	    EarlyHandoff != FALSE || (mpidr & 0xff00ffffffULL) != 0U || el != 12U) {
		Status = XFSBL_ERROR_HOOK_BEFORE_HANDOFF;
		goto END;
	}
"""+anchor)
    start=s.index("\tif (FsblInstancePtr->PrimaryBootDevice ==\n\t\t\tXFSBL_JTAG_BOOT_MODE)")
    end=s.index("\t/**\n\t * if XIP image present",start)
    s=s[:start]+r"""	/* DDR initialized, cache disabled, exact PM configuration accepted.
	 * Expose only the staging record; BL31 rejects it until final M085.
	 */
	{
		volatile struct m085_xbl_params *p =
			(volatile struct m085_xbl_params *)(uintptr_t)M085_HANDOFF_ADDRESS;
		u64 start, now, freq;
		m085_jtag_record(p, 'W');
		__asm__ volatile("dsb sy" ::: "memory");
		XFsbl_Out32(PMU_GLOBAL_GLOB_GEN_STORAGE6, (u32)M085_HANDOFF_ADDRESS);
		XFsbl_Printf(DEBUG_PRINT_ALWAYS,"M085 JTAG STAGING ONLY\r\n");
		__asm__ volatile("mrs %0, cntfrq_el0" : "=r"(freq));
		__asm__ volatile("mrs %0, cntpct_el0" : "=r"(start));
		if (freq < 1000000U || freq > 500000000U)
			goto m085_fail;
		do {
			__asm__ volatile("mrs %0, cntpct_el0" : "=r"(now));
			if (now - start >= freq * M085_JTAG_WAIT_SECONDS)
				goto m085_fail;
		} while (p->entry[7].flags == 0U);
		__asm__ volatile("dsb sy" ::: "memory");
		if (!m085_jtag_exact(M085_HANDOFF_ADDRESS, p, 'W', M085_JTAG_RELEASE))
			goto m085_fail;
		/* Vendor PL_DONE and PCAP reset. No staging record is accepted
		 * if PL configuration or generated isolation/reset fails.
		 */
		if (XFsbl_PLCheckForDone() != XFSBL_SUCCESS ||
		    psu_ps_pl_isolation_removal_data() != 1U ||
		    psu_ps_pl_reset_config_data() != 1U)
			goto m085_fail;
		m085_jtag_record(p, '5');
		__asm__ volatile("dsb sy" ::: "memory");
		XFsbl_Out32(XFSBL_ERROR_STATUS_REGISTER_OFFSET, XFSBL_COMPLETED);
		XFsbl_Printf(DEBUG_PRINT_ALWAYS,"M085 JTAG FINAL DENY HANDOFF\r\n");
		XFsbl_HandoffExit(M085_BL31_ENTRY, XFSBL_HANDOFFEXIT);
	m085_fail:
		p->magic[0]=0;
		__asm__ volatile("dsb sy" ::: "memory");
		XFsbl_Out32(PMU_GLOBAL_GLOB_GEN_STORAGE6, 0U);
		Status = XFSBL_ERROR_HOOK_BEFORE_HANDOFF;
		goto END;
	}

"""+s[end:]
    return s.encode()
