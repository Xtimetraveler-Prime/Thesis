#!/usr/bin/env python3
"""Exact selected ordinal1023 NPS1 Linux/binding inputs -> native application BL31 and offline payload inventory.
No debugger runner, boot image, board access, or physical authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_track_b_protected_fsbl as fs
import m08_application_track_b_selected_trace_linux as selected
import m08_application_track_b_native_pack as pilot_pack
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

ORIGINAL_SHA = "415acf7316723e06eb7c0973f268166ea44c0e9427b5beda7b90b3b794b8f1a6"
ORIGINAL_BYTES = 153035473
ORIGINAL_REV = "03720428523b61f351ba4a5850c6ce2775717654"
FSBL_SHA = "02da02a8329e396c52108c920c0cff080f2c39dc7c40e8327d64ef57f3c3e338"
BINDING_SHA = "bb2b24625346e06eabb82467a2726988a220657f1e3963b1922582455206ec59"
HEADER_SHA = "a2af0c79a5932bee0d13e8e2ed1dfe4f1aae27012afd5454bdbb3f8402bb7b2e"
PIXEL_SHA = "a20102b38cf5fc2f33c1c98e051051ea2151acb64a262cd879c30d5fe52743e1"
DT_SHA = "cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c"
SELF = "scripts/m08_application_track_b_selected_trace_tfa_native.py"
TEST = "tests/test_m08_application_track_b_selected_trace_tfa_native.py"
C_TEST = "tests/m08_application_track_b_lifetime_test.c"
SERVICE = "m08_application_custom_svc.c"
PKG = stage.APP_PKG
PASS = "M08_TRACK_B_SELECTED_TRACE_BL31_NATIVE_PAYLOAD_REVIEW_ONLY"
ARCHIVE = "original_application_track_b_selected_trace_tfa_native.tar.gz"
CONFIG_ADDRESS = 0xfffcbe80
FW = "firmware/tfa2025_2/"
INPUTS = tuple(dict.fromkeys((*selected.INPUTS, *pilot_pack.INPUTS, *fs.INPUTS, *prior_native.INPUTS, SELF, TEST, C_TEST, "tests/m08_application_provider_test.c", "scripts/m08_application_stage_native.py",
    "scripts/m08_m085_test3_pack.py", *(FW+n for n in (SERVICE, "m08_application_provider.h",
    "m08_application_boot_hash.h", "custom_pkg.application.mk", "m085_hp0_xmpu_addr_fix.h")))))
PAYLOADS = {"image": "linux_Image_padded.bin", "dtb": "application_candidate.dtb",
            "initrd": "initramfs.cpio", "bl33": "bl33.bin"}


def regenerate(d,bit):
    w=json.loads(d["workload.json"])
    workload=q.sha(d["m08_application_workload.h"])
    if (w.get("header_sha256")!=HEADER_SHA or workload!=HEADER_SHA
        or w.get("selected_pixels_sha256")!=PIXEL_SHA or w.get("pool_sha256")!=selected.b.POOL_SHA
        or w.get("effective_weights_sha256")!=selected.b.WEIGHT_SHA or w.get("trace") is not True
        or (w.get("first"),w.get("frames"),w.get("hidden"),w.get("lanes"),w.get("window"))!=(1023,1,1000,8,97536)
        or w.get("physical_authorized") is not False):
        raise ValueError("selected workload binding scope")
    outer={"bitstream":q.sha(bit),"pmu":q.sha(d["accepted_test3_pmufw.elf"]),
           "fsbl":q.sha(d["protected_fsbl.elf"])}
    if outer!={"bitstream":selected.BIT_SHA,"pmu":fs.prior.PMU_SHA,"fsbl":FSBL_SHA}:
        raise ValueError("outer boot identities")
    hdr,manifest,digest=prep.package_header(prep.fmt.Layout(1000,8,True),
        {name:d[path] for name,path in PAYLOADS.items()},outer,workload)
    if (digest!=BINDING_SHA or hdr.encode()!=d["binding/m08_application_package.h"]
        or {"binding":manifest,"binding_sha256":digest}!=json.loads(d["binding/binding.json"])):
        raise ValueError("exact selected boot binding mismatch")
    return manifest


def accepted(raw,rev):
    d=q.records(q.exact(raw,ORIGINAL_SHA,"accepted selected Linux original",ORIGINAL_BYTES))
    if len(d)!=202 or d["owner_revision.txt"].decode().strip()!=ORIGINAL_REV:
        raise ValueError("selected receipt identity")
    pilot_pack.source_identity(d,selected.INPUTS,ORIGINAL_REV,rev)
    r=json.loads(d["result.json"])
    if (r.get("status")!=selected.PASS or "error" in r or r.get("frames")!=1 or r.get("trace") is not True
        or r.get("ordinal")!=1023 or r.get("binding_sha256")!=BINDING_SHA
        or r.get("capture_bytes")!=315204 or r.get("selected_pixels_sha256")!=PIXEL_SHA
        or r.get("comparison_oracle_sha256")!=selected.b.ORACLE_SHA
        or any(r.get(k) is not True for k in ("linux_built","binding_created"))
        or any(r.get(k) is not False for k in ("physical_authorized","board_access","boot_authorized",
            "arm_authorized","physical_release","bl31_built","bitstream_created","fsbl_rebuilt","pmu_rebuilt"))):
        raise ValueError("selected Linux result scope")
    full,phys,ld,bit,vals,h,w,reference=selected.accepted(
        (Path.home()/"Thesis_Evidence/M08").resolve(strict=True),
        d["accepted_original_full1024_physical.tar.gz"],
        d["accepted_original_trace_one_physical.tar.gz"],
        d["accepted_original_trace_one_linux.tar.gz"],rev)
    if (d["nps1_application.bit"]!=bit or d["protected_fsbl.elf"]!=vals["fsbl.elf"]
        or d["accepted_test3_pmufw.elf"]!=vals["pmufw.elf"]
        or d["consumed_full1024_attempt.json"]!=full["attempt.json"]
        or d["consumed_trace_one_attempt.json"]!=phys["attempt.json"]):
        raise ValueError("reused firmware/guard drift")
    if (q.sha(h)!=HEADER_SHA or d["effective/"+selected.HEADER]!=h
        or w!=json.loads(d["workload.json"]) or reference!=json.loads(d["comparison_only_reference.json"])
        or selected.plan_selected()!=json.loads(d["selected_plan.json"])):
        raise ValueError("selected workload/reference replay")
    effective={k:v for k,v in ld.items() if k.startswith("effective/")}
    effective["effective/"+selected.HEADER]=h
    if effective!={k:v for k,v in d.items() if k.startswith("effective/")}:
        raise ValueError("effective Linux source drift")
    for name in ("bl33.bin","bl33.elf","init.elf","initramfs.cpio","application_disabled.dtb","resolved.config"):
        if d[name]!=ld[name]:raise ValueError("reused Linux artifact drift "+name)
    if d["accepted.config"]!=d["resolved.config"] or d["application_candidate.dtb"]!=vals["linux.dtb"]:
        raise ValueError("config or DT drift")
    for name,digest,size in (
        ("Image","ecbe6570e29a28f2534cdf5591e2528142f367d1726240ec2dc4a64e27160643",7794696),
        ("linux_Image_padded.bin","846170793ebd89f246269a249d6dde65e33b70954f38c3610f4a022e29d8365a",8978432),
        ("owner.o","e45e6275b71d47b3340113cc64a4dbffd386b8024e1a80b4b42839771c05e8a2",3234040),
        ("vmlinux","94f163a8ca8286fd3170dbcf3e0baf32b802dfcae2ec80a23e0d7605c004f518",8555480),
        ("application_candidate.dtb",DT_SHA,46310)):
        q.exact(d[name],digest,"selected "+name,size)
    if d["linux_Image_padded.bin"]!=d["Image"]+bytes(8978432-len(d["Image"])):
        raise ValueError("Image padding drift")
    sizes=selected.l.check_symbols(d["owner_readelf.txt"].decode(),True,1)
    extent=selected.n.image_extent(d["Image"])
    if json.loads(d["owner_memory.json"])!=dict(symbol_bytes=sizes,image_bytes=len(d["Image"]),image_runtime_extent=extent):
        raise ValueError("owner memory replay")
    for name in ("clone","checkout","compiler","config","kernel_build","owner_readelf","owner_disassembly",
                 "vmlinux_readelf","image_replay"):
        if not d[name+".txt"].endswith(b"exit=0\n"):raise ValueError("Linux log "+name)
    pk=q.records(q.exact(phys["accepted_"+pilot_pack.ARCHIVE],selected.pilot.PACK_SHA,"accepted trace-one pack"))
    cr=q.records(q.exact(pk["accepted_original_track_b_clock_review.tar.gz"],pilot_pack.CLOCK_SHA,"accepted trace-one clock original"))
    pilot_pack.require_coverage(json.loads(cr["result.json"]))
    d=dict(d)
    d["m08_application_workload.h"]=h
    d["clock_disposition.json"]=pk["clock_disposition.json"]
    return d,bit,regenerate(d,bit)


def build_log_ok(log):
    required = (PKG+"/"+SERVICE, PKG+"/m085_hp0_xmpu.c",
                tfa.SIP, tfa.STD, tfa.SETUP, fs.prior.IPI)
    return (log.endswith("exit=0\n") and "bl31.bin successfully" in log and
            re.search(r"(?m)^\s*LD\s+.*bl31/bl31\.elf$",log) is not None and
            all(re.search(r"(?m)^\s*CC\s+"+re.escape(n)+r"\s*$",log) for n in required) and
            not re.search(r"(?im)\bfatal error:|\berror:|undefined reference",log))


def linked_tables(load,binding):
    """Verify complete linked descriptor and all four measured payload rows."""
    desc=bytes.fromhex(BINDING_SHA)+struct.pack("<IIIIQQ",1000,8,1,97536,0x7fe00000,0x100000)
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
        "selected_linux_original_sha256":ORIGINAL_SHA,"artifacts":{n:{"bytes":len(v),"sha256":q.sha(v)} for n,v in values.items()},
        "staged_extents":rows,"physical_release":False,"boot_authorized":False,"arm_authorized":False,
        "loader_validated":False}


def build(base,out,archive,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"selected_trace","ordinal":1023,"frames":1,"trace":True,"native_acceptance":False,"physical_release":False,"board_access":False,"boot_authorized":False,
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
        q.write(receipt,"accepted_original_track_b_selected_trace_linux.tar.gz",raw)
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
        if "M08_TRACK_B_LIFETIME_PASS live=96 fault_positions=96" not in (receipt/"lifetime_test.txt").read_text().splitlines():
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
    p.add_argument("--linux",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.linux.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_track_b_selected_trace_tfa_native_") or
            not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
            archive.name!=selected.ARCHIVE or a.out.is_symlink() or a.linux.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and exact selected Linux original required")
    return build(base,out,archive,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
