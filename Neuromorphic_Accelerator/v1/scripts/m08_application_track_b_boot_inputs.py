#!/usr/bin/env python3
"""Bind accepted NPS1 export/Linux to offline boot inputs and a fresh baseline BSP.
No Vivado, old workspace mutation, boot image, target connection or physical release.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import m08_application_track_b_native_export as ex
import m08_application_boot_inputs as prior
import m08_application_protected_fsbl as protected
import m08_m085_test3_tfa_native as pmu
import m08_application_track_b_native_route as route
import m08_application_build_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_firmware_patch import config_bytes
from m08_m085_boot_integration_review import layout, validate_ranges
from m08_m085_protected_dtb_review import parse
from m08_m085_native_boot_review import collect
from m08_m085_static_linux_review import run

EXPORT_SHA = "f9fe42ba95d9304abf4d0a0a232ccb13a6e1e85d214aaa89be5835ff8e064ebd"
EXPORT_REVS = ("5dad699a32e8e3d77df623cce932548b449df754", "35dc80c749478b1b42f6257ff69283c20a554fce")
BIT_SHA = "dfc4aaffa77a52888208ed2d7d45e463217dc23498f9e363559365466d7faa61"
XSA_SHA = "a0ef2209e1a63a2b5b37f2b14f652d046568ae05be7681e791dd610f5a924624"
HWH_SHA = "c142dcb9bebd92c05d58b003c1cc2f681f258333ba7c7666030033528a22957c"
PS_INIT = {
    "psu_init.c": "81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a",
    "psu_init.h": "f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281",
    "psu_init.tcl": "71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd",
}
HWH = "nps1_application_route.hwh"
VITIS = "scripts/m08_m085_vitis_boot_review.py"
SELF = "scripts/m08_application_track_b_boot_inputs.py"
TEST = "tests/test_m08_application_track_b_boot_inputs.py"
INPUTS = tuple(dict.fromkeys((*ex.INPUTS, SELF, TEST, VITIS,
    "scripts/m08_application_boot_inputs.py", "scripts/m08_application_protected_fsbl.py",
    "scripts/m08_m085_test3_tfa_native.py", "scripts/m08_m085_boot_firmware_resume.py",
    "scripts/m08_application_build_linux.py", "scripts/m08_m085_boot_firmware_patch.py",
    "scripts/m08_m085_protected_dtb_review.py", "scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_native_boot_review.py", "scripts/m08_m085_static_linux_review.py")))
UART = "/axi/serial@ff010000"
FAN = "/pwm-fan"
CLOCKS = ("/nps1-uart-clock", "/nps1-pclk")
REMOVE = ("power-domains", "resets", "assigned-clocks", "assigned-clock-rates", "assigned-clock-parents")
PASS = "M08_TRACK_B_BOOT_INPUTS_BASELINE_REVIEW_ONLY"
ARCHIVE = "original_application_track_b_boot_inputs.tar.gz"


def hardware(raw):
    """Exact XSA members, PS initialization and realized PS clock metadata."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        hwh = q.exact(z.read(HWH), HWH_SHA, "application HWH")
        init = {name: q.exact(z.read(name), digest, name) for name, digest in PS_INIT.items()}
    root = ET.fromstring(hwh)
    modules = [m for m in root.iter("MODULE") if m.get("INSTANCE") == "ps"]
    if len(modules) != 1 or modules[0].get("MODTYPE") != "zynq_ultra_ps_e":
        raise ValueError("unique PS required")
    params = {p.get("NAME"): p.get("VALUE") for p in modules[0].findall("./PARAMETERS/PARAMETER")}
    expected = {"PSU__UART1__PERIPHERAL__ENABLE": "1", "PSU__UART1__PERIPHERAL__IO": "MIO 36 .. 37",
                "PSU__PMU__GPO3__ENABLE": "1", "PSU__PMU__GPO4__ENABLE": "0",
                "PSU__PMU__GPO5__ENABLE": "0", "PSU__USE__M_AXI_GP0": "1",
                "PSU__USE__S_AXI_GP2": "1", "C_MAXIGP0_DATA_WIDTH": "128", "C_SAXIGP2_DATA_WIDTH": "128",
                "PSU__CRL_APB__UART1_REF_CTRL__ACT_FREQMHZ": "99.999001",
                "PSU__CRL_APB__LPD_LSBUS_CTRL__ACT_FREQMHZ": "99.999001",
                "PSU__CRL_APB__PL0_REF_CTRL__ACT_FREQMHZ": "99.999001"}
    if any(params.get(k) != v for k, v in expected.items()):
        raise ValueError("PS console/AXI/clock identity")
    return init, (99999001, 99999001)


