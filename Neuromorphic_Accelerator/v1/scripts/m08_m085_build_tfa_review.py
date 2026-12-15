#!/usr/bin/env python3
"""Offline-only AMD TF-A 2025.2 restricted BL31 compilation receipt.
No Bootgen, BOOT.BIN, device access, flash, SSH or deployment operation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
TAG = "xlnx_rebase_v2.12_2025.2"
REV = "894ecd0737173617c91748dfbcfa1deca7971439"
URL = "https://github.com/Xilinx/arm-trusted-firmware.git"
PKG = "plat/xilinx/zynqmp/m085_research"
SIP = "plat/xilinx/zynqmp/sip_svc_setup.c"
STD = "services/std_svc/std_svc_setup.c"
SETUP = "plat/xilinx/zynqmp/bl31_zynqmp_setup.c"
PINS = {
    SETUP: "65616e59927f6b83d409157a42ac93403be35fab",
    "plat/xilinx/common/plat_startup.c": "5246a55158a1b0bd52652a3f6e2416b9fff30ab2",
    "plat/xilinx/common/include/plat_startup.h": "5270e13016dca7a349dce2db2e0bb61255669721",
    "plat/xilinx/zynqmp/include/zynqmp_def.h": "cd3bbbc64660ab363af75672681eab79cf8e5172",
    SIP: "534eb33cc5f716201efd6c43ecafcfd0d0076c9f",
    STD: "deca1c044f4cd47b1b3d905c24a078ed9d7cc73f",
    "plat/xilinx/zynqmp/platform.mk": "f45cf7914b3d2a6daad0d3e26049bd80cc6ed6cd",
    "plat/xilinx/common/include/custom_svc.h": "2884b6900659c00b381b4a57cc4704973ca7252d",
    "plat/xilinx/zynqmp/plat_psci.c": "7413136f545b40e4703dd91a3c4baa5d74d506a6",
    "plat/xilinx/zynqmp/pm_service/zynqmp_pm_svc_main.c": "ce950c22840dd8c08f9e79bd05f3b358f5c0c8fc",
    "plat/xilinx/common/include/pm_defs.h": "507ee37a77163af6b4e9a9ba1d3f0dcf0527d9e4",
}
INPUTS = [
    "firmware/tfa2025_2/m085_lifecycle_policy.h",
    "firmware/tfa2025_2/m085_custom_svc.c",
    "firmware/tfa2025_2/m085_boot_handoff.h",
    "firmware/tfa2025_2/m085_ps_route_readback.h",
    "firmware/tfa2025_2/m085_hp0_xmpu.h",
    "firmware/tfa2025_2/m085_csr_probe.h",
    "firmware/tfa2025_2/m085_csr_probe_svc.c",
    "firmware/tfa2025_2/m085_startup_qualify.h",
    "firmware/tfa2025_2/m085_startup_qualify_platform.h",
    "firmware/tfa2025_2/m085_hp0_xmpu.c",
    "firmware/boot/m085_volatile_handoff.h",
    "firmware/tfa2025_2/custom_pkg.mk",
    "firmware/m08_m085_fw_service.h",
    "scripts/m08_m085_build_tfa_review.py",
]

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def once(s, before, after):
    if s.count(before) != 1:
        raise ValueError("unexpected pinned dispatcher anchor: " + repr(before))
    return s.replace(before, after, 1)

def patch_sip(s):
    s = once(s, "#include <custom_svc.h>", '#include <custom_svc.h>\n#include "m085_lifecycle_policy.h"')
    s = once(s, "if (is_pm_fid(smc_fid)) {",
             "if (is_pm_fid(smc_fid)) {\n"
             "\t\tif (!m085_sip_pm_allowed(smc_fid))\n"
             "\t\t\tSMC_RET1(handle, PM_RET_ERROR_ACCESS);")
    s = once(s, "if (is_ipi_fid(smc_fid)) {",
             "if (is_ipi_fid(smc_fid)) {\n"
             "\t\tSMC_RET1(handle, SMC_UNK);\n"
             "\t\t/* No mailbox proxy in the research build. */")
    # Remove unreachable IPI invocation completely.
    s = once(s, "return ipi_smc_handler(smc_fid, x1, x2, x3, x4, cookie, handle,\n"
                "\t\t\t\t      flags);", "")
    return s

def patch_std(s):
    s = once(s, "#include <lib/psci/psci.h>", '#include <lib/psci/psci.h>\n#include "m085_lifecycle_policy.h"')
    return once(s, "if (is_psci_fid(smc_fid)) {\n\t\tuint64_t ret;",
                "if (is_psci_fid(smc_fid)) {\n\t\tuint64_t ret;\n"
                "\t\tif (!m085_psci_allowed(smc_fid))\n"
                "\t\t\tSMC_RET1(handle, (uint64_t)(int64_t)PSCI_E_DENIED);\n"
                "\t\tif (smc_fid == PSCI_FEATURES && !m085_psci_feature_allowed(x1))\n"
                "\t\t\tSMC_RET1(handle, (uint64_t)(int64_t)PSCI_E_NOT_SUPPORTED);")

def patch_setup(s, volatile_deny=False):
    s=once(s,"#include <custom_svc.h>",'#include <custom_svc.h>\n#include "m085_boot_handoff.h"\n#include "m085_ps_route_readback.h"')
    # No default JTAG boot. The original parser silently skips unsuitable
    # entries and chooses the last applicable image; use only fixed entry.
    start=s.index("static inline void bl31_set_default_config(void)")
    end=s.index("static inline uint64_t read_cntvct_el0(void)",start)
    s=s[:start]+s[end:]
    start=s.index("\tif (zynqmp_get_bootmode() == ZYNQMP_BOOTMODE_JTAG) {")
    end=s.index("\tif (bl32_image_ep_info.pc != 0U) {",start)
    s=s[:start]+r"""	/* M08.5: only the exact accepted FSBL OCM handoff. */
	if (zynqmp_get_bootmode() == ZYNQMP_BOOTMODE_JTAG ||
	    tfa_handoff_addr != M085_HANDOFF_ADDRESS ||
	    !m085_handoff_valid(tfa_handoff_addr,
	        (const struct m085_xbl_params *)(uintptr_t)tfa_handoff_addr))
		panic();
	/* Set the fixed nonsecure AArch64 EL2 entry, not a caller pointer.
	 * Parameter headers and security state are initialized above.
	 */
	bl33_image_ep_info.pc = M085_BL33_ENTRY;
	bl33_image_ep_info.spsr = (uint32_t)SPSR_64(MODE_EL2, MODE_SP_ELX,
	                                           DISABLE_ALL_EXCEPTIONS);
	EP_SET_EE(bl33_image_ep_info.h.attr, EP_EE_LITTLE);
	/* Fixed PS-side readbacks only after FSBL handoff. No PL MMIO,
	 * no runtime mutation and no ARM authority from matching values.
	 * Native compile is not proof of physical register accessibility.
	 */
	for (unsigned int i=0; i<M085_PS_ROUTE_COUNT; i++) {
		const struct m085_ps_check *c=&m085_ps_route_checks[i];
		uint32_t observed=mmio_read_32(c->address);
		NOTICE("M085_PS %08x %08x mask=%08x expected=%08x\n",
		       c->address, observed, c->mask, c->expected);
		if ((observed & c->mask) != c->expected)
			panic();
	}
	NOTICE("M085: fixed PS route values matched; ARM still disabled\n");
	/* Partial platform containment only. The custom SMC still refuses. */
	extern int m085_hp0_boot_lock(void);
	if (!m085_hp0_boot_lock())
		panic();
	NOTICE("M085: HP0 XMPU3 locked; ARM still disabled\n");
