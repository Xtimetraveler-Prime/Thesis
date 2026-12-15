#!/usr/bin/env python3
"""Stage exact application source overlays; no vendor build, deployment or ARM."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import m08_m085_build_tfa_review as tfa
import m08_m085_test3_tfa_native as pmu
import m08_m085_static_linux_review as linux
import m08_application_prepare_inputs as prep

ROOT=Path(__file__).resolve().parents[1]
APP_PKG="plat/xilinx/zynqmp/nps1_application"
PLATFORM_PIN="bf6ed58bba5115b3e9544bba90314276c7f6034f"

def check_checkout(path,rev,pins):
    def git(*args):
        return subprocess.check_output(["git","-C",str(path),*args])
    if git("rev-parse","HEAD").decode().strip()!=rev:
        raise ValueError("vendor revision")
    if git("status","--porcelain"):raise ValueError("require clean pinned vendor checkout")
    result={}
    for name,digest in pins.items():
        raw=git("show",rev+":"+name)
        if tfa.blob(raw)!=digest or (path/name).read_bytes()!=raw:
            raise ValueError("vendor source identity: "+name)
        result[name]=raw
    return result

def app_sip(raw):
    s=tfa.patch_sip(raw.decode("ascii"))
    # Pinned 2025.2 switch dispatches only 0x2000. Replace both old cases
    # rather than adding a generic custom FID range.
    return tfa.once(s,"\tcase SOC_SIP_SVC_CUSTOM:\n\tcase SOC_SIP_SVC64_CUSTOM:",
                    "\tcase 0xc2002001U:").encode("ascii")

def app_platform(raw):
    s=raw.decode("ascii")
    for a,b in (("#define MAX_MMAP_REGIONS\t\t8","#define MAX_MMAP_REGIONS\t\t16"),
                ("#define MAX_MMAP_REGIONS\t\t7","#define MAX_MMAP_REGIONS\t\t15"),
                ("#define MAX_XLAT_TABLES\t\t\t8","#define MAX_XLAT_TABLES\t\t\t24"),
                ("#define MAX_XLAT_TABLES\t\t\t5","#define MAX_XLAT_TABLES\t\t\t21")):
        s=tfa.once(s,a,b)
    return s.encode("ascii")

def app_ipi(raw):
    if tfa.blob(raw)!=pmu.EXTRA_PINS[pmu.IPI]:raise ValueError("IPI source identity")
    # Carry forward the accepted diagnostic correction: do not discard
    # upper response status bits. Use only SEAL/LIVE, no diagnostic proxy.
    helper=tfa.once(pmu.IPI_HELPER,"ERROR_CODE_MASK & (uint32_t)pm_ipi_buff_read",
                    "(uint32_t)pm_ipi_buff_read")
    return raw+("\n"+helper).encode()

def source(path):return (ROOT/path).read_bytes()

def kernel_overlay(workload,upstream):
    rec=json.loads((workload/"workload.json").read_text())
    hdr=(workload/"m08_application_workload.h").read_bytes()
    if rec.get("profile")!="NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY" or rec.get("physical_authorized") is not False or prep.sha(hdr)!=rec["header_sha256"]:
        raise ValueError("workload receipt")
    layout=prep.fmt.Layout(rec["hidden"],rec["lanes"],rec["trace"])
    if layout.hidden!=32 or layout.window_bytes!=rec["window"] or not 1<=rec["frames"]<=1024 or (layout.trace and rec["frames"]>16):
        raise ValueError("workload layout")
    if (rec["checkpoint_sha256"],rec["effective_weights_sha256"],rec["pool_sha256"])!=(prep.CHECKPOINT_SHA,prep.WEIGHT_SHA,prep.POOL_SHA):
        raise ValueError("frozen source identity")
    base="drivers/misc/nps1_application/"
    files={base+"m08_application_workload.h":hdr,
           base+"m08_application_native.h":source("kernel/m08_application_native.h"),
           base+"m08_application_static_owner.c":source("kernel/m08_application_static_owner.c"),
           base+"Makefile":source("kernel/Kbuild.application"),
           "drivers/misc/Makefile":upstream["drivers/misc/Makefile"]+b"\nobj-y += nps1_application/\n",
           "review/m08_application_review.dtso":source("kernel/m08_application_review.dtso"),
           "review/m085_static_review.config":source("kernel/m085_static_review.config"),
           "review/m085_console_review.config":source("kernel/m085_console_review.config"),
           "review/m08_application_console_init.c":source("kernel/m08_application_console_init.c"),
           "review/m085_linux_entry.S":source("firmware/boot/m085_linux_entry.S"),
           "review/m085_linux_entry.ld":source("firmware/boot/m085_linux_entry.ld")}
    capture=rec["frames"]*(68+int(layout.trace)*26*(layout.hidden+10)*12)
    return files,{"capture_bytes":capture,"layout":rec,"owner_enabled":False}

def tfa_overlay(binding,upstream):
    rec=json.loads((binding/"binding.json").read_text())
    m=rec["binding"]
    canonical=json.dumps(m,sort_keys=True,separators=(",",":")).encode()
    if rec["binding_sha256"]!=prep.sha(canonical) or m.get("physical_authorized") is not False or m.get("schema")!="NPS1_BOOT_BINDING_V1":
        raise ValueError("binding receipt")
    header=(binding/"m08_application_package.h").read_bytes()
    # The exact header is regenerated and checked at final package review
    # against actual payload bytes, never a user-supplied authority flag.
    if rec["binding_sha256"]=="" or not header.startswith(b"#ifndef M08_APPLICATION_PACKAGE_H\n"):
        raise ValueError("binding header")
    fw="firmware/tfa2025_2/"
    files={APP_PKG+"/"+name:source(fw+name) for name in (
        "m08_application_custom_svc.c","m08_application_provider.h","m08_application_boot_hash.h",
        "m085_lifecycle_policy.h","m085_boot_handoff.h","m085_ps_route_readback.h",
        "m085_csr_probe.h","m085_startup_qualify.h","m085_startup_qualify_platform.h","m085_hp0_xmpu.c")}
    files[APP_PKG+"/m085_hp0_xmpu.h"]=source(fw+"m085_hp0_xmpu_addr_fix.h")
    files[APP_PKG+"/m085_volatile_handoff.h"]=source("firmware/boot/m085_volatile_handoff.h")
    files[APP_PKG+"/m085_test3_lifetime.h"]=source("firmware/boot/m085_test3_lifetime.h")
    files[APP_PKG+"/custom_pkg.mk"]=source(fw+"custom_pkg.application.mk")
    files[APP_PKG+"/m08_application_package.h"]=header
    files[tfa.SIP]=app_sip(upstream[tfa.SIP])
    files[tfa.STD]=tfa.patch_std(upstream[tfa.STD].decode("ascii")).encode()
    files[tfa.SETUP]=tfa.patch_setup(upstream[tfa.SETUP].decode("ascii"),True).encode()
    files[pmu.PLATFORM]=app_platform(upstream[pmu.PLATFORM])
    files[pmu.IPI]=app_ipi(upstream[pmu.IPI])
    return files,{"binding":rec,"custom_pkg_path":APP_PKG,"arm_enabled_in_candidate":True}

def write_overlay(out,files,meta):
    out.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():
        path=out/"overlay"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    record={"status":"APPLICATION_NATIVE_SOURCE_OVERLAY_ONLY","native_built":False,
            "board_access":False,"physical_authorized":False,"metadata":meta,
            "files":{name:hashlib.sha256(data).hexdigest() for name,data in sorted(files.items())}}
    (out/"receipt.json").write_text(json.dumps(record,indent=2)+"\n")
    print("M08_APPLICATION_NATIVE_SOURCE_OVERLAY_ONLY")

def main():
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest="kind",required=True)
    for kind,receipt in (("kernel","workload"),("tfa","binding")):
        sub=subs.add_parser(kind)
        for name in ("vendor","out",receipt):sub.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if a.kind=="kernel":
        upstream=check_checkout(a.vendor,linux.REV,linux.PINS)
        files,meta=kernel_overlay(a.workload,upstream)
    else:
        upstream=check_checkout(a.vendor,tfa.REV,{**tfa.PINS,**pmu.EXTRA_PINS,pmu.PLATFORM:PLATFORM_PIN})
        files,meta=tfa_overlay(a.binding,upstream)
    write_overlay(a.out,files,meta)
if __name__=="__main__":main()
