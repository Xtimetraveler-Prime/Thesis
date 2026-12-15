#!/usr/bin/env python3
"""Recover the exact successful Track B three-image trace-off baseline and build only changed FSBL.
No baseline rebuild, Vivado, Linux compilation, target access or boot authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_track_b_trace_off_boot_inputs as b
import m08_application_protected_fsbl as previous
import m08_application_prepare_inputs as prep
import m08_m085_qualified_physical_session as q
import m08_m085_boot_firmware_patch as harden
import m08_m085_volatile_fsbl_patch as volatile
import m08_m085_volatile_fsbl_review as native
import m08_m085_test3_tfa_native as prior
from m08_m085_boot_integration_review import patch_fsbl, find_archive
from m08_m085_native_boot_review import run

BASE_SHA = "e26b86ff05d778cbed39b1c473bb7aa0658cd1191a07d88d570675536851f40a"
BASE_REV = "63c27e68b2681967297c270cb0fbf36c6d0f0dfc"
BASE_BYTES = 25581516
ELF_SHA = "9273d674463571350e7c585e0a94935a9f26634ff50017a49396d98205b80cb4"
DT_SHA = "f389e5de6f89ae3fdf0d9ca0742cc930c833a0c9909b105592616fee1d048c68"
HEADER_SHA = "c0da3691e2d4961f786251ca34e39d080752a11deb0c12d5ca132520af8e2635"
PREFIX = "vitis_workspace/m085_review_platform/zynqmp_fsbl/"
WRAPPED = b'#include "xfsbl_hw.h"\n\n;'
HEADERS = ("firmware/boot/m085_volatile_handoff.h", "firmware/tfa2025_2/m085_boot_handoff.h")
SCRIPT = "scripts/m08_m085_vitis_volatile_fsbl.py"
SELF = "scripts/m08_application_track_b_trace_off_protected_fsbl.py"
TEST = "tests/test_m08_application_track_b_trace_off_protected_fsbl.py"
INPUTS = tuple(dict.fromkeys((*b.INPUTS, *previous.INPUTS, *prior.INPUTS, *native.INPUTS,
                            SELF, TEST, SCRIPT, *HEADERS,
                            "scripts/m08_application_prepare_inputs.py")))
PASS = "M08_TRACK_B_TRACE_OFF_PROTECTED_FSBL_BINDING_REVIEW_ONLY"
ARCHIVE = "original_application_track_b_trace_off_protected_fsbl.tar.gz"
CONFIG_SHA = "3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4"
BASE_CONFIG_ADDRESS = 0xfffcc300


def verify_init(d, init):
    # Vitis 2025.2 prepends exactly this wrapper ONLY in the FSBL source
    # directory. Never strip arbitrary whitespace, comments or includes.
    for name in ("psu_init.c", "psu_init.h"):
        paths = {n for n in d if n.startswith("vitis_workspace/") and Path(n).name == name}
        if len(paths) != 6 or PREFIX + name not in paths:
            raise ValueError("unexpected generated PS init set")
        for n in paths:
            expected = init[name]
            if n == PREFIX + "psu_init.h":
                expected = WRAPPED + expected
                q.exact(d[n], HEADER_SHA, "reviewed FSBL-local header")
            if d[n] != expected:
                raise ValueError("PS init mismatch: " + n)


def check_result(r):
    if (r.get("status")!=b.PASS or r.get("profile")!="trace_off" or r.get("frames")!=3 or
        r.get("trace") is not False or "error" in r or
        any(r.get(k) is not True for k in ("baseline_fsbl_built","baseline_fsbl_linked",
            "dt_candidate_created","pmu_config_compatible")) or
        any(r.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized",
            "board_access","protected_firmware_built","pmu_rebuilt","physical_authorized","native_acceptance")) or
        (r.get("dt_sha256"),r.get("baseline_fsbl_sha256"),r.get("pm_config_sha256"),
         r.get("pm_config_address"),r.get("pmu_sha256"))!=
        (DT_SHA,ELF_SHA,CONFIG_SHA,BASE_CONFIG_ADDRESS,prior.PMU_SHA)):
        raise ValueError("not exact successful scaled baseline")


def recover(raw,rev):
    d=q.records(q.exact(raw,BASE_SHA,"exact successful scaled trace-off boot-input receipt",BASE_BYTES))
    if len(d)!=128 or d["owner_revision.txt"].decode().strip()!=BASE_REV:
        raise ValueError("baseline receipt revision")
    if set(b.route.prior.subset(d,"inputs/"))!=set(b.INPUTS):
        raise ValueError("baseline source set")
    for name,v in b.route.prior.subset(d,"inputs/").items():
        if v!=q.git_bytes(BASE_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("baseline source identity "+name)
    check_result(json.loads(d["result.json"]))
    q.exact(d["nps1_application.bit"],b.BIT_SHA,"scaled bit",7797842)
    q.exact(d["nps1_application.xsa"],b.XSA_SHA,"scaled XSA",1494706)
    init,rates=b.hardware(d["nps1_application.xsa"])
    if any(d["xsa_ps/"+n]!=v for n,v in init.items()):
        raise ValueError("archived PS init")
    verify_init(d,init)
    names={n:q.sha(v) for n,v in d.items() if n.startswith("vitis_workspace/") and
           Path(n).name in ("psu_init.c","psu_init.h")}
    b.route.prior.exact_json(json.loads(d["bsp_init_review.json"]),names,"BSP PS init review")
    b.route.prior.exact_json(json.loads(d["ps_init_review.json"]),dict(hwh_sha256=b.HWH_SHA,
        ps_init_sha256={k:q.sha(v) for k,v in init.items()},prior_ps_init_identical=True,
        uart_hz=rates[0],pclk_hz=rates[1],physical_authorized=False),"PS init review")
    if not b.baseline_success(d["vitis_stdout.txt"].decode()) or not d["vitis_stdout.txt"].endswith(b"exit=0\n"):
        raise ValueError("baseline compile/link evidence")
    elf=q.exact(d["baseline_fsbl.elf"],ELF_SHA,"scaled baseline FSBL",420960)
    copies=[v for n,v in d.items() if n.startswith("vitis_workspace/") and Path(n).name=="fsbl.elf"]
    if len(copies)!=2 or any(v!=elf for v in copies):
        raise ValueError("baseline FSBL copies")
    addr,words=harden.config_bytes(elf)
    if addr!=BASE_CONFIG_ADDRESS or len(words)!=1772 or words!=d["baseline_config.words"] or q.sha(words)!=CONFIG_SHA:
        raise ValueError("linked PM config mismatch")
    q.exact(d["application_candidate.dtb"],DT_SHA,"scaled candidate DT",46310)
    xpar=d[PREFIX+"zynqmp_fsbl_bsp/include/xparameters.h"].decode()
    for line in ("#define XPAR_IPI0_BASEADDR 0xff300000","#define XPAR_IPI0_IPI_BITMASK 0x1",
                 "#define XPAR_IPI0_IPI_BUF_INDEX 0x2","#define XPAR_IPI0_3_IPI_BITMASK 0x10000",
                 "#define XPAR_IPI0_3_IPI_BUF_INDEX 0x7"):
        if xpar.splitlines().count(line)!=1:
            raise ValueError("APU IPI BSP configuration")
    return d,rates,words


def verify_binding_inputs(d):
    w=json.loads(d["workload.json"])
    if (w["hidden"],w["lanes"],w["trace"],w["window"],w["first"],w["frames"])!=(1000,8,False,97536,0,3):
        raise ValueError("scaled trace-off binding geometry")
    if (w["trace"] is not False or w["physical_authorized"] is not False or
        q.sha(d["m08_application_workload.h"])!=b.route.l.n.HEADER_SHA or
        w["header_sha256"]!=b.route.l.n.HEADER_SHA or
        w["selected_pixels_sha256"]!=b.route.l.n.SELECTED_SHA):
        raise ValueError("scaled workload identity")
    return prep.fmt.Layout(1000,8,False)


def patch_sources(d):
    return {"xfsbl_misc_drivers.c": patch_fsbl(d[PREFIX + "xfsbl_misc_drivers.c"]),
            "xfsbl_handoff.c": volatile.patch_volatile(harden.patch_handoff(d[PREFIX + "xfsbl_handoff.c"]))}


def check_workspace(root, d):
    # Native CMake databases contain absolute paths: keep this exact
    # original workspace and preserve immutable receipt/ELF/source copies.
    names = [n for n in d if n.startswith("vitis_workspace/") and
             Path(n).name in ("fsbl.elf", "psu_init.c", "psu_init.h", "xparameters.h",
                             "pm_cfg_obj.c", "xfsbl_handoff.c", "xfsbl_misc_drivers.c",
                             "compile_commands.json", "CMakeCache.txt")]
    for n in names:
        if b.ex.checked_file(root, n).read_bytes() != d[n]:
            raise ValueError("original workspace drift: " + n)
    fsbl = root / PREFIX
    for n in HEADERS:
        if (fsbl / Path(n).name).exists() or (fsbl / Path(n).name).is_symlink():
            raise ValueError("unexpected prior FSBL patch")
    return fsbl


def build(base, out, archive, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "profile":"trace_off", "frames":3, "trace":False,
              "native_acceptance":False, "physical_authorized":False,
              "physical_release": False, "board_access": False,
              "boot_authorized": False, "arm_authorized": False, "baseline_recovered": False,
              "workspace_modified": False, "protected_fsbl_built": False, "pmu_rebuilt": False,
              "binding_created": False, "bl31_built": False}
    elf_path = None
    try:
        rev = q.current_revision()
        q.write(receipt, "owner_revision.txt", (rev + "\n").encode())
        for n in INPUTS:
            data = (q.ROOT / n).read_bytes()
            if data != q.git_bytes(rev, n):
                raise ValueError("uncommitted input " + n)
            q.write(receipt, "inputs/" + n, data)
        raw = archive.read_bytes()
        d, rates, words = recover(raw,rev)
        lr = find_archive(base, b.route.l.ARCHIVE, b.route.LINUX_SHA).read_bytes()
        er = find_archive(base, b.ex.ARCHIVE, b.EXPORT_SHA).read_bytes()
        rr = find_archive(base, b.route.ARCHIVE, b.ex.ROUTE_SHA).read_bytes()
        if d["accepted_original_track_b_native_export.tar.gz"]!=er:
            raise ValueError("nested original export mismatch")
        exported, _, _ = b.verify_export(er, rr, lr,rev)
        b.route.prior.exact_json(json.loads(d["clock_review.json"]),b.clock_review(q.records(rr)),"clock review replay")
        ld = q.records(lr)
        for n in ("Image", "linux_Image_padded.bin", "application_disabled.dtb", "initramfs.cpio",
                  "bl33.bin", "bl33.elf", "workload.json"):
            if d[n] != ld[n]:
                raise ValueError("accepted Linux payload mismatch " + n)
        if (d["m08_application_workload.h"] != ld["effective/drivers/misc/nps1_application/m08_application_workload.h"]
                or any(d[n] != exported[n] for n in ("nps1_application.bit", "nps1_application.xsa"))):
            raise ValueError("original workload/export mismatch")
        for tool in ("vitis", "fdtput", "dtc", cross + "readelf"):
            if not shutil.which(tool):
                raise ValueError("missing native tool " + tool)
        dt, mem, res = b.final_dt(d["application_disabled.dtb"], out/"replayed.dtb", d["initramfs.cpio"], rates)
        if dt != d["application_candidate.dtb"]:
            raise ValueError("offline DT byte replay mismatch")
        plan = b.layout(d["Image"], dt, d["initramfs.cpio"])
        if (plan["image_size"]!=8388608 or plan["kernel_entry"]!=0x02000000 or
                len(d["linux_Image_padded.bin"])!=8388608 or len(d["initramfs.cpio"])!=3348):
            raise ValueError("trace-off boot runtime identity")
        used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
                "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
        b.validate_ranges(used, mem, res)
        plan["dma_reserved"] = list(b.linux.WINDOW)
        if json.loads(json.dumps({"plan":plan,"used":used,"memory":mem,"reserved":res})) != json.loads(d["boot_layout.json"]):
            raise ValueError("boot layout differs from original")
        q.write(receipt, "accepted_original_boot_inputs.tar.gz", raw)
        q.write(receipt, "baseline_fsbl.elf", d["baseline_fsbl.elf"])
        q.write(receipt, "baseline_config.words", words)
        for n in ("application_candidate.dtb", "boot_layout.json", "linux_Image_padded.bin",
                  "initramfs.cpio", "bl33.bin", "bl33.elf", "workload.json", "m08_application_workload.h", "clock_review.json"):
            q.write(receipt, n, d[n])
        layout=verify_binding_inputs(d)
        result["baseline_recovered"] = True
        # Reuse the actual previously accepted protected PMU; no PMU build.
        pmu = prior.accepted_pmu(base, receipt)
        if (pmu["receipt/reviewed_config.words"] != words or
            d["accepted_pmu_original.tar.gz"]!=(receipt/"accepted_pmu_original.tar.gz").read_bytes() or
            d["accepted_test3_pmufw.elf"]!=(receipt/"accepted_test3_pmufw.elf").read_bytes()):
            raise ValueError("protected PMU configuration does not match new linked FSBL")
        fsbl = check_workspace(archive.parent, d)
        elf_path = fsbl/"build/fsbl.elf"
        changed = patch_sources(d)
        for n, data in changed.items():
            q.write(receipt, "before/" + n, d[PREFIX+n])
            q.write(receipt, "effective/" + n, data)
        headers = {Path(n).name:(q.ROOT/n).read_bytes() for n in HEADERS}
        for n, data in headers.items():
            q.write(receipt, "effective/" + n, data)
        # All preflight checks before the only native workspace mutation.
        result["workspace_modified"] = True
        for n, data in {**changed, **headers}.items():
            (fsbl/n).write_bytes(data)
        rc = run(["vitis", "-s", receipt/"inputs"/SCRIPT], out, receipt/"native_build.txt",
                 dict(os.environ, M085_FSBL_BUILD=str(fsbl/"build")))
        log = (receipt/"native_build.txt").read_text(errors="replace")
        if rc or not native.build_success(log) or not re.search(r"xfsbl_misc_drivers\.c\.(?:obj|o)", log):
            raise ValueError("changed native FSBL compile/link not established")
        if any((fsbl/n).read_bytes() != data for n,data in {**changed, **headers}.items()):
            raise ValueError("native source replaced")
        data = elf_path.read_bytes()
        addr, linked = harden.config_bytes(data)
        if q.sha(data) == ELF_SHA or linked != words:
            raise ValueError("changed FSBL/PMU config")
        q.write(receipt, "protected_fsbl.elf", data)
        if run([cross+"readelf", "-h", "-lW", "-sW", receipt/"protected_fsbl.elf"], out,
               receipt/"protected_fsbl.readelf"):
            raise ValueError("readelf failed")
        syms = (receipt/"protected_fsbl.readelf").read_text()
        if not re.search(r"\b0*fffe9e00\s+136\s+OBJECT\s+\w+\s+\w+\s+\d+\s+ATFHandoffParams\s*$", syms, re.M):
            raise ValueError("fixed handoff symbol")
        result.update(protected_fsbl_built=True, fsbl_sha256=q.sha(data), config_address=addr,
                      pmu_sha256=prior.PMU_SHA)
        # Bind exact measured nonsecure boot payloads and outer firmware.
        # No BL31 exists yet; this is the expected input header, not release.
        header, manifest, digest = prep.package_header(layout, {
            "image": d["linux_Image_padded.bin"], "dtb": dt, "initrd": d["initramfs.cpio"],
            "bl33": d["bl33.bin"]}, {"bitstream": b.BIT_SHA, "pmu": prior.PMU_SHA,
            "fsbl": q.sha(data)}, q.sha(d["m08_application_workload.h"]))
        q.write(receipt, "binding/m08_application_package.h", header.encode())
        q.put_json(receipt, "binding/binding.json", {"binding":manifest,"binding_sha256":digest})
        result.update(status=PASS, binding_created=True, binding_sha256=digest,
                      physical_authorized=False)
    except (Exception, KeyboardInterrupt) as err:
        result["error"] = str(err) or type(err).__name__
    finally:
        if elf_path is not None and elf_path.is_file():
            q.write(receipt, "observed_fsbl.elf", elf_path.read_bytes())
        q.put_json(receipt, "result.json", result)
        q.seal(out, ARCHIVE)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == PASS else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--cross", default="aarch64-linux-gnu-")
    a = p.parse_args()
    base = (Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out, archive = a.out.resolve(strict=True), a.baseline.resolve(strict=True)
    if (a.out.is_symlink() or a.baseline.is_symlink() or out.parent != base or not out.name.startswith("m08_track_b_trace_off_protected_fsbl_")
            or not out.is_dir() or any(out.iterdir()) or archive.parent.parent != base
            or archive.name != b.ARCHIVE or not archive.is_file()):
        p.error("fresh M08 output and original baseline archive required")
    return build(base, out, archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