"""+s[end:]
    if volatile_deny:
        s=once(s,'#include "m085_boot_handoff.h"','#include "m085_boot_handoff.h"\n#include "m085_volatile_handoff.h"')
        s=once(s,"if (zynqmp_get_bootmode() == ZYNQMP_BOOTMODE_JTAG ||",
                 "if (zynqmp_get_bootmode() != ZYNQMP_BOOTMODE_JTAG ||")
        s=once(s,"!m085_handoff_valid(tfa_handoff_addr,","!m085_jtag_handoff_valid(tfa_handoff_addr,")
        s=once(s,'NOTICE("M085: fixed PS route values matched; ARM still disabled\\n");',
                 'NOTICE("M085: volatile JTAG deny-only handoff; ARM disabled\\n");')
        # Consume before any later fallible check. This is only a replay
        # guard for the controlled diagnostic, not authentication of JTAG.
        s=once(s,"\t/* Set the fixed nonsecure AArch64 EL2 entry",
                 "\tmmio_write_32(PMU_GLOBAL_GEN_STORAGE6, 0U);\n"
                 "\tdsbsy();\n"
                 "\tif (mmio_read_32(PMU_GLOBAL_GEN_STORAGE6) != 0U)\n\t\tpanic();\n"
                 "\t/* Set the fixed nonsecure AArch64 EL2 entry")
        s=once(s,"#include <assert.h>","#include <assert.h>\n#include <arch_helpers.h>")
    return s


def command(args, cwd, log, env=None):
    with log.open("xb") as f:
        f.write((json.dumps([str(a) for a in args]) + "\n").encode())
        f.flush()
        rc = subprocess.run([str(a) for a in args], cwd=cwd, stdout=f,
                            stderr=subprocess.STDOUT, env=env, check=False).returncode
        f.write(("\nexit=" + str(rc) + "\n").encode())
    if rc:
        raise RuntimeError(f"command failed ({rc}): {log}")

def capture_ps_reference(receipt, path):
    # Existing diagnostic only; NEVER a live PS configuration witness.
    if path is None:
        return
    path = path.resolve(strict=True)
    base = (Path.home()/"Thesis_Evidence/M08").resolve()
    if path.parent != base or not path.name.startswith("m08_m085_staged_admission_integrated_v6_"):
        raise ValueError("PS reference must be an existing v6 evidence directory")
    files = [p for p in (path/"project").rglob("*") if p.is_file() and
             (p.name in ("psu_init.c","psu_init.tcl") or p.name.endswith("ps_0.xci")
              or p.name=="m08_m085_staged_admission_integrated_v6_bd.bd")]
    report = path/"reports/11_realized_bd.tcl"
    if report.is_file():
        files.append(report)
    if not any(p.name=="psu_init.c" for p in files) or not any(p.name=="psu_init.tcl" for p in files):
        raise ValueError("v6 generated PS init sources absent")
    for p in files:
        if p.is_symlink() or not p.resolve().is_relative_to(path):
            raise ValueError("unexpected symlink in v6 reference")
        target=receipt/"v6_reference"/p.relative_to(path)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
    (receipt/"v6_reference_origin.txt").write_text(str(path)+"\n")

def build(out, cross, ps_reference=None, volatile_deny=False, csr_probe=False, startup_qualify=False):
    if startup_qualify and not (volatile_deny and csr_probe):
        raise ValueError("startup qualification requires volatile CSR probe profile")
    if csr_probe and not volatile_deny:
        raise ValueError("CSR probe requires volatile JTAG profile")
    receipt = out / "receipt"
    receipt.mkdir()
    src = out / "tfa"
    outcome = {"status": "FAILED_OR_INCOMPLETE", "tfa_revision": REV,
               "physical_release": False, "arm_enabled": False,
               "profile": ("VOLATILE_JTAG_STARTUP_QUALIFY" if startup_qualify else
                           "VOLATILE_JTAG_CSR_PROBE" if csr_probe else
                           "VOLATILE_JTAG_DENY_ONLY" if volatile_deny else "FIXED_NON_JTAG")}
    try:
        tools={name:shutil.which(name) for name in
               (cross+"gcc",cross+"readelf","vivado","vitis","xsct","bootgen",
                "petalinux-build","mb-gcc","dtc","git","make")}
        (receipt/"tool_paths.json").write_text(json.dumps(tools,indent=2)+"\n")
        capture_ps_reference(receipt,ps_reference)
        if not shutil.which(cross + "gcc") or not shutil.which(cross + "readelf"):
            raise RuntimeError("AArch64 GNU compiler not found: " + cross + "gcc")
        command([cross+"gcc", "--version"], out, receipt/"compiler.txt")
        command(["git", "clone", "--depth", "1", "--branch", TAG, URL, src],
                out, receipt/"clone.txt")
        got = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=src, text=True).strip()
        if got != REV:
            raise RuntimeError("vendor tag resolved to unexpected SHA: " + got)
        (receipt/"upstream.json").write_text(json.dumps({"url": URL, "tag": TAG,
                    "commit": got, "file_blobs": PINS}, indent=2)+"\n")
        for path, sha in PINS.items():
            data = (src/path).read_bytes()
            if blob(data) != sha:
                raise RuntimeError("upstream blob mismatch: " + path)
            dest = receipt/"upstream"/path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        owner_sha = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(owner_sha+"\n")
        pkg = src/PKG
        pkg.mkdir()
        for path in INPUTS:
            data = (ROOT/path).read_bytes()
            tracked = subprocess.check_output(["git","show",f"{owner_sha}:Neuromorphic_Accelerator/v1/{path}"],cwd=ROOT)
            if data != tracked:
                raise RuntimeError("owner input differs from committed source: "+path)
            dest = receipt/"inputs"/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
            if path.startswith("firmware/"):
                (pkg/Path(path).name).write_bytes(data)
        if csr_probe:
            platform="plat/xilinx/zynqmp/include/platform_def.h"
            data=(src/platform).read_bytes()
            if blob(data)!="bf6ed58bba5115b3e9544bba90314276c7f6034f":
                raise ValueError("platform_def.h pin mismatch")
            original=receipt/"upstream"/platform
            original.parent.mkdir(parents=True,exist_ok=True)
            original.write_bytes(data)
            modified=data.decode().replace("#define MAX_MMAP_REGIONS\t\t8","#define MAX_MMAP_REGIONS\t\t10").replace("#define MAX_MMAP_REGIONS\t\t7","#define MAX_MMAP_REGIONS\t\t9").replace("#define MAX_XLAT_TABLES\t\t\t8","#define MAX_XLAT_TABLES\t\t\t12").replace("#define MAX_XLAT_TABLES\t\t\t5","#define MAX_XLAT_TABLES\t\t\t9")
            if modified==data.decode():raise ValueError("no map capacity change")
            (src/platform).write_text(modified)
            dest=receipt/"patched"/platform
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(modified)
            f=pkg/"m085_custom_svc.c"
            defines="#define M085_CSR_PROBE 1\n"
            if startup_qualify:defines+="#define M085_STARTUP_QUALIFY 1\n"
            f.write_text(defines+(pkg/"m085_csr_probe_svc.c").read_text())
            (receipt/"probe_custom_svc.c").write_bytes(f.read_bytes())
        for path, patch in ((SIP,patch_sip),(STD,patch_std),(SETUP,lambda s:patch_setup(s,volatile_deny))):
            p = src/path
            p.write_text(patch(p.read_text()))
            dest = receipt/"patched"/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(p.read_bytes())
        command(["git","diff","--",SIP,STD,SETUP],src,receipt/"dispatcher.diff")
        env = dict(os.environ)
        # Avoid inherited make flags and caller overrides of the fixed build.
        for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):
            env.pop(key,None)
        command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
                 "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1",
                 "CUSTOM_PKG_PATH="+PKG,"CROSS_COMPILE="+cross,"bl31"],
                src,receipt/"build.txt",env)
        built = src/"build/zynqmp/debug/bl31"
        for name in ("bl31.elf","bl31.map"):
            f = built/name
            if not f.is_file() or f.stat().st_size == 0:
                raise RuntimeError("missing BL31 output: "+str(f))
            shutil.copyfile(f,receipt/name)
        command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        # Even a successful compile is a non-deployable artifact.
        outcome["status"] = "BUILD_ONLY_PASS"
    except Exception as e:
        outcome["error"] = str(e)
    finally:
        (receipt/"result.json").write_text(json.dumps(outcome,indent=2)+"\n")
        rows=[]
        for f in sorted(receipt.rglob("*")):
            if f.is_file():
                rows.append(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.relative_to(receipt).as_posix())
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_tfa_build_receipt.tar.gz","x:gz") as archive:
            archive.add(receipt,arcname="receipt")
    print(json.dumps(outcome,indent=2))
    print(out/"original_tfa_build_receipt.tar.gz")
    return 0 if outcome["status"]=="BUILD_ONLY_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    ap.add_argument("--ps-reference",type=Path)
    ap.add_argument("--volatile-deny",action="store_true")
    ap.add_argument("--csr-probe",action="store_true")
    ap.add_argument("--startup-qualify",action="store_true")
    args=ap.parse_args()
    if args.csr_probe and not args.volatile_deny:ap.error("--csr-probe requires --volatile-deny")
    if args.startup_qualify and not (args.csr_probe and args.volatile_deny):ap.error("--startup-qualify requires --volatile-deny --csr-probe")
    out=args.out.resolve(strict=True)
    expected=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=expected or not out.name.startswith("m08_m085_tfa_review_") or not out.is_dir() or any(out.iterdir()):
        ap.error("use fresh mktemp directory under ~/Thesis_Evidence/M08/m08_m085_tfa_review_*")
    return build(out,args.cross,args.ps_reference,args.volatile_deny,args.csr_probe,args.startup_qualify)

if __name__=="__main__":
    sys.exit(main())
