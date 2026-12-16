#!/usr/bin/env python3
"""Recover exact scaled baseline and compile only protected FSBL changes.
No Vivado, Linux/PMU rebuild, binding, target connection or boot authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import m08_option_b_track_b_boot_inputs as b
import m08_option_b_track_a_protected_fsbl as a

q, prior, native, harden = a.q, a.prior, a.native, a.harden
run = a.run
PREFIX, HEADERS, SCRIPT = a.PREFIX, a.HEADERS, a.SCRIPT
CONFIG_SHA, BASE_CONFIG_ADDRESS = a.CONFIG_SHA, a.BASE_CONFIG_ADDRESS
BASE_SHA = "fd6a66a1b98b7f4c626a8885ad9812bddea5755b8510ca8bdf88bf9bc7a83b9c"
BASE_BYTES = 28197481
BASE_REV = "f75f2feb4e86dc7afb2b933cb54f693e973f5b19"
ELF_SHA = "25a8e18425702187efaf6291ee7fdf03d52a751cf5d176fb4e0760bdbaea9ded"
DT_SHA = "b9d05c69d5af003d667874aa50b206c57826a71969ee5af04ff0f228f4fa7989"
SELF = "scripts/m08_option_b_track_b_protected_fsbl.py"
TEST = "tests/test_m08_option_b_track_b_protected_fsbl.py"
INPUTS = tuple(dict.fromkeys((*b.INPUTS, *a.INPUTS, SELF, TEST)))
PASS = "M08_OPTION_B_TRACK_B_PROTECTED_FSBL_REVIEW_ONLY"
ARCHIVE = "original_option_b_track_b_protected_fsbl.tar.gz"


def check_result(r):
    if (r.get("status") != b.PASS or "error" in r or
            any(r.get(k) is not True for k in ("baseline_fsbl_built", "baseline_fsbl_linked",
                "dt_candidate_created", "pmu_config_compatible", "export_recovered")) or
            any(r.get(k) is not False for k in ("physical_release", "boot_authorized",
                "arm_authorized", "board_access", "protected_firmware_built", "pmu_rebuilt",
                "physical_authorized", "owner_enabled", "dt_enabled", "bl31_built",
                "vivado_run", "linux_rebuilt")) or
            (r.get("dt_sha256"), r.get("baseline_fsbl_sha256"), r.get("pm_config_sha256"),
             r.get("pm_config_address"), r.get("pmu_sha256")) !=
            (DT_SHA, ELF_SHA, CONFIG_SHA, BASE_CONFIG_ADDRESS, prior.PMU_SHA)):
        raise ValueError("not exact successful scaled baseline")


def verify_workload(d):
    w = json.loads(d["workload.json"])
    if w != b.WORKLOAD:
        raise ValueError("scaled workload identity")
    q.exact(d["m08_option_b_workload.h"], w["header_sha256"], "scaled workload header", 4071175)
    return w


def recover(raw, rev):
    d = q.records(q.exact(raw, BASE_SHA, "exact scaled boot-input receipt", BASE_BYTES))
    if len(d) != 132 or d["owner_revision.txt"].decode().strip() != BASE_REV:
        raise ValueError("scaled baseline receipt revision")
    b.ex.verify_sources(d, b.INPUTS, BASE_REV, rev)
    check_result(json.loads(d["result.json"]))
    exported, ld, init, rates, identity = b.verify_export(
        d["accepted_original_export.tar.gz"], d["accepted_original_linux.tar.gz"], rev)
    if json.loads(d["export_recovery.json"]) != dict(status=b.recovery.PASS, **identity):
        raise ValueError("export recovery receipt identity")
    if json.loads(d["accepted_inputs.json"]) != dict(
            export_sha256=b.EXPORT_SHA, route_sha256=b.ex.ROUTE_SHA, linux_sha256=b.LINUX_SHA,
            xsa_sha256=b.XSA_SHA, bitstream_sha256=b.BIT_SHA):
        raise ValueError("accepted input identity")
    for n in ("Image", "linux_Image_padded.bin", "application_disabled.dtb", "initramfs.cpio",
              "bl33.bin", "bl33.elf", "workload.json"):
        if d[n] != ld[n]:
            raise ValueError("accepted Linux payload mismatch " + n)
    if (d["m08_option_b_workload.h"] != ld[b.HEADER] or
            any(d[n] != exported[n] for n in ("nbo1_option_b.bit", "nbo1_option_b.xsa"))):
        raise ValueError("original workload/export mismatch")
    verify_workload(d)
    if any(d["xsa_ps/" + n] != v for n, v in init.items()):
        raise ValueError("archived PS init")
    a.verify_init(d, init)
    names = {n:q.sha(v) for n,v in d.items() if n.startswith("vitis_workspace/") and
             Path(n).name in ("psu_init.c", "psu_init.h")}
    if json.loads(d["bsp_init_review.json"]) != names or json.loads(d["ps_init_review.json"]) != dict(
            hwh_sha256=b.HWH_SHA, ps_init_sha256={k:q.sha(v) for k,v in init.items()},
            uart_hz=rates[0], pclk_hz=rates[1]):
        raise ValueError("PS init receipt mismatch")
    if not b.a.baseline_success(d["vitis_stdout.txt"].decode()) or not d["vitis_stdout.txt"].endswith(b"exit=0\n"):
        raise ValueError("baseline compile/link evidence")
    elf = q.exact(d["baseline_fsbl.elf"], ELF_SHA, "scaled baseline FSBL", 420888)
    copies = [v for n,v in d.items() if n.startswith("vitis_workspace/") and Path(n).name == "fsbl.elf"]
    if len(copies) != 2 or any(v != elf for v in copies):
        raise ValueError("baseline FSBL copies")
    addr, words = harden.config_bytes(elf)
    if addr != BASE_CONFIG_ADDRESS or words != d["baseline_config.words"] or q.sha(words) != CONFIG_SHA:
        raise ValueError("linked PM config mismatch")
    q.exact(d["application_console_disabled.dtb"], DT_SHA, "scaled disabled console DT", 46314)
    b.linux.validate_dt(d["application_console_disabled.dtb"])
    pm = q.records(q.exact(d["accepted_pmu_original.tar.gz"], prior.PMU_ARCHIVE, "accepted PMU original"))
    if pm["reviewed_config.words"] != words or pm["test3_pmufw.elf"] != d["accepted_test3_pmufw.elf"]:
        raise ValueError("nested protected PMU config/ELF differs")
    q.exact(d["accepted_test3_pmufw.elf"], prior.PMU_SHA, "protected PMU ELF")
    xpar = d[PREFIX + "zynqmp_fsbl_bsp/include/xparameters.h"].decode()
    for line in ("#define XPAR_IPI0_BASEADDR 0xff300000", "#define XPAR_IPI0_IPI_BITMASK 0x1",
                 "#define XPAR_IPI0_IPI_BUF_INDEX 0x2", "#define XPAR_IPI0_3_IPI_BITMASK 0x10000",
                 "#define XPAR_IPI0_3_IPI_BUF_INDEX 0x7"):
        if xpar.splitlines().count(line) != 1:
            raise ValueError("APU IPI BSP configuration")
    return d, rates, words


def build(base, out, archive, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "board_access": False,
              "boot_authorized": False, "arm_authorized": False, "baseline_recovered": False,
              "workspace_modified": False, "protected_fsbl_built": False, "pmu_rebuilt": False,
              "binding_created": False, "bl31_built": False, "physical_authorized": False,
              "owner_enabled": False, "dt_enabled": False}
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
        for tool in ("vitis", "fdtput", cross + "readelf"):
            if not shutil.which(tool):
                raise ValueError("missing native tool " + tool)
        dt, mem, res = b.a.final_dt(d["application_disabled.dtb"], out/"replayed.dtb", d["initramfs.cpio"], rates)
        if dt != d["application_console_disabled.dtb"]:
            raise ValueError("offline DT byte replay mismatch")
        plan = b.a.layout(d["Image"], dt, d["initramfs.cpio"])
        used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
                "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
        b.a.validate_ranges(used, mem, res)
        plan["dma_reserved"] = list(b.linux.WINDOW)
        if json.loads(json.dumps({"plan":plan,"used":used,"memory":mem,"reserved":res})) != json.loads(d["boot_layout.json"]):
            raise ValueError("boot layout differs from original")
        q.write(receipt, "accepted_original_boot_inputs.tar.gz", raw)
        q.write(receipt, "export_recovery.json", d["export_recovery.json"])
        q.write(receipt, "baseline_fsbl.elf", d["baseline_fsbl.elf"])
        q.write(receipt, "baseline_config.words", words)
        for n in ("application_console_disabled.dtb", "boot_layout.json", "linux_Image_padded.bin",
                  "initramfs.cpio", "bl33.bin", "bl33.elf", "workload.json", "m08_option_b_workload.h"):
            q.write(receipt, n, d[n])
        verify_workload(d)
        result["baseline_recovered"] = True
        # Reuse the actual previously accepted protected PMU; no PMU build.
        pmu = prior.accepted_pmu(base, receipt)
        if (pmu["receipt/reviewed_config.words"] != words or
            d["accepted_pmu_original.tar.gz"]!=(receipt/"accepted_pmu_original.tar.gz").read_bytes() or
            d["accepted_test3_pmufw.elf"]!=(receipt/"accepted_test3_pmufw.elf").read_bytes()):
            raise ValueError("protected PMU configuration does not match new linked FSBL")
        fsbl = a.check_workspace(archive.parent, d)
        elf_path = fsbl/"build/fsbl.elf"
        changed = a.patch_sources(d)
        for n, data in changed.items():
            q.write(receipt, "before/" + n, d[PREFIX+n])
            q.write(receipt, "effective/" + n, data)
        headers = {Path(n).name:(q.ROOT/n).read_bytes() for n in HEADERS}
        for n, data in headers.items():
            q.write(receipt, "effective/" + n, data)
        # All preflight checks before the only native workspace mutation.
        # Patch helper pins vendor source blobs; original receipt stays immutable.
        if archive.read_bytes() != raw:
            raise ValueError("baseline archive changed during preflight")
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
        # Defer NBO1 package binding and owner enablement until protected FSBL review.
        if archive.read_bytes() != raw:
            raise ValueError("baseline archive changed during build")
        result.update(status=PASS, pmu_config_compatible=True,
                      protected_config_sha256=q.sha(linked), physical_authorized=False)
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
    if (a.out.is_symlink() or a.baseline.is_symlink() or out.parent != base or not out.name.startswith("m08_option_b_track_b_protected_fsbl_")
            or not out.is_dir() or any(out.iterdir()) or archive.parent.parent != base
            or archive.name != "original_option_b_track_b_boot_inputs.tar.gz" or not archive.is_file()):
        p.error("fresh M08 output and original baseline archive required")
    return build(base, out, archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
