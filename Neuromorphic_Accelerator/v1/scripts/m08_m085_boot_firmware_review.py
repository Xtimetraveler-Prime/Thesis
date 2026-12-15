#!/usr/bin/env python3
"""Native incremental changed boot firmware build; no deployment or boot image."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

from m08_m085_boot_integration_review import (ROOT, ARCHIVES, find_archive,
    read_archive, sha, patch_fsbl)
from m08_m085_boot_firmware_patch import (config_bytes, config_header, patch_core,
    patch_binding, patch_safety_config, patch_em_ready, patch_overtemp, patch_handoff)
from m08_m085_native_boot_review import run
from m08_m085_pmu_resume import app_sources, check_sources
from m08_m085_pmu_review import identify_app, is_microblaze_elf

RECEIPT = "61ac9c9b13bb4c5f1c29a06ea9e55714e9f76d281799b5adff19277091ee9627"
REV = "43dd9937540baf17b81673614bc974ccbc9a3d10"
FSBL_SHA = "0eae48af892a8032fae0de7097485073c1ca3fcb214638aac3308e099f2063e5"
PMU_SHA = "be2d4a7c09a86570622198e2e48a92e56bbdba7d5af0c2b7bef3f490786d2001"
INPUTS = ("scripts/m08_m085_boot_firmware_review.py",
          "scripts/m08_m085_boot_firmware_patch.py",
          "scripts/m08_m085_vitis_boot_firmware.py",
          "scripts/m08_m085_boot_integration_review.py",
          "scripts/m08_m085_native_boot_review.py",
          "scripts/m08_m085_pmu_resume.py", "scripts/m08_m085_pmu_review.py",
          "scripts/m08_m085_pmu_patch.py", "scripts/m08_m085_pmu_em_patch.py",
          "firmware/boot/m085_pm_config_match.h",
          "tests/test_m08_m085_boot_firmware_review.py")


def write(receipt, name, data):
    p = receipt / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def verify_observed(records, key, workspace):
    ledger = json.loads(records["receipt/workspace_observed.json"])[key]
    if not ledger:
        raise ValueError("missing observed workspace evidence: " + key)
    for rel, digest in ledger.items():
        path = workspace / rel
        if not path.is_file() or not path.resolve().is_relative_to(workspace.resolve()) or sha(path.read_bytes()) != digest:
            raise ValueError("workspace input changed: " + key + "/" + rel)


def native(base, out, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "arm_enabled": False,
              "boot_authorized": False, "fsbl_built": False, "pmu_built": False}
    changed = []
    artifacts = []
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        write(receipt, "owner_revision.txt", (rev + "\n").encode())
        for name in INPUTS:
            data = (ROOT / name).read_bytes()
            if data != subprocess.check_output(["git", "show", rev + ":Neuromorphic_Accelerator/v1/" + name], cwd=ROOT):
                raise ValueError("uncommitted source " + name)
            write(receipt, "inputs/" + name, data)
        path = find_archive(base, "original_boot_integration_review.tar.gz", RECEIPT)
        records = read_archive(path, RECEIPT)
        if records["receipt/owner_revision.txt"].decode().strip() != REV:
            raise ValueError("review revision mismatch")
        if sha(records["receipt/console_fsbl.elf"]) != FSBL_SHA or sha(records["receipt/patched_pmufw.elf"]) != PMU_SHA:
            raise ValueError("review ELF mismatch")
        address, data = config_bytes(records["receipt/console_fsbl.elf"])
        write(receipt, "reviewed_config.words", data)
        write(receipt, "reviewed_config_origin.json", (json.dumps({"archive_sha256": RECEIPT,
            "fsbl_sha256": FSBL_SHA, "address": address, "bytes": len(data), "sha256": sha(data)}, indent=2) + "\n").encode())
        work = {}
        for key in ("console", "pmu_base", "pmu"):
            name, digest = ARCHIVES[key]
            p = find_archive(base, name, digest)
            work[key] = p.parent / "vitis_workspace"
            if key == "pmu":
                pmu_prior = read_archive(p, digest)
        for key in ("console", "pmu_base"):
            verify_observed(records, key, work[key])
        fsbl = work["console"] / "m085_review_platform/zynqmp_fsbl"
        p, pmuelf, db = identify_app(work["pmu_base"])
        app = p.parent.parent
        expected = json.loads(pmu_prior["receipt/expected_patched_app_hashes.json"])
        check_sources(app_sources(app), expected)
        fsblelf = fsbl / "build/fsbl.elf"
        if sha(fsblelf.read_bytes()) != FSBL_SHA or sha(pmuelf.read_bytes()) != PMU_SHA:
            raise ValueError("native workspace ELF changed")
        artifacts = [("fsbl.elf", fsblelf), ("pmufw.elf", pmuelf)]
        vitis = shutil.which("vitis")
        if not vitis or not shutil.which(cross+"readelf"):
            raise ValueError("source Vitis 2025.2 settings; AArch64 readelf required")
        plans = [(fsbl/"xfsbl_misc_drivers.c", patch_fsbl((fsbl/"xfsbl_misc_drivers.c").read_bytes())),
                 (fsbl/"xfsbl_handoff.c", patch_handoff((fsbl/"xfsbl_handoff.c").read_bytes()))]
        for name, patcher in (("pm_core.c", patch_core), ("pm_binding.c", patch_binding),
                              ("xpfw_config.h", patch_safety_config), ("xpfw_mod_overtemp.c", patch_overtemp),
                              ("xpfw_mod_em.c", patch_em_ready)):
            target = p.parent / name
            plans.append((target, patcher(target.read_bytes())))
        for name, body in (("m085_pm_config_match.h", (ROOT/"firmware/boot/m085_pm_config_match.h").read_bytes()),
                           ("m085_reviewed_config.h", config_header(data))):
            target = p.parent / name
            if target.exists():
                raise ValueError("unexpected existing generated header: " + name)
            plans.append((target, body))
        for target, body in plans:
            group = "fsbl" if target.is_relative_to(fsbl) else "pmu"
            if target.exists():
                write(receipt, "original/" + group + "/" + target.name, target.read_bytes())
            write(receipt, "patched/" + group + "/" + target.name, body)
        # Preserve build mapping before mutation.
        for group, build in (("fsbl", fsbl/"build"), ("pmu", db.parent)):
            for name in ("compile_commands.json", "CMakeCache.txt"):
                write(receipt, "build_inputs/" + group + "/" + name, (build/name).read_bytes())
        for target, body in plans:
            target.write_bytes(body)
            changed.append(target)
            if target.is_relative_to(app):
                expected[target.relative_to(app).as_posix()] = sha(body)
        check_sources(app_sources(app), expected)
        env = dict(os.environ, M085_FSBL_BUILD=str(fsbl/"build"),
                   M085_PMU_EXISTING_WORKSPACE=str(work["pmu_base"]))
        rc = run([vitis, "-s", receipt/"inputs/scripts/m08_m085_vitis_boot_firmware.py"],
                 out, receipt/"native_firmware_build.txt", env)
        log = (receipt/"native_firmware_build.txt").read_text(errors="replace")
        if (rc or "Vitis v2025.2" not in log or "Build Finished successfully" not in log or
                re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:|m085_pmu_app build failed)|\berror:", log)):
            raise RuntimeError("native Vitis build failed")
        for target, body in plans:
            if target.read_bytes() != body:
                raise RuntimeError("patched source replaced: " + target.name)
        check_sources(app_sources(app), expected)
        if "M085_FSBL_CHANGED_BUILD_RETURNED" not in log or "M085_PMU_CHANGED_BUILD_RETURNED" not in log:
            raise RuntimeError("missing native build return")
        for name in ("xfsbl_misc_drivers.c", "xfsbl_handoff.c", "pm_core.c", "pm_binding.c", "xpfw_mod_overtemp.c", "xpfw_mod_em.c"):
            if not re.search(re.escape(name) + r"\.(?:obj|o)", log):
                raise RuntimeError("missing actual compile log: " + name)
        fs = fsblelf.read_bytes()
        if sha(fs) == FSBL_SHA:
            raise RuntimeError("FSBL ELF unchanged")
        address, data = config_bytes(fs)
        result["fsbl_built"] = True
        result["new_config_address"] = address
        pm = pmuelf.read_bytes()
        if not is_microblaze_elf(pm) or sha(pm) == PMU_SHA or data not in pm:
            raise RuntimeError("PMU changed executable/embedded configuration absent")
        result["pmu_built"] = True
        result["status"] = "BOOT_FIRMWARE_NATIVE_BUILD_ONLY"
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        result["workspace_changes"] = [str(p) for p in changed]
        for name, p in artifacts:
            if p.is_file():
                target = receipt/name
                target.write_bytes(p.read_bytes())
                if shutil.which(cross+"readelf"):
                    run([cross+"readelf", "-h", "-lW", "-sW", target], out, receipt/(name+".readelf"))
        write(receipt, "result.json", (json.dumps(result, indent=2)+"\n").encode())
        ledger = [sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
                  for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt, "SHA256SUMS", ("\n".join(ledger)+"\n").encode())
        with tarfile.open(out/"original_boot_firmware_review.tar.gz", "x:gz") as a:
            a.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "BOOT_FIRMWARE_NATIVE_BUILD_ONLY" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cross", default="aarch64-linux-gnu-")
    args = parser.parse_args()
    if not args.out.is_dir() or any(args.out.iterdir()):
        parser.error("fresh empty --out required")
    return native(args.evidence_root.resolve(), args.out.resolve(), args.cross)


if __name__ == "__main__":
    raise SystemExit(main())
