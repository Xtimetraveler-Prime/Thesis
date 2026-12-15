#!/usr/bin/env python3
"""Exact protected NPS1 boot inputs -> native application BL31 and offline payload inventory.
No debugger runner, boot image, board access, or physical authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_track_b_trace_off_protected_fsbl as fs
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

ORIGINAL_SHA = "f21e744820852ff9e7865c03c4e7e882c47e98d02397a5c2629fc48bf6c1041a"
ORIGINAL_REV = "eb45900d6c1d4a3e2d49b828b80479d8a75e9043"
ORIGINAL_BYTES = 33209872
FSBL_SHA = "2cc66914f3e61a35988c6e268f72f4567a973f9c0605a451bc7bab357832e754"
BINDING_SHA = "889afa02c98e7c33e968c5525d3725e02c649fa3d294c32a2a24d4af01a4bc00"
SELF = "scripts/m08_application_track_b_trace_off_tfa_native.py"
TEST = "tests/test_m08_application_track_b_trace_off_tfa_native.py"
C_TEST = "tests/m08_application_track_b_trace_off_lifetime_test.c"
SERVICE = "m08_application_custom_svc.c"
PKG = stage.APP_PKG
PASS = "M08_TRACK_B_TRACE_OFF_BL31_NATIVE_PAYLOAD_REVIEW_ONLY"
ARCHIVE = "original_application_track_b_trace_off_tfa_native.tar.gz"
CONFIG_ADDRESS = 0xfffcbe80
FW = "firmware/tfa2025_2/"
INPUTS = tuple(dict.fromkeys((*fs.INPUTS, *prior_native.INPUTS, SELF, TEST, C_TEST, "tests/m08_application_provider_test.c", "scripts/m08_application_stage_native.py",
    "scripts/m08_m085_test3_pack.py", *(FW+n for n in (SERVICE, "m08_application_provider.h",
    "m08_application_boot_hash.h", "custom_pkg.application.mk", "m085_hp0_xmpu_addr_fix.h")))))
PAYLOADS = {"image": "linux_Image_padded.bin", "dtb": "application_candidate.dtb",
            "initrd": "initramfs.cpio", "bl33": "bl33.bin"}


def regenerate(d, bit):
    layout=fs.verify_binding_inputs(d)
    workload=q.sha(d["m08_application_workload.h"])
    outer = {"bitstream":q.sha(bit), "pmu":q.sha(d["accepted_test3_pmufw.elf"]),
             "fsbl":q.sha(d["protected_fsbl.elf"])}
    if outer != {"bitstream":fs.b.BIT_SHA, "pmu":fs.prior.PMU_SHA, "fsbl":FSBL_SHA}:
        raise ValueError("outer boot identities")
    hdr, manifest, digest = prep.package_header(layout, {n:d[p] for n,p in PAYLOADS.items()}, outer, workload)
    if (digest != BINDING_SHA or hdr.encode() != d["binding/m08_application_package.h"] or
            {"binding":manifest,"binding_sha256":digest} != json.loads(d["binding/binding.json"])):
        raise ValueError("exact regenerated boot binding mismatch")
    return manifest


def accepted(raw,rev):
    d = q.records(q.exact(raw, ORIGINAL_SHA, "accepted scaled trace-off protected FSBL original", ORIGINAL_BYTES))
    if len(d)!=125 or d["owner_revision.txt"].decode().strip() != ORIGINAL_REV:
        raise ValueError("protected receipt identity")
    if {n[7:] for n in d if n.startswith("inputs/")} != set(fs.INPUTS):
        raise ValueError("protected source set")
    for n in fs.INPUTS:
        if d["inputs/"+n] != q.git_bytes(ORIGINAL_REV,n) or d["inputs/"+n] != q.git_bytes(rev,n) or d["inputs/"+n] != (q.ROOT/n).read_bytes():
            raise ValueError("protected source drift "+n)
    r = json.loads(d["result.json"])
    if (r.get("status") != fs.PASS or r.get("profile")!="trace_off" or r.get("frames")!=3 or
            r.get("trace") is not False or r.get("binding_sha256") != BINDING_SHA or
            r.get("fsbl_sha256") != FSBL_SHA or r.get("pmu_sha256") != fs.prior.PMU_SHA or
            r.get("config_address") != CONFIG_ADDRESS or "error" in r or
            any(r.get(k) is not True for k in ("baseline_recovered","workspace_modified","protected_fsbl_built","binding_created")) or
            any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized","pmu_rebuilt","bl31_built","physical_authorized","native_acceptance"))):
        raise ValueError("protected result scope")
    base, _, words = fs.recover(d["accepted_original_boot_inputs.tar.gz"],rev)
    for n in (*PAYLOADS.values(),"bl33.elf","boot_layout.json","workload.json","m08_application_workload.h",
              "baseline_fsbl.elf","baseline_config.words","clock_review.json"):
        if d[n] != base[n]:
            raise ValueError("baseline payload drift "+n)
    for n,v in fs.patch_sources(base).items():
        if d["before/"+n] != base[fs.PREFIX+n] or d["effective/"+n] != v:
            raise ValueError("protected FSBL patch replay "+n)
    for n in fs.HEADERS:
        if d["effective/"+Path(n).name] != d["inputs/"+n]:
            raise ValueError("protected FSBL header")
    elf = q.exact(d["protected_fsbl.elf"], FSBL_SHA, "scaled protected FSBL",417400)
    if elf != d["observed_fsbl.elf"] or fs.harden.config_bytes(elf) != (CONFIG_ADDRESS,words):
        raise ValueError("protected FSBL linked config")
    log = d["native_build.txt"].decode()
    if (not fs.native.build_success(log) or not log.endswith("exit=0\n") or
            not re.search(r"xfsbl_misc_drivers\.c\.(?:obj|o)",log)):
        raise ValueError("protected FSBL native log")
    if not re.search(r"\b0*fffe9e00\s+136\s+OBJECT\s+\w+\s+\w+\s+\d+\s+ATFHandoffParams\s*$",
                     d["protected_fsbl.readelf"].decode(),re.M):
        raise ValueError("protected handoff")
    pmu = q.records(q.exact(d["accepted_pmu_original.tar.gz"],fs.prior.PMU_ARCHIVE,"accepted PMU original",fs.prior.PMU_BYTES))
    pe = q.exact(d["accepted_test3_pmufw.elf"],fs.prior.PMU_SHA,"accepted protected PMU",876036)
    if (pe != pmu["test3_pmufw.elf"] or pe != pmu["observed_pmufw.elf"] or
            pmu["reviewed_config.words"] != words or loaded_config(pe,words) != 0xffdd1ca0):
        raise ValueError("PMU/FSBL config compatibility")
    if d["accepted_pmu_original.tar.gz"]!=base["accepted_pmu_original.tar.gz"] or pe!=base["accepted_test3_pmufw.elf"]:
        raise ValueError("baseline PMU provenance")
    bit = base["nps1_application.bit"]
    manifest = regenerate(d,bit)
    return d,bit,manifest


def build_log_ok(log):
    required = (PKG+"/"+SERVICE, PKG+"/m085_hp0_xmpu.c",
                tfa.SIP, tfa.STD, tfa.SETUP, fs.prior.IPI)
    return (log.endswith("exit=0\n") and "bl31.bin successfully" in log and
            re.search(r"(?m)^\s*LD\s+.*bl31/bl31\.elf$",log) is not None and
            all(re.search(r"(?m)^\s*CC\s+"+re.escape(n)+r"\s*$",log) for n in required) and
            not re.search(r"(?im)\bfatal error:|\berror:|undefined reference",log))


def linked_tables(load,binding):
    """Verify complete linked descriptor and all four measured payload rows."""
    desc=bytes.fromhex(BINDING_SHA)+struct.pack("<IIIIQQ",1000,8,0,97536,0x7fe00000,0x100000)
    table=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4)
                   for r in binding["boot"])
    if len(table)!=192 or load.count(table)!=1 or load.count(desc)!=1:
        raise ValueError("linked scaled binding or boot table")
    return dict(descriptor_offset=load.index(desc),boot_table_offset=load.index(table))


def overlay_scope(files):
    # The bound PMU is the original protected image, not the later optimized
    # Track A IRQ PMU. Keep the general 0x10000 provider and full transport;
    # do not import packed ABI, 1024-frame profiling or coalescing variants.
    provider=files[PKG+"/m08_application_provider.h"]
    service=files[PKG+"/"+SERVICE]
    if (provider!=(q.ROOT/FW/"m08_application_provider.h").read_bytes() or
        service!=(q.ROOT/FW/SERVICE).read_bytes() or
        b"#define NPS_VERSION UINT32_C(0x00010000)" not in provider or
        b"m085_t3_client_call(&lifetime,app_exchange,NULL,M085_T3_LIVE)" not in service):
        raise ValueError("incompatible provider or lifetime service")
    return dict(normal_abi="0x00010000",exchanges_per_live=96,coalescing_used=False,
                packed_live=False,track_a_profile_reused=False)


def inventory(d,bit,binding,elf):
    segs = load_segments(elf,0x1000,0,0x200000)
    if len(segs)!=2 or [f for _,_,f in segs]!=[5,6]:
        raise ValueError("new BL31 LOAD layout")
    # Validate actual BL33 file against its native ELF, including zero-fill.
    bl33 = load_segments(d["bl33.elf"],0x08000000,0x08000000,0x08001000)
    if len(bl33)!=1 or bl33[0]!=(0x08000000,d["bl33.bin"],5):
        raise ValueError("BL33 ELF/raw mismatch")
    # Preserve the executable files for later trusted-loader review. This
    # manifest is NOT a debugger script or permission to stage anything.
    load_segments(d["protected_fsbl.elf"],0xfffc0000,0xfffc0000,0x100000000,allow_vendor_fsbl_wx=True)
    values = {"nps1_application.bit":bit,"fsbl.elf":d["protected_fsbl.elf"],
              "pmufw.elf":d["accepted_test3_pmufw.elf"],"bl31.elf":elf}
    rows = []
    for i,(addr,data,flags) in enumerate(segs):
        name="bl31_load%d.bin"%i
        values[name]=data
        rows.append({"name":name,"address":addr,"bytes":len(data),"flags":flags,"sha256":q.sha(data)})
    for row in binding["boot"]:
        name=PAYLOADS[row["name"]]; data=d[name]
        if len(data)!=row["bytes"] or q.sha(data)!=row["sha256"]:
            raise ValueError("bound boot payload drift")
        values[name]=data
        rows.append({"name":name,"address":row["base"],"bytes":len(data),"sha256":q.sha(data)})
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows)
    if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("boot payload overlap")
    return values,{"schema":"NPS1_OFFLINE_PAYLOAD_INVENTORY_V1","binding_sha256":BINDING_SHA,
        "protected_original_sha256":ORIGINAL_SHA,"artifacts":{n:{"bytes":len(v),"sha256":q.sha(v)} for n,v in values.items()},
        "staged_extents":rows,"physical_release":False,"boot_authorized":False,"arm_authorized":False,
        "loader_validated":False}


def build(base,out,archive,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"trace_off","frames":3,"trace":False,
            "native_acceptance":False,"physical_authorized":False,"physical_release":False,"board_access":False,"boot_authorized":False,
            "arm_authorized":False,"bl31_built":False,"inventory_created":False,
            "pmu_rebuilt":False,"fsbl_rebuilt":False,"bitstream_created":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted source "+n)
            q.write(receipt,"inputs/"+n,v)
        raw=archive.read_bytes();d,bit,binding=accepted(raw,rev)
        q.write(receipt,"accepted_original_track_b_protected_fsbl.tar.gz",raw)
        for n in ("binding.json","m08_application_package.h"):
            q.write(receipt,"binding/"+n,d["binding/"+n])
        # Reuse only the vendor Git object, not the previous working tree.
        source,prior=fs.prior.accepted_tfa(base,receipt)
        for tool in ("git","make","cc",cross+"gcc",cross+"readelf",cross+"objdump"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        # Exercise actual provider callbacks with the scaled geometry before vendor compilation.
        exe=out/"scaled_lifetime_test"
        tfa.command(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
            "-I",q.ROOT/FW,q.ROOT/C_TEST,"-o",exe],out,receipt/"lifetime_compile.txt")
        tfa.command([exe],out,receipt/"lifetime_test.txt")
        if "M08_TRACK_B_TRACE_OFF_LIFETIME_PASS live=96 fault_positions=96" not in (receipt/"lifetime_test.txt").read_text().splitlines():
            raise ValueError("scaled lifetime callback evidence")
        src=out/"tfa"
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**fs.prior.EXTRA_PINS,fs.prior.PLATFORM:stage.PLATFORM_PIN}
        upstream=stage.check_checkout(src,tfa.REV,pins)
        for n,v in upstream.items():q.write(receipt,"upstream/"+n,v)
        files,meta=stage.tfa_overlay(receipt/"binding",upstream)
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
        # Match actual listed machine words to ELF, not just source symbols
        # (vendor LTO can inline service functions).
        count=old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        load= b"".join(v for n,v in values.items() if n.startswith("bl31_load"))
        if (not count or b"NPS1 boot payload hashes verified; ARM not yet attempted" not in load or
                b"NPS1 op=%u rc=%d state=%u seq=%u" not in load or bytes.fromhex(BINDING_SHA) not in load):
            raise ValueError("linked application markers/binding")
        linked=linked_tables(values["bl31_load0.bin"],binding)
        q.put_json(receipt,"linked_binding.json",linked)
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        q.put_json(receipt,"payload_inventory.json",manifest)
        result.update(status=PASS,inventory_created=True,linked_instruction_words=count,
            binding_sha256=BINDING_SHA,inventory_sha256=q.sha((receipt/"payload_inventory.json").read_bytes()),
            exchanges_per_live=96,coalescing_used=False,physical_authorized=False)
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
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.protected.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_track_b_trace_off_tfa_native_") or
            not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
            archive.name!=fs.ARCHIVE or a.out.is_symlink() or a.protected.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and exact protected original required")
    return build(base,out,archive,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
