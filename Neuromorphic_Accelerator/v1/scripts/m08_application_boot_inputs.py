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

import m08_application_native_export as ex
import m08_application_native_route as route
import m08_application_build_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_firmware_patch import config_bytes
from m08_m085_boot_integration_review import layout, validate_ranges
from m08_m085_protected_dtb_review import parse
from m08_m085_native_boot_review import collect
from m08_m085_static_linux_review import run

EXPORT_SHA = "8f1b34bc128fe0b79ff0373180fe390f1058d0fa3fc90acbab508b97671b602a"
EXPORT_REV = "e75423e0e896392cb978203f72eb38f45ae7ed79"
BIT_SHA = "239382e5213b6709fe6116fda4b8b574c6f3309ad261b91e38381b7b83fdfc34"
XSA_SHA = "51a93b6abaa83fb5c8b011aebb3fae76452a767a55e105dce20e5f918fb79632"
HWH_SHA = "b77f8d34e58fa3c9641cfe8b1b5b4d2367fbf05f37acee34d1c3be3533b273c8"
PS_INIT = {
    "psu_init.c": "81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a",
    "psu_init.h": "f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281",
    "psu_init.tcl": "71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd",
}
HWH = "nps1_application_route.hwh"
VITIS = "scripts/m08_m085_vitis_boot_review.py"
SELF = "scripts/m08_application_boot_inputs.py"
TEST = "tests/test_m08_application_boot_inputs.py"
INPUTS = tuple(dict.fromkeys((*ex.INPUTS, SELF, TEST, VITIS,
    "scripts/m08_application_build_linux.py", "scripts/m08_m085_boot_firmware_patch.py",
    "scripts/m08_m085_protected_dtb_review.py", "scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_native_boot_review.py", "scripts/m08_m085_static_linux_review.py")))
UART = "/axi/serial@ff010000"
FAN = "/pwm-fan"
CLOCKS = ("/nps1-uart-clock", "/nps1-pclk")
REMOVE = ("power-domains", "resets", "assigned-clocks", "assigned-clock-rates", "assigned-clock-parents")
PASS = "M08_NPS1_BOOT_INPUTS_BASELINE_REVIEW_ONLY"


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


def verify_export(raw, route_raw, linux_raw):
    q.exact(raw, EXPORT_SHA, "accepted NPS1 export", 1953965)
    rd = ex.verify_receipts(route_raw, linux_raw)
    d = q.records(raw)
    if len(d) != 19 or d["owner_revision.txt"].decode().strip() != EXPORT_REV:
        raise ValueError("export revision/ledger")
    if {n[7:] for n in d if n.startswith("inputs/")} != set(ex.INPUTS):
        raise ValueError("export source set")
    for n in ex.INPUTS:
        if d["inputs/" + n] != route.git_bytes(EXPORT_REV, n):
            raise ValueError("export source identity " + n)
    r = json.loads(d["result.json"])
    if (r.get("status") != "M08_NPS1_OFFLINE_EXPORT_REVIEW_ONLY" or
            any(r.get(k) is not False for k in ("physical_release", "boot_authorized", "arm_authorized",
                                                "board_access", "reroute")) or
            (r["route_sha256"], r["linux_sha256"], r["checkpoint_sha256"]) !=
            (ex.ROUTE_SHA, route.LINUX_SHA, ex.DCP_SHA)):
        raise ValueError("export provenance/scope")
    bit = q.exact(d["nps1_application.bit"], BIT_SHA, "application bit", 7797842)
    xsa = q.exact(d["nps1_application.xsa"], XSA_SHA, "application XSA", 1519982)
    if r["bitstream"] != {"bytes": len(bit), "sha256": BIT_SHA, "header": ex.parse_bit(bit)}:
        raise ValueError("bit header receipt mismatch")
    # Accepted XSA identity is pinned above; still compare embedded bytes and HWH to route.
    with zipfile.ZipFile(io.BytesIO(xsa)) as z:
        if z.testzip() is not None or z.read("nps1_application.bit") != bit:
            raise ValueError("XSA embedded bit mismatch")
        if z.read(HWH) not in [b for n, b in rd.items() if n.startswith("project/") and n.endswith(".hwh")]:
            raise ValueError("XSA differs from accepted route HWH")
    init, rates = hardware(xsa)
    for name, data in init.items():
        if data not in [b for n, b in rd.items() if n.startswith("project/") and Path(n).name == name]:
            raise ValueError("PS init differs from accepted route: " + name)
    if r["xsa"] != {"bytes": len(xsa), "sha256": XSA_SHA, "embedded_bit": "nps1_application.bit",
                    "hwh": HWH, "hwh_sha256": HWH_SHA}:
        raise ValueError("XSA receipt mismatch")
    log = d["vivado_stdout.txt"].decode(errors="replace")
    if (log.splitlines().count("M08_NPS1_EXACT_EXPORT_COMPLETE") != 1 or
            not log.endswith("exit=0\n") or "Bitgen Completed Successfully." not in log or
            "Successfully created Hardware Platform:" not in log):
        raise ValueError("native export completion absent")
    return d, init, rates


