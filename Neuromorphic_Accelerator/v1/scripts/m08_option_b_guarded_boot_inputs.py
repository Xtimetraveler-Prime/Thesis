#!/usr/bin/env python3
"""Bind accepted guarded NBO1 Track A export/Linux to offline boot inputs and a fresh baseline BSP.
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

import m08_option_b_guarded_export as ex
import m08_option_b_native_route as route
import m08_option_b_stage_guarded_linux as stage
import m08_application_protected_fsbl as protected
import m08_m085_test3_tfa_native as pmu
import m08_option_b_build_guarded_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_firmware_patch import config_bytes
from m08_m085_boot_integration_review import layout, validate_ranges
from m08_m085_protected_dtb_review import parse
from m08_m085_native_boot_review import collect
from m08_m085_static_linux_review import run

EXPORT_SHA = "217404582f207ec3093cc5dc0966d9e6b122db0bbdd3dbafce3c62c4399d77e8"
EXPORT_REV = "0ce1d9a04fa0fad0797d0699d631b932caca9aa9"
BIT_SHA = "5ca6474a4fc5abec6cbc9c578e27a308cbe52723da33ba8df942d4890decc8da"
XSA_SHA = "bd35a5aba2e07c1b0dab9f86e294d7b618107b61b3ac7acad1c6390249c60c7f"
HWH_SHA = "3b389917d780c104396d1b95b634e0c7daaf62ba0f06c6bd993285ab0829518a"
PS_INIT = {
    "psu_init.c": "81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a",
    "psu_init.h": "f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281",
    "psu_init.tcl": "71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd",
}
HWH = "nbo1_option_b_route.hwh"
VITIS = "scripts/m08_m085_vitis_boot_review.py"
SELF = "scripts/m08_option_b_guarded_boot_inputs.py"
TEST = "tests/test_m08_option_b_guarded_boot_inputs.py"
INPUTS = tuple(dict.fromkeys((*ex.INPUTS, *stage.INPUTS, SELF, TEST, VITIS,
    "scripts/m08_option_b_build_guarded_linux.py", "scripts/m08_application_protected_fsbl.py",
    "scripts/m08_m085_test3_tfa_native.py", "scripts/m08_m085_boot_firmware_resume.py",
    "scripts/m08_application_build_linux.py", "scripts/m08_m085_boot_firmware_patch.py",
    "scripts/m08_m085_protected_dtb_review.py", "scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_native_boot_review.py", "scripts/m08_m085_static_linux_review.py")))
UART = "/axi/serial@ff010000"
FAN = "/pwm-fan"
CLOCKS = ("/nbo1-uart-clock", "/nbo1-pclk")
REMOVE = ("power-domains", "resets", "assigned-clocks", "assigned-clock-rates", "assigned-clock-parents")
PASS = "M08_OPTION_B_GUARDED_BOOT_INPUTS_BASELINE_REVIEW_ONLY"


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


def check_export_reports(d):
    review = ex.review_reports({name: d["export_" + name.removeprefix("route_")]
                                if name != "route_status.rpt" else d["export_route_status.rpt"]
                                for name in ("route_status.rpt", "route_drc.rpt",
                                             "route_methodology.rpt", "route_timing.rpt")})
    summary = r"^\s*0\.973\s+0\.000\s+0\s+38720\s+0\.011\s+0\.000\s+0\s+38720\s+3\.500\s+0\.000\s+0\s+11786\s*$"
    if len(re.findall(summary, d["export_timing.rpt"].decode("ascii"), re.M)) != 1:
        raise ValueError("reopened timing endpoint counts")
    if d["export_checks.txt"].decode().splitlines() != [
            "max=0.973", "min=0.011", "fan=GND_OBUF_A12", "physical_release=NO"]:
        raise ValueError("export native checks")
    return review


def verify_export(raw, linux_raw, rev):
    q.exact(raw, EXPORT_SHA, "accepted guarded NBO1 export", 2742322)
    d = q.records(raw)
    if len(d) != 76 or d["owner_revision.txt"].decode().strip() != EXPORT_REV:
        raise ValueError("export revision/ledger")
    ex.verify_sources(d, ex.INPUTS, EXPORT_REV, rev)
    rd, ld, review = ex.verify_receipts(d["accepted_original_route.tar.gz"], linux_raw, rev)
    if d["accepted_linux_result.json"] != ld["result.json"] or json.loads(d["route_review.json"]) != review:
        raise ValueError("nested receipt identity")
    r = json.loads(d["result.json"])
    if (r.get("status") != ex.PASS or "error" in r or
            any(r.get(k) is not False for k in ("physical_release", "physical_authorized",
                "boot_authorized", "arm_authorized", "board_access", "reroute")) or
            (r["route_sha256"], r["linux_sha256"], r["checkpoint_sha256"]) !=
            (ex.ROUTE_SHA, ex.LINUX_SHA, ex.DCP_SHA)):
        raise ValueError("export provenance/scope")
    bit = q.exact(d["nbo1_option_b.bit"], BIT_SHA, "Option B bit", 7797839)
    xsa = q.exact(d["nbo1_option_b.xsa"], XSA_SHA, "Option B XSA", 1545035)
    header = ex.parse_bit(bit)
    if (header["design"].split(";")[0] != ex.TOP or
            header["payload_sha256"] != "b656906a36d869dacd9000a91433250ef235f0344790e3fddc7b88053fd95876" or
            r["bitstream"] != dict(bytes=len(bit), sha256=BIT_SHA, header=header)):
        raise ValueError("bit header receipt mismatch")
    with zipfile.ZipFile(io.BytesIO(xsa)) as z:
        if z.testzip() is not None or z.read("nbo1_option_b.bit") != bit:
            raise ValueError("XSA embedded bit mismatch")
        if z.read(HWH) not in [b for n, b in rd.items() if n.startswith("project/") and n.endswith(".hwh")]:
            raise ValueError("XSA differs from accepted route HWH")
    init, rates = hardware(xsa)
    for name, data in init.items():
        if data not in [b for n, b in rd.items() if n.startswith("project/") and Path(n).name == name]:
            raise ValueError("PS init differs from accepted route: " + name)
    if r["xsa"] != dict(bytes=len(xsa), sha256=XSA_SHA, embedded_bit="nbo1_option_b.bit",
                       hwh=HWH, hwh_sha256=HWH_SHA, ps_init_sha256=PS_INIT):
        raise ValueError("XSA receipt mismatch")
    log = d["vivado_stdout.txt"].decode(errors="replace")
    if (log.splitlines().count("M08_OPTION_B_GUARDED_EXACT_EXPORT_COMPLETE") != 1 or
            not log.endswith("exit=0\n") or "Bitgen Completed Successfully." not in log or
            "Successfully created Hardware Platform:" not in log):
        raise ValueError("native export completion absent")
    check_export_reports(d)
    return d, ld, init, rates


def final_dt(original, path, initrd, rates):
    """Exact console-only semantic delta; keep the static owner disabled."""
    memory, reserved = linux.validate_dt(original)
    nodes, reservations, cpu = parse(original)
    if (nodes["/aliases"].get("serial1") != UART.encode() + b"\0" or
            nodes[FAN].get("compatible") != b"pwm-fan\0" or
            any(n in nodes for n in CLOCKS)):
        raise ValueError("original console/fan identity")
    if rates != (99999001, 99999001) or not initrd or len(initrd) > 0x1e00000:
        raise ValueError("console rate/initrd extent")
    phandles = set()
    for props in nodes.values():
        for key in ("phandle", "linux,phandle"):
            if key in props:
                v = props[key]
                if len(v) != 4:
                    raise ValueError("invalid phandle")
                phandles.add(int.from_bytes(v, "big"))
    next_ph = max(phandles, default=0) + 1
    if next_ph > 0xfffffffc:
        raise ValueError("phandle exhaustion")
    path.write_bytes(original)

    def put(node, key, value, typ="s"):
        values = value if isinstance(value, list) else [value]
        subprocess.run(["fdtput", "-t", typ, str(path), node, key, *values], check=True)
        nodes[node][key] = (b"".join(struct.pack(">I", int(v, 16)) for v in values)
                            if typ == "x" else b"\0".join(v.encode() for v in values) + b"\0")

    for i, (node, rate) in enumerate(zip(CLOCKS, rates)):
        subprocess.run(["fdtput", "-c", str(path), node], check=True)
        nodes[node] = {}
        put(node, "compatible", "fixed-clock")
        put(node, "#clock-cells", "0", "x")
        put(node, "clock-frequency", format(rate, "x"), "x")
        put(node, "phandle", format(next_ph + i, "x"), "x")
    for prop in REMOVE:
        if prop in nodes[UART]:
            subprocess.run(["fdtput", "-d", str(path), UART, prop], check=True)
            del nodes[UART][prop]
    put(UART, "clocks", [format(next_ph, "x"), format(next_ph + 1, "x")], "x")
    put(UART, "clock-names", ["uart_clk", "pclk"])
    put(UART, "status", "okay")
    put(FAN, "status", "disabled")
    put("/chosen", "bootargs", "console=ttyPS1,115200n8 earlycon rdinit=/init maxcpus=1")
    put("/chosen", "stdout-path", "serial1:115200n8")
    put("/chosen", "linux,initrd-start", ["0", "6200000"], "x")
    put("/chosen", "linux,initrd-end", ["0", format(0x06200000 + len(initrd), "x")], "x")
    raw = path.read_bytes()
    if parse(raw) != (nodes, reservations, cpu):
        raise ValueError("unexpected final DT semantic delta")
    if linux.validate_dt(raw) != (memory, reserved):
        raise ValueError("disabled owner or reservation changed")
    return raw, memory, reserved


def baseline_success(log):
    return ("Vitis v2025.2" in log and log.splitlines().count("M085_VITIS_BASELINE_BUILD_RETURNED") == 1
            and bool(re.search(r"(?:-o\s+fsbl\.elf|Linking C executable fsbl\.elf)", log))
            and not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:)|\berror:", log))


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



def build(base, out, export_archive, linux_archive, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "physical_authorized": False,
              "owner_enabled": False, "dt_enabled": False, "bl31_built": False, "boot_authorized": False,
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
        raw, lr = (p.read_bytes() for p in (export_archive, linux_archive))
        d, ld, init, rates = verify_export(raw, lr, rev)
        q.write(receipt, "accepted_original_export.tar.gz", raw)
        q.write(receipt, "accepted_guarded_linux.tar.gz", lr)
        q.put_json(receipt, "ps_init_review.json", dict(hwh_sha256=HWH_SHA,
            ps_init_sha256={k:q.sha(v) for k,v in init.items()}, uart_hz=rates[0], pclk_hz=rates[1]))
        q.put_json(receipt, "accepted_inputs.json", {"export_sha256": EXPORT_SHA, "route_sha256": ex.ROUTE_SHA,
                    "linux_sha256": ex.LINUX_SHA, "xsa_sha256": XSA_SHA, "bitstream_sha256": BIT_SHA,
                    "abi": stage.ABI, "frame_bytes": stage.FRAME_BYTES, "capture_bytes": stage.CAPTURE_BYTES})
        for n, data in init.items():
            q.write(receipt, "xsa_ps/" + n, data)
        q.write(receipt, "nbo1_option_b.bit", d["nbo1_option_b.bit"])
        q.write(receipt, "nbo1_option_b.xsa", d["nbo1_option_b.xsa"])
        for name in ("Image", "linux_Image_padded.bin", "initramfs.cpio", "bl33.bin", "bl33.elf",
                     "application_disabled.dtb", "workload.json"):
            q.write(receipt, name, ld[name])
        q.write(receipt, "m08_option_b_workload.h",
                ld["effective/drivers/misc/nbo1_option_b/m08_option_b_workload.h"])
        for tool in ("fdtput", "dtc", "vitis", cross + "readelf"):
            if not shutil.which(tool):
                raise ValueError("missing native tool: " + tool)
        dt, memory, reserved = final_dt(ld["application_disabled.dtb"], receipt / "application_console_disabled.dtb",
                                         ld["initramfs.cpio"], rates)
        plan = layout(ld["Image"], dt, ld["initramfs.cpio"])
        if (plan["kernel_entry"] != 0x02000000 or plan["image_size"] != 6356992 or
                plan["image_size"] != len(ld["linux_Image_padded.bin"]) or
                tuple(plan["initrd"]) != (0x06200000, 0x06200000 + 3340) or len(ld["bl33.bin"]) > 4096):
            raise ValueError("kernel runtime identity")
        used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
                "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
        validate_ranges(used, memory, reserved)
        plan["dma_reserved"] = list(linux.WINDOW)
        q.put_json(receipt, "boot_layout.json", {"plan": plan, "used": used, "memory": memory, "reserved": reserved})
        run(["dtc", "-I", "dtb", "-O", "dts", "-o", receipt/"application_console_disabled.dts",
             receipt/"application_console_disabled.dtb"], out, receipt/"dt_decompile.txt")
        result.update(dt_candidate_created=True, dt_sha256=q.sha(dt))
        # Reuse the accepted protected PMU, not a newly built replacement.
        old = pmu.accepted_pmu(base, receipt)
        prior_words = old["receipt/reviewed_config.words"]
        # Existing Vitis baseline script uses this fixed filename. Fresh workspace only.
        q.write(out, "native_review.xsa", d["nbo1_option_b.xsa"])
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
        result["baseline_fsbl_linked"] = True
        q.put_json(receipt, "bsp_init_review.json", verify_bsp_init(workspace, init))
        config_sha = pm_config_matches(words, prior_words)
        if q.sha((out/"native_review.xsa").read_bytes()) != XSA_SHA:
            raise ValueError("Vitis input XSA changed")
        result.update(status=PASS, baseline_fsbl_built=True, baseline_fsbl_sha256=q.sha(elf),
                      pm_config_sha256=config_sha, pm_config_address=address,
                      pmu_config_compatible=True, pmu_rebuilt=False, pmu_sha256=pmu.PMU_SHA)
    except (Exception, KeyboardInterrupt) as err:
        result["error"] = str(err) or type(err).__name__
    finally:
        collect(out, receipt, "vitis_workspace", lambda p: "qemu" not in p.parts and
                (p.suffix in (".elf", ".map", ".log") or p.name in
                 ("psu_init.c", "psu_init.h", "pm_cfg_obj.c", "xparameters.h", "CMakeCache.txt",
                  "compile_commands.json", "xfsbl_handoff.c", "xfsbl_misc_drivers.c")))
        q.put_json(receipt, "result.json", result)
        q.seal(out, "original_option_b_guarded_boot_inputs.tar.gz")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == PASS else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "export-archive", "linux-archive"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--cross", default="aarch64-linux-gnu-")
    a = p.parse_args()
    out = a.out.resolve(strict=True)
    base = (Path.home()/"Thesis_Evidence/M08").resolve()
    if a.out.is_symlink() or not out.is_dir() or out.parent != base or not out.name.startswith("m08_option_b_guarded_boot_inputs_") or any(out.iterdir()):
        p.error("fresh separate M08 evidence directory required")
    for path, name in ((a.export_archive, ex.ARCHIVE), (a.linux_archive, "original_option_b_guarded_linux_build.tar.gz")):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent != base or path.name != name:
            p.error("existing original M08 archive required: " + name)
    return build(base, out, a.export_archive, a.linux_archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