def verify_export(raw, route_raw, linux_raw, rev):
    q.exact(raw, EXPORT_SHA, "exact successful Track B export")
    d = q.records(raw)
    export_rev = d["owner_revision.txt"].decode().strip()
    if export_rev not in EXPORT_REVS:
        raise ValueError("export revision")
    if set(route.subset(d,"inputs/")) != set(ex.INPUTS):
        raise ValueError("export source set")
    for n in ex.INPUTS:
        v=d["inputs/"+n]
        if v!=q.git_bytes(export_rev,n) or v!=q.git_bytes(rev,n) or v!=(route.ROOT/n).read_bytes():
            raise ValueError("export source identity "+n)
    if d["accepted_original_track_b_native_route.tar.gz"]!=route_raw:
        raise ValueError("nested original route mismatch")
    rd,review=ex.verify_receipts(route_raw,linux_raw,rev)
    route.exact_json(json.loads(d["route_review.json"]),review,"route review")
    for name in ("route_utilization.rpt","route_timing.rpt","route_drc.rpt",
                 "route_methodology.rpt","route_cdc.rpt","route_status.rpt"):
        if d[name]!=rd[name]:
            raise ValueError("export report provenance "+name)
    r=json.loads(d["result.json"])
    if (r.get("status")!=ex.PASS or "error" in r or
        any(r.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized","board_access","reroute")) or
        (r["route_sha256"],r["linux_sha256"],r["checkpoint_sha256"])!=(ex.ROUTE_SHA,route.LINUX_SHA,ex.DCP_SHA)):
        raise ValueError("export provenance/scope")
    if r["local_xpr_sha256"]!="0a693e80180ec97dc6a0abacc256872c2a7f2c8c2a3b52b51513f0ce44cb5d45":
        raise ValueError("export copied XPR")
    bit=q.exact(d["nps1_application.bit"],BIT_SHA,"scaled bit",7797842)
    xsa=q.exact(d["nps1_application.xsa"],XSA_SHA,"scaled XSA",1606483)
    header=ex.parse_bit(bit)
    if (header["payload_sha256"]!="4fbe0e5f3d794c2825f7adf91a9a32bb28ed22a0510c06957f1bf2d36a94ce78" or
        header["device"]!="xck26-sfvc784-2LV-c" or header["design"].split(";")[0]!=ex.TOP):
        raise ValueError("scaled bit header")
    route.exact_json(r["bitstream"],dict(bytes=len(bit),sha256=BIT_SHA,header=header),"bit receipt")
    with zipfile.ZipFile(io.BytesIO(xsa)) as z:
        if z.testzip() is not None or z.read("nps1_application.bit")!=bit:
            raise ValueError("embedded bit mismatch")
        hwh=q.exact(z.read(HWH),HWH_SHA,"scaled HWH")
        if hwh not in [v for n,v in rd.items() if n.startswith("project/") and n.endswith(".hwh")]:
            raise ValueError("route HWH mismatch")
    # Require exact previously protected PS initialization, not just same rates.
    init,rates=hardware(xsa)
    for name,data in init.items():
        if data not in [v for n,v in rd.items() if n.startswith("project/") and Path(n).name==name]:
            raise ValueError("PS init differs from scaled route "+name)
    route.exact_json(r["xsa"],dict(bytes=len(xsa),sha256=XSA_SHA,embedded_bit="nps1_application.bit",
        hwh=HWH,hwh_sha256=HWH_SHA),"XSA receipt")
    if d["export_checks.txt"].decode().splitlines()!=["max=0.373","min=0.016","fan=GND_OBUF_A12","physical_release=NO"]:
        raise ValueError("export native checks")
    log=d["vivado_stdout.txt"].decode(errors="replace")
    if (log.splitlines().count("M08_TRACK_B_EXACT_EXPORT_COMPLETE")!=1 or
        not log.endswith("exit=0\n") or "Bitgen Completed Successfully." not in log or
        "Successfully created Hardware Platform:" not in log):
        raise ValueError("native export completion")
    return d,init,rates


def verify_bsp_init(workspace,init):
    """Known Vitis wrapper only at exact FSBL-local header, not normalization."""
    found={}
    for name in ("psu_init.c","psu_init.h"):
        paths=[p for p in workspace.rglob(name) if "qemu" not in p.parts and p.is_file()]
        if len(paths)!=6:
            raise ValueError("unexpected generated PS init set "+name)
        for path in paths:
            rel="vitis_workspace/"+path.relative_to(workspace).as_posix()
            if path.is_symlink():
                raise ValueError("symlink PS init "+rel)
            expected=init[name]
            if rel==protected.PREFIX+"psu_init.h":
                expected=protected.WRAPPED+expected
                q.exact(expected,protected.HEADER_SHA,"known FSBL header wrapper")
            if path.read_bytes()!=expected:
                raise ValueError("generated BSP PS init differs "+rel)
            found[rel]=q.sha(expected)
        if protected.PREFIX+name not in found:
            raise ValueError("FSBL-local PS init absent")
    return found


def pm_config_matches(words,prior_words):
    if not words or words!=prior_words:
        raise ValueError("linked PM configuration differs from accepted protected PMU")
    return q.sha(words)


final_dt = prior.final_dt
baseline_success = prior.baseline_success


def build(base, out, export_archive, route_archive, linux_archive, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "boot_authorized": False,
              "arm_authorized": False, "board_access": False, "baseline_fsbl_built": False,
              "protected_firmware_built": False, "dt_candidate_created": False}
    try:
        rev = q.current_revision()
        q.write(receipt, "owner_revision.txt", (rev + "\n").encode())
        for name in INPUTS:
            data = (route.ROOT / name).read_bytes()
            if data != q.git_bytes(rev, name):
                raise ValueError("uncommitted input " + name)
            q.write(receipt, "inputs/" + name, data)
        raw, rr, lr = (p.read_bytes() for p in (export_archive, route_archive, linux_archive))
        d, init, rates = verify_export(raw, rr, lr, rev)
        ld = q.records(lr)
        q.write(receipt,"accepted_original_track_b_native_export.tar.gz",raw)
        q.put_json(receipt,"ps_init_review.json",dict(hwh_sha256=HWH_SHA,ps_init_sha256={k:q.sha(v) for k,v in init.items()},
            prior_ps_init_identical=True,uart_hz=rates[0],pclk_hz=rates[1],physical_authorized=False))
        q.put_json(receipt, "accepted_inputs.json", {"export_sha256": EXPORT_SHA, "route_sha256": ex.ROUTE_SHA,
                    "linux_sha256": route.LINUX_SHA, "xsa_sha256": XSA_SHA, "bitstream_sha256": BIT_SHA})
        for n, data in init.items():
            q.write(receipt, "xsa_ps/" + n, data)
        q.write(receipt, "nps1_application.bit", d["nps1_application.bit"])
        q.write(receipt, "nps1_application.xsa", d["nps1_application.xsa"])
        for name in ("Image", "linux_Image_padded.bin", "initramfs.cpio", "bl33.bin", "bl33.elf",
                     "application_disabled.dtb", "workload.json"):
            q.write(receipt, name, ld[name])
        q.write(receipt, "m08_application_workload.h",
                ld["effective/drivers/misc/nps1_application/m08_application_workload.h"])
        for tool in ("fdtput", "dtc", "vitis", cross + "readelf"):
            if not shutil.which(tool):
                raise ValueError("missing native tool: " + tool)
        dt, memory, reserved = final_dt(ld["application_disabled.dtb"], receipt / "application_candidate.dtb",
                                         ld["initramfs.cpio"], rates)
        plan = layout(ld["Image"], dt, ld["initramfs.cpio"])
        if plan["kernel_entry"] != 0x02000000 or plan["image_size"] != len(ld["linux_Image_padded.bin"]):
            raise ValueError("kernel runtime identity")
        used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
                "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
        validate_ranges(used, memory, reserved)
        plan["dma_reserved"] = list(linux.WINDOW)
        q.put_json(receipt, "boot_layout.json", {"plan": plan, "used": used, "memory": memory, "reserved": reserved})
        run(["dtc", "-I", "dtb", "-O", "dts", "-o", receipt/"application_candidate.dts",
             receipt/"application_candidate.dtb"], out, receipt/"dt_decompile.txt")
        result.update(dt_candidate_created=True, dt_sha256=q.sha(dt))
        # Reuse the original accepted PMU bytes and audit its linked config; no PMU compile.
        old=pmu.accepted_pmu(base,receipt)
        prior_words=old["receipt/reviewed_config.words"]
        # Existing Vitis baseline script uses this fixed filename. Fresh workspace only.
        q.write(out, "native_review.xsa", d["nps1_application.xsa"])
        run(["vitis", "-s", receipt/"inputs"/VITIS], out, receipt/"vitis_stdout.txt",
            dict(os.environ, M085_NATIVE_REVIEW_OUT=str(out)))
        log = (receipt/"vitis_stdout.txt").read_text(errors="replace")
        if not baseline_success(log):
            raise ValueError("native FSBL link not established")
        workspace = out/"vitis_workspace"
        fsbl = workspace/"m085_review_platform/zynqmp_fsbl/build/fsbl.elf"
        if not fsbl.is_file() or fsbl.is_symlink():
            raise ValueError("fresh FSBL executable absent")
        elf = fsbl.read_bytes()
        address, words = config_bytes(elf)
        q.write(receipt, "baseline_fsbl.elf", elf)
        q.write(receipt, "baseline_config.words", words)
        run([cross+"readelf", "-h", "-lW", "-sW", receipt/"baseline_fsbl.elf"],
            out, receipt/"baseline_fsbl.readelf")
        # Check the known Vitis wrapper and the actual new linked PM config.
        result["baseline_fsbl_linked"]=True
        q.put_json(receipt,"bsp_init_review.json",verify_bsp_init(workspace,init))
        config_sha=pm_config_matches(words,prior_words)
        if q.sha((out/"native_review.xsa").read_bytes()) != XSA_SHA:
            raise ValueError("Vitis input XSA changed")
        result.update(status=PASS, baseline_fsbl_built=True, baseline_fsbl_sha256=q.sha(elf),
                      pm_config_sha256=config_sha, pm_config_address=address, pmu_config_compatible=True,
                      pmu_rebuilt=False, pmu_sha256=pmu.PMU_SHA, physical_authorized=False)
    except (Exception, KeyboardInterrupt) as err:
        result["error"] = str(err) or type(err).__name__
    finally:
        collect(out, receipt, "vitis_workspace", lambda p: "qemu" not in p.parts and
                (p.suffix in (".elf", ".map", ".log") or p.name in
                 ("psu_init.c", "psu_init.h", "pm_cfg_obj.c", "xparameters.h", "CMakeCache.txt",
                  "compile_commands.json", "xfsbl_handoff.c", "xfsbl_misc_drivers.c")))
        q.put_json(receipt, "result.json", result)
        q.seal(out, ARCHIVE)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == PASS else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "export-archive", "route-archive", "linux-archive"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--cross", default="aarch64-linux-gnu-")
    a = p.parse_args()
    out = a.out.resolve(strict=True)
    base = (Path.home()/"Thesis_Evidence/M08").resolve()
    if a.out.is_symlink() or not out.is_dir() or out.parent != base or not out.name.startswith("m08_track_b_boot_inputs_") or any(out.iterdir()):
        p.error("fresh separate M08 evidence directory required")
    for path,name in ((a.export_archive,ex.ARCHIVE),(a.route_archive,route.ARCHIVE),(a.linux_archive,route.l.ARCHIVE)):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent!=base or path.name!=name:
            p.error("existing original M08 archive required: "+name)
    return build(base, out, a.export_archive, a.route_archive, a.linux_archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
