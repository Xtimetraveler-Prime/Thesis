#!/usr/bin/env python3
"""Offline scaled boot inputs and baseline FSBL from exact accepted originals.
No Vivado, Linux rebuild, PMU rebuild, target connection or boot authority.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

import m08_option_b_track_a_boot_inputs as a
import m08_option_b_track_b_export_recovery as recovery
import m08_option_b_stage_native as stage
import m08_option_b_build_linux as linux
import m08_m085_qualified_physical_session as q

ex = recovery.e
route = ex.route
pmu = a.pmu
VITIS = a.VITIS
SELF = "scripts/m08_option_b_track_b_boot_inputs.py"
TEST = "tests/test_m08_option_b_track_b_boot_inputs.py"
INPUTS = tuple(dict.fromkeys((*a.INPUTS, *recovery.INPUTS, SELF, TEST)))
PASS = "M08_OPTION_B_TRACK_B_BOOT_INPUTS_BASELINE_REVIEW_ONLY"
ARCHIVE = "original_option_b_track_b_boot_inputs.tar.gz"
LINUX_SHA = "8eda2c1d16ec10325bc0735e0ba4db3e6a5e89ddf94cb901894a16ed99180a98"
LINUX_BYTES = 10257744
LINUX_REV = "23d014aaabd7d08e12b481b45ddf8d890a3dbdde"
EXPORT_SHA = recovery.ORIGINAL_SHA
BIT_SHA = recovery.BIT_SHA
XSA_SHA = recovery.XSA_SHA
HWH_SHA = recovery.HWH_SHA
HWH = a.HWH
PS_INIT = a.PS_INIT  # Independently checked exact identical PS init bytes.
WORKLOAD = dict(status="M08_OPTION_B_INPUT_PACKAGE_REVIEW_ONLY", hidden=1000,
                lanes=16, trace=1, first=0, frames=1,
                pool_sha256="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e",
                pixels_sha256="5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3",
                weight_sha256="de18977dcb438f0696a67868c8c183f36660af073bea125f10a945aa30019c90",
                weight_bytes=806656,
                image_sha256=["493adce11cdc6e4ce20482ab11be670a7c500d7452b594e97550401a066f44f8",
                              "84dfa16d63524c9e01116a3f49be0511f2245ac43afb7721f886f09353a23655"],
                header_sha256="3065f87a1803712d6040b05b21dbc7e29c293b3eaaa16685e8f4987cd7692bd4",
                reservation_bytes=1048576, physical_authorized=False, boot_package=False)
SYMBOLS = dict(capture=630308, trace_rows=630240, app_weight_image=806656, app_pixels=784)
PAYLOADS = {
    "Image": (6156296, "079dbb315a5a9687701afc666e24493089bd725850cfba41cc8ece4c02cb63a1"),
    "linux_Image_padded.bin": (7929856, "72afe80529333dcf7120fcc2713aa8fd537269e9d595d118fb386ad24b1d550e"),
    "application_disabled.dtb": (46070, "1251c916246316bd22efed92fe0d00494f41db4db1292d702dfc44662aedaaf1"),
    "initramfs.cpio": (3356, "91677cc00489aa27216b2fe834c60d21d3db3dd44b02454a68deaa19ec59eddc"),
    "init.elf": (2760, "1f1d42391a5c87e60326f453fad441d72b13c84c577ea923a8271fef96846448"),
    "bl33.bin": (152, "e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb"),
    "bl33.elf": (66248, "8d95d7daf923fd70f3a1bdf3f67fe774b8f8247fe53ca881fa58cc809d4169b2"),
    "owner.o": (1637672, "81c6bc0cce6135fc03a75a659ab02705110c566fc35ad4c43bf3f416e5055385"),
    "vmlinux": (6982112, "1f9a49d7e1d692eac8cdc3c2218f35d07908ae84273b9b78b061531ced32397f"),
}
HEADER = "effective/drivers/misc/nbo1_option_b/m08_option_b_workload.h"


def check_linux_metadata(d):
    result = json.loads(d["result.json"])
    if (result.get("status") != "M08_OPTION_B_LINUX_BUILD_ONLY_PASS" or "error" in result
            or result.get("linux_built") is not True or
            any(result.get(k) is not False for k in ("physical_authorized", "board_access", "vivado_run",
                "owner_enabled", "dt_enabled", "console_route_final", "bl31_built"))):
        raise ValueError("Linux build scope")
    if json.loads(d["workload.json"]) != WORKLOAD or result["layout"] != dict(
            capture_bytes=630308, layout=WORKLOAD, owner_enabled=False):
        raise ValueError("scaled traced workload identity")
    if json.loads(d["owner_symbols.json"]) != SYMBOLS:
        raise ValueError("scaled linked extents")


def verify_linux(raw, rev):
    d = q.records(q.exact(raw, LINUX_SHA, "accepted scaled disabled Linux", LINUX_BYTES))
    if len(d) != 82 or d["owner_revision.txt"].decode().strip() != LINUX_REV:
        raise ValueError("Linux revision/ledger")
    ex.verify_sources(d, ("scripts/m08_option_b_build_linux.py", *stage.INPUTS), LINUX_REV, rev)
    check_linux_metadata(d)
    for name, (size, digest) in PAYLOADS.items():
        q.exact(d[name], digest, name, size)
    q.exact(d[HEADER], WORKLOAD["header_sha256"], "scaled input header")
    if d["linux_Image_padded.bin"] != d["Image"] + bytes(7929856-len(d["Image"])):
        raise ValueError("padded kernel bytes")
    for n in ("owner_readelf.txt", "vmlinux_readelf.txt"):
        if stage.check_symbols(d[n].decode(), 1000) != SYMBOLS:
            raise ValueError("linked workload symbols")
    if not (d["kernel_build.txt"].endswith(b"exit=0\n") and
            re.search(rb"\bCC\s+drivers/misc/nbo1_option_b/m08_option_b_static_owner\.o\b", d["kernel_build.txt"]) and
            re.search(rb"\bLD\s+vmlinux\b", d["kernel_build.txt"])):
        raise ValueError("native compile/link evidence")
    linux.validate_dt(d["application_disabled.dtb"])
    return d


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


def verify_export(raw, linux_raw, rev):
    # Recover the reviewed filename-only failure in memory, with all exact
    # archive, source, route and XSA checks. Do not require or rerun Vivado.
    identity = recovery.verify(raw, rev)
    d = q.records(raw)
    ld = verify_linux(linux_raw, rev)
    rd, _ = ex.verify_receipt(d["accepted_original_route.tar.gz"], rev)
    init, rates = hardware(d["nbo1_option_b.xsa"])
    for name, data in init.items():
        if data not in [b for n, b in rd.items() if n.startswith("project/") and Path(n).name == name]:
            raise ValueError("PS init differs from accepted scaled route: " + name)
    return d, ld, init, rates, identity


def build(base, out, export_archive, linux_archive, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "physical_authorized": False,
              "owner_enabled": False, "dt_enabled": False, "bl31_built": False, "boot_authorized": False,
              "arm_authorized": False, "board_access": False, "baseline_fsbl_built": False,
              "protected_firmware_built": False, "dt_candidate_created": False, "export_recovered": False, "vivado_run": False,
              "linux_rebuilt": False, "pmu_rebuilt": False}
    try:
        rev = q.current_revision()
        q.write(receipt, "owner_revision.txt", (rev + "\n").encode())
        for name in INPUTS:
            data = (route.ROOT / name).read_bytes()
            if data != q.git_bytes(rev, name):
                raise ValueError("uncommitted input " + name)
            q.write(receipt, "inputs/" + name, data)
        raw, lr = (p.read_bytes() for p in (export_archive, linux_archive))
        d, ld, init, rates, recovered = verify_export(raw, lr, rev)
        q.put_json(receipt, "export_recovery.json", dict(status=recovery.PASS, **recovered))
        result["export_recovered"] = True
        q.write(receipt, "accepted_original_linux.tar.gz", lr)
        q.write(receipt, "accepted_original_export.tar.gz", raw)
        q.put_json(receipt, "ps_init_review.json", dict(hwh_sha256=HWH_SHA,
            ps_init_sha256={k:q.sha(v) for k,v in init.items()}, uart_hz=rates[0], pclk_hz=rates[1]))
        q.put_json(receipt, "accepted_inputs.json", {"export_sha256": EXPORT_SHA, "route_sha256": ex.ROUTE_SHA,
                    "linux_sha256": LINUX_SHA, "xsa_sha256": XSA_SHA, "bitstream_sha256": BIT_SHA})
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
        dt, memory, reserved = a.final_dt(ld["application_disabled.dtb"], receipt / "application_console_disabled.dtb",
                                         ld["initramfs.cpio"], rates)
        plan = a.layout(ld["Image"], dt, ld["initramfs.cpio"])
        if (plan["kernel_entry"] != 0x02000000 or plan["image_size"] != 7929856 or
                plan["image_size"] != len(ld["linux_Image_padded.bin"]) or
                tuple(plan["initrd"]) != (0x06200000, 0x06200000 + 3356) or len(ld["bl33.bin"]) > 4096):
            raise ValueError("kernel runtime identity")
        used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
                "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
        a.validate_ranges(used, memory, reserved)
        plan["dma_reserved"] = list(linux.WINDOW)
        q.put_json(receipt, "boot_layout.json", {"plan": plan, "used": used, "memory": memory, "reserved": reserved})
        a.run(["dtc", "-I", "dtb", "-O", "dts", "-o", receipt/"application_console_disabled.dts",
             receipt/"application_console_disabled.dtb"], out, receipt/"dt_decompile.txt")
        result.update(dt_candidate_created=True, dt_sha256=q.sha(dt))
        # Reuse the accepted protected PMU, not a newly built replacement.
        old = pmu.accepted_pmu(base, receipt)
        prior_words = old["receipt/reviewed_config.words"]
        # Existing Vitis baseline script uses this fixed filename. Fresh workspace only.
        q.write(out, "native_review.xsa", d["nbo1_option_b.xsa"])
        a.run(["vitis", "-s", receipt/"inputs"/VITIS], out, receipt/"vitis_stdout.txt",
            dict(os.environ, M085_NATIVE_REVIEW_OUT=str(out)))
        log = (receipt/"vitis_stdout.txt").read_text(errors="replace")
        if not a.baseline_success(log):
            raise ValueError("native FSBL link not established")
        workspace = out/"vitis_workspace"
        fsbl = workspace/"m085_review_platform/zynqmp_fsbl/build/fsbl.elf"
        if not fsbl.is_file() or fsbl.is_symlink():
            raise ValueError("fresh FSBL executable absent")
        elf = fsbl.read_bytes()
        address, words = a.config_bytes(elf)
        q.write(receipt, "baseline_fsbl.elf", elf)
        q.write(receipt, "baseline_config.words", words)
        a.run([cross+"readelf", "-h", "-lW", "-sW", receipt/"baseline_fsbl.elf"],
            out, receipt/"baseline_fsbl.readelf")
        result["baseline_fsbl_linked"] = True
        q.put_json(receipt, "bsp_init_review.json", a.verify_bsp_init(workspace, init))
        config_sha = a.pm_config_matches(words, prior_words)
        if q.sha((out/"native_review.xsa").read_bytes()) != XSA_SHA:
            raise ValueError("Vitis input XSA changed")
        result.update(status=PASS, baseline_fsbl_built=True, baseline_fsbl_sha256=q.sha(elf),
                      pm_config_sha256=config_sha, pm_config_address=address,
                      pmu_config_compatible=True, pmu_rebuilt=False, pmu_sha256=pmu.PMU_SHA)
    except (Exception, KeyboardInterrupt) as err:
        result["error"] = str(err) or type(err).__name__
    finally:
        a.collect(out, receipt, "vitis_workspace", lambda p: "qemu" not in p.parts and
                (p.suffix in (".elf", ".map", ".log") or p.name in
                 ("psu_init.c", "psu_init.h", "pm_cfg_obj.c", "xparameters.h", "CMakeCache.txt",
                  "compile_commands.json", "xfsbl_handoff.c", "xfsbl_misc_drivers.c")))
        q.put_json(receipt, "result.json", result)
        q.seal(out, ARCHIVE)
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
    if a.out.is_symlink() or not out.is_dir() or out.parent != base or not out.name.startswith("m08_option_b_track_b_boot_inputs_") or any(out.iterdir()):
        p.error("fresh separate M08 evidence directory required")
    for path, name in ((a.export_archive, ex.ARCHIVE), (a.linux_archive, "original_option_b_linux_build.tar.gz")):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent != base or path.name != name:
            p.error("existing original M08 archive required: " + name)
    return build(base, out, a.export_archive, a.linux_archive, a.cross)


if __name__ == "__main__":
    raise SystemExit(main())
