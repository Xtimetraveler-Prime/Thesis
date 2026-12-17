#!/usr/bin/env python3
"""Exact protected Option B boot inputs -> native NBO1 BL31 and offline payload inventory.
No debugger runner, boot image, board access, or physical authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import m08_option_b_population_binding as pop
import m08_option_b_track_a_protected_fsbl as fs
import m08_option_b_stage_native as option_stage
import m08_application_tfa_native as prior_native
import struct
import m08_application_prepare_inputs as prep
import m08_application_stage_native as stage
import m08_m085_build_tfa_review as tfa
import m08_m085_qualified_physical_session as q
import m08_m085_test3_pack as old
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_boot_integration_review import find_archive
from m08_m085_volatile_boot_pack import load_segments

ORIGINAL_SHA = "90217dc292a1efd7fa95a8b09c095c654336f9437656ec6290b51d89f105dd36"
ORIGINAL_REV = "ba12d11e01cb13aab8f41d245b1484a5b13469c7"
FSBL_SHA = "84f129dbf5a2221f2daf403348a84913c92eaefdc502d47656c611b67e260bf1"
SELF = "scripts/m08_option_b_population_tfa_native.py"
TEST = "tests/test_m08_option_b_population_binding.py"
C_TEST = "tests/m08_option_b_lifetime_test.c"
SERVICE = "m08_option_b_custom_svc.c"
PKG = option_stage.APP_PKG
PASS = "M08_OPTION_B_POPULATION_BL31_NATIVE_PAYLOAD_REVIEW_ONLY"
ARCHIVE = "original_option_b_population_tfa_native.tar.gz"
CONFIG_ADDRESS = 0xfffcbe80
FW = "firmware/tfa2025_2/"
FW_NAMES = (SERVICE, "m08_option_b_provider.h", "m08_application_boot_hash.h",
    "m085_lifecycle_policy.h", "m085_boot_handoff.h", "m085_ps_route_readback.h",
    "m085_csr_probe.h", "m085_startup_qualify.h", "m085_startup_qualify_platform.h",
    "m085_hp0_xmpu.c", "m085_hp0_xmpu_addr_fix.h", "custom_pkg.option_b.mk")
INPUTS = tuple(dict.fromkeys((*fs.INPUTS, *prior_native.INPUTS, *pop.INPUTS, SELF, TEST, C_TEST,
    "scripts/m08_option_b_population_binding.py","scripts/m08_option_b_track_a_tfa_native.py","scripts/m08_option_b_track_a_capture_review.py",
    "tests/m08_option_b_provider_test.c", "scripts/m08_option_b_stage_native.py",
    "scripts/m08_m085_test3_pack.py", *(FW+n for n in FW_NAMES))))
PAYLOADS = {"image": "linux_Image_padded.bin", "dtb": "application_candidate.dtb",
            "initrd": "initramfs.cpio", "bl33": "bl33.bin"}


from m08_option_b_track_a_tfa_native import (
    accepted, tfa_overlay, overlay_scope, build_log_ok, inventory, linked_tables)
    
def build(base,out,archive,linux_archive,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"board_access":False,"boot_authorized":False,
            "arm_authorized":False,"bl31_built":False,"inventory_created":False,
            "pmu_rebuilt":False,"fsbl_rebuilt":False,"bitstream_created":False,
            "physical_authorized":False,"binding_created":False,"dt_candidate_created":False,"offline_owner_enabled":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted source "+n)
            q.write(receipt,"inputs/"+n,v)
        raw=archive.read_bytes();d,bit,baseline=accepted(raw,rev)
        q.write(receipt,"accepted_original_protected_fsbl.tar.gz",raw)
        lr=find_archive(base,"original_option_b_linux_build.tar.gz",fs.b.ex.LINUX_SHA).read_bytes()
        exported,ld,_,_=fs.b.verify_export(baseline["accepted_original_export.tar.gz"],lr,rev)
        for n in ("Image","linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf","workload.json"):
            if baseline[n]!=ld[n]:raise ValueError("Linux payload identity "+n)
        linux_raw=linux_archive.read_bytes()
        population=pop.accepted(linux_raw,rev)
        q.write(receipt,"accepted_original_population_linux.tar.gz",linux_raw)
        d,header,binding,digest,plan=pop.combine(d,bit,baseline,population,receipt/"application_candidate.dtb")
        q.write(receipt,"workload.json",population["workload.json"])
        q.put_json(receipt,"population_scope.json",dict(linux_sha256=pop.LINUX_SHA,frames=1024,trace_cap=1,trace_mode=0,capture_bytes=86016,timing="LINUX_KTIME_GET_RAW_NS",physical_authorized=False))
        q.write(receipt,"binding/m08_option_b_package.h",header)
        q.put_json(receipt,"binding/binding.json",dict(binding=binding,binding_sha256=digest))
        q.put_json(receipt,"candidate_boot_layout.json",plan)
        result.update(binding_created=True,dt_candidate_created=True,offline_owner_enabled=True)
        # Reuse only the vendor Git object, not the previous working tree.
        source,prior=fs.prior.accepted_tfa(base,receipt)
        for tool in ("git","make","cc","fdtput",cross+"gcc",cross+"readelf",cross+"objdump"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        # Exercise actual provider callbacks with the scaled geometry before vendor compilation.
        exe=out/"option_b_lifetime_test"
        tfa.command(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
            "-I",q.ROOT/FW,q.ROOT/C_TEST,"-o",exe],out,receipt/"lifetime_compile.txt")
        tfa.command([exe],out,receipt/"lifetime_test.txt")
        if "M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96" not in (receipt/"lifetime_test.txt").read_text().splitlines():
            raise ValueError("Option B lifetime callback evidence")
        src=out/"tfa"
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**fs.prior.EXTRA_PINS,fs.prior.PLATFORM:stage.PLATFORM_PIN}
        upstream=stage.check_checkout(src,tfa.REV,pins)
        for n,v in upstream.items():q.write(receipt,"upstream/"+n,v)
        files,meta=tfa_overlay(header,binding,digest,upstream)
        scope=overlay_scope(files)
        if files[fs.prior.IPI]!=stage.app_ipi(upstream[fs.prior.IPI]):
            raise ValueError("general IPI transport drift")
        q.put_json(receipt,"lifetime_scope.json",scope)
        for n,v in files.items():
            q.write(receipt,"effective/"+n,v)
            target=src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
        q.put_json(receipt,"overlay.json",meta)
        tfa.command(["git","diff","--",tfa.SIP,tfa.STD,tfa.SETUP,fs.prior.PLATFORM,fs.prior.IPI],src,receipt/"dispatcher.diff")
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(k,None)
        tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        builddir=src/"build/zynqmp/debug/bl31"
        for n in ("bl31.elf","bl31.map"):q.write(receipt,n,(builddir/n).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        result.update(bl31_built=True,bl31_sha256=q.sha(elf),bl31_bytes=len(elf))
        if not build_log_ok((receipt/"build.txt").read_text()):
            raise ValueError("application native compile/link evidence")
        if any((src/n).read_bytes()!=v for n,v in files.items()):
            raise ValueError("effective source changed during build")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        values,manifest=inventory(d,bit,binding,elf)
        manifest["population_linux_sha256"]=pop.LINUX_SHA
        # Match actual listed machine words to ELF, not just source symbols
        # (vendor LTO can inline service functions).
        count=old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        load= b"".join(v for n,v in values.items() if n.startswith("bl31_load"))
        if (not count or b"NBO1 boot payload hashes verified; ARM not yet attempted" not in load or
                b"NBO1 op=%u rc=%d state=%u seq=%u" not in load or bytes.fromhex(digest) not in load):
            raise ValueError("linked application markers/binding")
        linked=linked_tables(values["bl31_load0.bin"],binding)
        q.put_json(receipt,"linked_binding.json",linked)
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        q.put_json(receipt,"payload_inventory.json",manifest)
        result.update(status=PASS,inventory_created=True,linked_instruction_words=count,
            binding_sha256=digest,inventory_sha256=q.sha((receipt/"payload_inventory.json").read_bytes()),
            exchanges_per_live=96,coalescing_used=False,physical_authorized=False,
            population_linux_sha256=pop.LINUX_SHA,frames=1024,trace_cap=1,trace_mode=0,capture_bytes=86016)
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        # Preserve a linked image even if a later check fails; no automatic rebuild.
        for n in ("bl31.elf","bl31.map"):
            p=out/"tfa/build/zynqmp/debug/bl31"/n
            if p.is_file() and not (receipt/n).exists():q.write(receipt,n,p.read_bytes())
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--protected",type=Path,required=True)
    p.add_argument("--linux",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.protected.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_option_b_population_tfa_native_") or
            not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
            archive.name!=fs.ARCHIVE or a.out.is_symlink() or a.protected.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and exact protected original required")
    linux_archive=a.linux.resolve(strict=True)
    if (a.linux.is_symlink() or linux_archive.parent.parent!=base or
        linux_archive.name!=pop.LINUX_ARCHIVE or not linux_archive.is_file()):
        p.error("exact original population Linux required")
    return build(base,out,archive,linux_archive,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
