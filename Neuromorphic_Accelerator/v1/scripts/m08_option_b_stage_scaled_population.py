#!/usr/bin/env python3
"""Option B native source staging, not authorization or boot."""
import json
from pathlib import Path

import m08_application_stage_native as prior
import m08_option_b_prepare_package as pkg

ROOT=prior.ROOT
APP_PKG="plat/xilinx/zynqmp/nbo1_option_b"
OWNER_BASE="drivers/misc/nbo1_option_b/"
INPUTS=("scripts/m08_option_b_stage_scaled_population.py","scripts/m08_option_b_prepare_package.py",
        "scripts/m08_application_stage_native.py","scripts/m08_application_track_b_linux.py",
        "scripts/m08_application_build_linux.py",
        "kernel/m08_application_native.h","kernel/m08_option_b_runtime.h",
        "kernel/m08_option_b_scaled_population_owner.c","kernel/m08_option_b_scaled_timed.h","kernel/Kbuild.option_b",
        "kernel/m08_option_b_review.dtso","kernel/m08_option_b_console_init.c",
        "kernel/m085_static_review.config","kernel/m085_console_review.config",
        "firmware/boot/m085_linux_entry.S","firmware/boot/m085_linux_entry.ld",
        "src/neuromorphic_accelerator_v1/m08_option_b_memory.py",
        "src/neuromorphic_accelerator_v1/m08_option_b_weights.py",
        "scripts/m08_option_b_frame_replay.py")

def source(name):return (ROOT/name).read_bytes()

def check_workload(workload,images,pool):
    # Reconstruct from the immutable admitted originals, not self-declared
    # manifest hashes. Exact Track B population, trace mode off.
    rec=json.loads((workload/"manifest.json").read_text())
    h=rec.get("hidden")
    if type(h) is not int or h != 1000:raise ValueError("population geometry")
    weights=pkg.payload(images,h)
    pixels=pkg.read_exact(pool,1024*784,pkg.POOL_SHA)
    hdr=pkg.header(h,0,0,1024,weights,pixels)
    expected=dict(status="M08_OPTION_B_INPUT_PACKAGE_REVIEW_ONLY",hidden=h,lanes=16,
        trace=0,first=0,frames=1024,pool_sha256=pkg.POOL_SHA,pixels_sha256=pkg.sha(pixels),
        weight_sha256=pkg.sha(weights),weight_bytes=len(weights),
        image_sha256=list(pkg.m.PINS[h]),header_sha256=pkg.sha(hdr),
        reservation_bytes=pkg.m.RESERVATION,physical_authorized=False,boot_package=False)
    if rec!=expected:raise ValueError("exact population manifest mismatch")
    for name,data in (("weight_image.bin",weights),("m08_option_b_workload.h",hdr)):
        path=workload/name
        if path.is_symlink() or path.read_bytes()!=data:raise ValueError("exact population "+name)
    return hdr,expected

def kernel_overlay(workload,images,pool,upstream):
    hdr,rec=check_workload(workload,images,pool)
    base=OWNER_BASE
    files={base+"m08_option_b_workload.h":hdr,
           base+"m08_application_native.h":source("kernel/m08_application_native.h"),
           base+"m08_option_b_runtime.h":source("kernel/m08_option_b_runtime.h"),
           base+"m08_option_b_static_owner.c":source("kernel/m08_option_b_scaled_population_owner.c"),
           base+"m08_option_b_scaled_timed.h":source("kernel/m08_option_b_scaled_timed.h"),
           base+"Makefile":source("kernel/Kbuild.option_b"),
           "drivers/misc/Makefile":upstream["drivers/misc/Makefile"]+b"\nobj-y += nbo1_option_b/\n",
           "review/m08_option_b_review.dtso":source("kernel/m08_option_b_review.dtso"),
           "review/m085_static_review.config":source("kernel/m085_static_review.config"),
           "review/m085_console_review.config":source("kernel/m085_console_review.config"),
           "review/m08_option_b_console_init.c":source("kernel/m08_option_b_console_init.c"),
           "review/m085_linux_entry.S":source("firmware/boot/m085_linux_entry.S"),
           "review/m085_linux_entry.ld":source("firmware/boot/m085_linux_entry.ld")}
    return files,dict(capture_bytes=84*1024,trace_cap=1,trace_mode=0,
                      timing="LINUX_KTIME_GET_RAW_NS",
                      layout=rec,owner_enabled=False)

def app_sip(raw):
    # Preserve the exact prior dispatcher and its lifecycle guards. Change
    # only the one admitted FID; no generic custom service alias.
    patched=prior.app_sip(raw)
    old=b"\tcase 0xc2002001U:"
    if patched.count(old)!=1:raise ValueError("exact dispatch case")
    return patched.replace(old,b"\tcase 0xc2002002U:",1)

def check_symbols(text,hidden):
    if hidden!=1000:raise ValueError("population geometry")
    expected={"app_weight_image":806656,"app_pixels":802816,"capture":86016}
    actual={}
    for line in text.splitlines():
        a=line.split()
        if len(a)==8 and a[0].endswith(":") and a[3]=="OBJECT" and a[7]=="trace_rows":
            raise ValueError("population trace storage present")
        if len(a)==8 and a[0].endswith(":") and a[3]=="OBJECT" and a[7] in expected:
            if a[7] in actual or a[6] in ("UND","ABS"):raise ValueError("owner object identity")
            actual[a[7]]=int(a[2],16 if a[2].startswith("0x") else 10)
    if actual!=expected:raise ValueError("owner object extent mismatch: "+str(actual))
    return actual
