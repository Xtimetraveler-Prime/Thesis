#!/usr/bin/env python3
"""Exact historical payload reuse audit for repaired Track B; no vendor or board."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SELF = "scripts/m08_option_b_track_b_rmw_compatibility.py"
TEST = "tests/test_m08_option_b_track_b_rmw_compatibility.py"
EXPORT = ("0673ad733856a7c7857e9003ca896740c0d1817da4bb890181a415798e9c7d04",3151496,42)
PACK = ("9c6af2e37e9767787d29b31f4c84f30f8ac0941ee75279838825ab19b4804d3d",45830823,153)
CAP = ("75373fa436729e6b7ee40a04fbc1161e7b0d5518d307f251fc37f90e59ec8e90",41629753,131)
NATIVE = ("e0fbc4d7c9e721ab7188ee07217e9e398c1c4e03cce980d1a76b2cfa44edea81",41338975,195)
PROTECTED = ("b5384cc8a564554a263f06f511318c018fb4780b527687a3117c4ec0bb69d1de",36246980,132)
BASELINE = ("fd6a66a1b98b7f4c626a8885ad9812bddea5755b8510ca8bdf88bf9bc7a83b9c",28197481,132)
NEW_ROUTE = ("451e9d4f8ada967fd1c42c8a5fea99049a2cb77cbe58d811c3628ce2ff0c8848",592220,85)
OLD_ROUTE = ("af7333a09366166f063c5c2ba1926e4db0291a68778f9a65b7a3aac37e2ebbc6",577988,85)
NEW_BIT = "519640e3f9bc885b871642e7f49f48a27b168e73a878928d88f8f0a1227435f3"
NEW_XSA = "adf088de88a5d29a20bbe73b92929b60daa068d4347a50e888c643bb9b501c94"
OLD_BIT = "01717bb9d8951596b1447fd3e76493e06ea44890c8a37857b8ffd1d89c263563"
ORACLE = "57a1abbbf1a5f376dc04727b8441f845ad5c0dca38aed5c67221ef634883d34b"
REPLAY = "a730c4c3b239565bd74087fe3dbcf790f53b72340ae23c66ff8ce9794e840408"
PASS = "M08_OPTION_B_TRACK_B_RMW_COMPATIBILITY_REVIEW_ONLY"
ARCHIVE = "original_option_b_track_b_rmw_compatibility.tar.gz"
ACC = "inputs/rtl/m08/m08_option_b_accumulator.v"
HWH = "nbo1_option_b_route.hwh"
XCI = "project/nbo1_option_b_route.cache/ip/2025.2/5/5/55cb75d0c8251f03/55cb75d0c8251f03.xci"
PS = ("psu_init.c","psu_init.h","psu_init.tcl","psu_init_gpl.c","psu_init_gpl.h","psu_init.html")
PAYLOADS = {"protected_fsbl":"fsbl.elf","pmu_firmware":"pmufw.elf",
            "linux_kernel":"linux_Image_padded.bin","device_tree":"application_candidate.dtb",
            "initramfs":"initramfs.cpio","bl33":"bl33.bin"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(raw, pin=None):
    if pin:
        require((sha(raw),len(raw))==pin[:2],"original archive pin")
    d = {}; seen = set()
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as ar:
        for m in ar:
            p=PurePosixPath(m.name)
            require(m.name not in seen and not p.is_absolute() and ".." not in p.parts
                    and p.parts and p.parts[0]=="receipt" and (m.isfile() or m.isdir()),
                    "unsafe or duplicate archive member")
            seen.add(m.name)
            if m.isfile():
                d["/".join(p.parts[1:])]=ar.extractfile(m).read()
    ledger=d.pop("SHA256SUMS").decode("ascii")
    rows={}
    for line in ledger.splitlines():
        h,n=line.split("  ",1)
        require(n not in rows and re.fullmatch(r"[0-9a-f]{64}",h),"ledger row")
        rows[n]=h
    require(rows=={n:sha(v) for n,v in d.items()},"ledger mismatch")
    if pin:
        require(len(d)==pin[2],"ledger extent")
    return d


def zip_records(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute()
                and ".." not in PurePosixPath(n).parts for n in names),"XSA member identity")
        return {n:z.read(n) for n in names}


def mask_once(raw, pattern, replacement):
    value,n=re.subn(pattern,replacement,raw)
    require(n==1,"expected unique metadata field")
    return value


def hwh_semantic(raw):
    return mask_once(raw,rb'(<EDKSYSTEM EDWVERSION="1\.2" TIMESTAMP=")[^"]+(" VIVADOVERSION="2025\.2">)',rb'\1TIMESTAMP\2')


def xci_semantic(raw):
    return mask_once(raw,rb'(<spirit:configurableElementValue spirit:referenceId="RUNTIME_PARAM.IPCACHESYNTHRUNTIME">)\d+(</spirit:configurableElementValue>)',rb'\1RUNTIME\2')


def hardware_compare(old,new,oldroute,newroute):
    require(set(old)==set(new),"XSA member set changed")
    require(all(old[n]==new[n] for n in PS+("nbo1_option_b_route.bda","kv260_board.png")),"PS initialization or block design changed")
    require(hwh_semantic(old[HWH])==hwh_semantic(new[HWH]),"HWH hardware interface changed")
    require({n for n in old if old[n]!=new[n]}==
            {HWH,"nbo1_option_b.bit","xsa.xml","sysdef.xml","xsa.json"},"unexpected XSA member delta")
    # Pin the exact reviewed XSA metadata differences through full archive hashes;
    # HWH and BDA cover the address/interrupt/clock/interface contract.
    require(set(oldroute)==set(newroute),"route record set changed")
    inputs={n for n in oldroute if n.startswith("inputs/")}
    require({n for n in inputs if oldroute[n]!=newroute[n]}=={ACC},"unexpected RTL or route script change")
    hw={n for n in oldroute if n.endswith((".bd",".hwh",".xci","psu_init.c","psu_init.h","psu_init.tcl"))}
    require({n for n in hw if oldroute[n]!=newroute[n]}==
            {XCI,next(n for n in hw if n.endswith("/"+HWH))},"unexpected generated hardware delta")
    require(xci_semantic(oldroute[XCI])==xci_semantic(newroute[XCI]),"IP configuration changed")
    require(all(hwh_semantic(oldroute[n])==hwh_semantic(newroute[n])
                for n in hw if n.endswith(".hwh")),"route HWH changed")
    return {"ps_init_identical":list(PS),"block_design_identical":True,
            "hwh_timestamp_only":True,"ip_runtime_only":True,"changed_route_input":ACC}


def canonical_digest(binding):
    return sha(json.dumps(binding,sort_keys=True,separators=(",",":")).encode())


def audit(export_raw,pack_raw,replay_raw):
    e=records(export_raw,EXPORT)
    p=records(pack_raw,PACK)
    c=records(p["accepted_original_capture_review.tar.gz"],CAP)
    n=records(c["accepted_original_tfa_native.tar.gz"],NATIVE)
    f=records(n["accepted_original_protected_fsbl.tar.gz"],PROTECTED)
    b=records(f["accepted_original_boot_inputs.tar.gz"],BASELINE)
    old_export=records(b["accepted_original_export.tar.gz"])
    oldroute=records(old_export["accepted_original_route.tar.gz"],OLD_ROUTE)
    newroute=records(e["accepted_original_route.tar.gz"],NEW_ROUTE)
    require(json.loads(e["result.json"])["status"]=="M08_OPTION_B_TRACK_B_RMW_OFFLINE_EXPORT_REVIEW_ONLY","export status")
    require(sha(e["nbo1_option_b.bit"])==NEW_BIT and sha(e["nbo1_option_b.xsa"])==NEW_XSA,"new artifact identity")
    old=zip_records(b["nbo1_option_b.xsa"]);new=zip_records(e["nbo1_option_b.xsa"])
    require(old["nbo1_option_b.bit"]==b["nbo1_option_b.bit"]==n["payloads/nbo1_option_b.bit"]
            and sha(old["nbo1_option_b.bit"])==OLD_BIT,"old bitstream identity")
    require(new["nbo1_option_b.bit"]==e["nbo1_option_b.bit"],"new embedded bitstream")
    hardware=hardware_compare(old,new,oldroute,newroute)
    require(all(b["xsa_ps/"+k]==old[k]==new[k] for k in PS[:3]),"baseline BSP PS init drift")
    pm=records(f["accepted_pmu_original.tar.gz"])
    require(f["accepted_pmu_original.tar.gz"]==b["accepted_pmu_original.tar.gz"],"PMU provenance drift")
    require(f["baseline_config.words"]==b["baseline_config.words"]==pm["reviewed_config.words"]
            and sha(f["baseline_config.words"])=="3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4","PM config drift")
    require(pm["test3_pmufw.elf"]==pm["observed_pmufw.elf"]==f["accepted_test3_pmufw.elf"],"PMU ELF drift")
    require(f["protected_fsbl.elf"]==f["observed_fsbl.elf"],"FSBL ELF drift")
    for name in ("linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf",
                 "application_console_disabled.dtb","m08_option_b_workload.h","workload.json"):
        require(f[name]==b[name],"baseline payload drift: "+name)
    inv=json.loads(n["payload_inventory.json"])
    binding_receipt=json.loads(n["binding/binding.json"])
    binding=binding_receipt["binding"]
    require(canonical_digest(binding)==binding_receipt["binding_sha256"]==inv["binding_sha256"],"historical binding identity")
    require(binding["outer_sha256"]=={"bitstream":OLD_BIT,"pmu":sha(f["accepted_test3_pmufw.elf"]),
            "fsbl":sha(f["protected_fsbl.elf"])},"old outer identities")
    require(binding["workload_header_sha256"]==sha(f["m08_option_b_workload.h"]),"workload binding")
    decisions={}
    aliases={"fsbl.elf":"fsbl.elf","pmufw.elf":"pmufw.elf","linux_Image_padded.bin":"linux_Image.bin",
             "application_candidate.dtb":"linux.dtb","initramfs.cpio":"initramfs.cpio","bl33.bin":"bl33_load0.bin"}
    for component,name in PAYLOADS.items():
        raw=n["payloads/"+name]
        require(inv["artifacts"][name]=={"bytes":len(raw),"sha256":sha(raw)},"inventory drift: "+name)
        expected=(f["protected_fsbl.elf"] if name=="fsbl.elf" else f["accepted_test3_pmufw.elf"]
                  if name=="pmufw.elf" else raw if name=="application_candidate.dtb" else f[name])
        require(raw==expected,"native payload drift: "+name)
        require(p["candidate_bundle/payloads/"+aliases[name]]==raw+(b"\0\0" if name=="application_candidate.dtb" else b""),"old loader payload drift: "+name)
        decisions[component]={"decision":"REUSE_EXACT_BYTES","bytes":len(raw),"sha256":sha(raw)}
    # Old DT was already independently validated; exact pinned bytes and
    # unchanged HWH/BDA preserve that reviewed interface, not new authority.
    require(sha(n["payloads/application_candidate.dtb"])=="51ec7eab8aa259eaa1912f6e10faac27154bc4d0878eb3cd3b3d346d01e76f68","enabled DT identity")
    require(sha(replay_raw)==REPLAY,"repaired trained replay identity")
    r=json.loads(replay_raw)
    require(r["status"]=="M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96" and r["ordinal"]==0
            and r["accepted_exchanges_per_live"]==96 and r["physical_authorized"] is False
            and r["pixels_sha256"]=="5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3","replay scope")
    require(len(c["host_only_expected_capture.bin"])==630308 and sha(c["host_only_expected_capture.bin"])==ORACLE,"oracle identity")
    decisions["weights_and_pixels"]={"decision":"REUSE_EXACT_BYTES","workload_header_sha256":binding["workload_header_sha256"]}
    decisions["expected_capture"]={"decision":"REUSE_HOST_ONLY","sha256":ORACLE}
    decisions["bitstream"]={"decision":"USE_NEW_EXPORT","sha256":NEW_BIT}
    decisions["xsa"]={"decision":"USE_NEW_EXPORT","sha256":NEW_XSA}
    new_binding=json.loads(json.dumps(binding))
    new_binding["outer_sha256"]["bitstream"]=NEW_BIT
    require(canonical_digest(new_binding)!=canonical_digest(binding),"binding must change")
    decisions["bl31"]={"decision":"REBUILD_BINDING","old_sha256":inv["artifacts"]["bl31.elf"]["sha256"],
                       "new_binding_sha256":canonical_digest(new_binding)}
    for name in ("payload_inventory","xsdb_loader","offline_cold_gate","physical_attempt_guard"):
        decisions[name]={"decision":"REGENERATE_AND_QUALIFY"}
    return {"hardware":hardware,"components":decisions,"old_binding_sha256":canonical_digest(binding),
            "candidate_binding":new_binding,"candidate_binding_sha256":canonical_digest(new_binding),
            "accepted_exchanges_per_live":96,"historical_guards_to_preserve":16}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("export","pack","replay","out"):
        ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args()
    out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    require(not a.out.is_symlink() and out.parent==base and out.name.startswith("m08_option_b_track_b_rmw_compatibility_")
            and out.is_dir() and not any(out.iterdir()),"fresh M08 receipt directory")
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_authorized":False,"board_access":False,"boot_authorized":False,
            "arm_authorized":False,"physical_release":False,"rebuild_performed":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        for name in (SELF,TEST):
            raw=(ROOT/name).read_bytes()
            require(raw==subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT),"uncommitted checker")
            dest=receipt/"inputs"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        for path in (a.export,a.pack,a.replay):
            require(path.is_file() and not path.is_symlink(),"regular original input required")
        result.update(audit(a.export.read_bytes(),a.pack.read_bytes(),a.replay.read_bytes()))
        result.update(status=PASS,export_sha256=EXPORT[0],historical_pack_sha256=PACK[0],trained_replay_sha256=REPLAY)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
        # Never leave a partial reuse decision after failure.
        result.pop("components",None)
    finally:
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/ARCHIVE,"x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


if __name__=="__main__":
    raise SystemExit(main())
