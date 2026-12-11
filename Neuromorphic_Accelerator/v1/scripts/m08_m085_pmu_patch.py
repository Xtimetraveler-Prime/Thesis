#!/usr/bin/env python3
"""Pinned PMU dispatcher patch for offline build review, not deployment."""
import hashlib

PM_CORE_BLOB="381e9f9e199e1f95f1eb908d64679a93cd950dde"

def patch_pm_core(data):
    if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=PM_CORE_BLOB:
        raise ValueError("PMU source does not match pinned embeddedsw 2025.2 pm_core.c")
    s=data.decode()
    start="void PmProcessRequest(PmMaster *const master, const u32 *pload)\n{\n"
    if s.count(start)!=1:
        raise ValueError("PMU dispatcher anchor changed")
    s=s.replace(start,start+"\tstatic bool m085ConfigAttempted = false;\n",1)
    start_idx=s.index(start)
    marker="\n\tswitch (apiId) {\n\tcase PM_API(PM_SELF_SUSPEND):"
    if s[start_idx:].count(marker)!=1:
        raise ValueError("PMU dispatch switch anchor changed")
    guard=r"""
	/* M08.5 BUILD REVIEW ONLY. Preserve vendor approval/security checks.
	 * Permit version/chip ID and one initial APU configuration attempt.
	 * No overlay, reset, power, clock, FPGA, generic MMIO, or other API
	 * forwarding. The independent fault/event paths remain unchanged.
	 * First config is trusted boot input, NOT a proven physical lock.
	 */
	if ((pload[0] & ~0x010000FFU) != 0U) {
		IPI_RESPONSE1(master->ipiMask, XST_PM_NO_ACCESS);
		goto done;
	}
	if (apiId == PM_API(PM_SET_CONFIGURATION)) {
		if (m085ConfigAttempted || PmConfigObjectIsLoaded() ||
		    IPI_PMU_0_IER_APU_MASK == 0U ||
		    master->ipiMask != IPI_PMU_0_IER_APU_MASK ||
		    pload[0] != PM_API(PM_SET_CONFIGURATION)) {
			IPI_RESPONSE1(master->ipiMask, XST_PM_NO_ACCESS);
			goto done;
		}
		m085ConfigAttempted = true;
	} else if ((apiId != PM_API(PM_GET_API_VERSION)) &&
		   (apiId != PM_API(PM_GET_CHIPID))) {
		IPI_RESPONSE1(master->ipiMask, XST_PM_NO_ACCESS);
		goto done;
	}
"""
    return (s[:start_idx]+s[start_idx:].replace(marker,guard+marker,1)).encode()