def final_dt(original, path, initrd, rates):
    """Exact semantic delta; enable only the static owner in an OFFLINE candidate."""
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
    put(linux.OWNER, "status", "okay")
    raw = path.read_bytes()
    if parse(raw) != (nodes, reservations, cpu):
        raise ValueError("unexpected final DT semantic delta")
    return raw, memory, reserved


def baseline_success(log):
    return ("Vitis v2025.2" in log and log.splitlines().count("M085_VITIS_BASELINE_BUILD_RETURNED") == 1
            and bool(re.search(r"(?:-o\s+fsbl\.elf|Linking C executable fsbl\.elf)", log))
            and not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:)|\berror:", log))


def build(out, export_archive, route_archive, linux_archive, cross):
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
            if data != route.git_bytes(rev, name):
                raise ValueError("uncommitted input " + name)
            q.write(receipt, "inputs/" + name, data)
        raw, rr, lr = (p.read_bytes() for p in (export_archive, route_archive, linux_archive))
        d, init, rates = verify_export(raw, rr, lr)
        ld = q.records(lr)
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
        # Check generated BSP PS init rather than assume old workspace compatibility.
        for name in ("psu_init.c", "psu_init.h"):
            candidates = [p for p in workspace.rglob(name) if "qemu" not in p.parts and p.is_file()]
            if not candidates or any(p.is_symlink() or p.read_bytes() != init[name] for p in candidates):
                raise ValueError("generated BSP PS init differs: " + name)
        if q.sha((out/"native_review.xsa").read_bytes()) != XSA_SHA:
            raise ValueError("Vitis input XSA changed")
        result.update(status=PASS, baseline_fsbl_built=True, baseline_fsbl_sha256=q.sha(elf),
                      pm_config_sha256=q.sha(words), pm_config_address=address)
    except (Exception, KeyboardInterrupt) as err:
        result["error"] = str(err) or type(err).__name__
    finally:
        collect(out, receipt, "vitis_workspace", lambda p: "qemu" not in p.parts and
                (p.suffix in (".elf", ".map", ".log") or p.name in
                 ("psu_init.c", "psu_init.h", "pm_cfg_obj.c", "xparameters.h", "CMakeCache.txt",
                  "compile_commands.json", "xfsbl_handoff.c", "xfsbl_misc_drivers.c")))
        q.put_json(receipt, "result.json", result)
        q.seal(out, "original_application_boot_inputs.tar.gz")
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
    if out.parent != base or not out.name.startswith("m08_application_boot_inputs_") or any(out.iterdir()):
        p.error("fresh separate M08 evidence directory required")
    return build(out, a.export_archive, a.route_archive, a.linux_archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
