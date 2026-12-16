#!/usr/bin/env python3
"""Admit the exact accepted population Linux; reuse only reviewed boot hardware."""
import json
import re
from pathlib import Path
import m08_option_b_track_a_tfa_native as n
import m08_option_b_stage_population as stage
import m08_option_b_prepare_package as pkg
import m08_option_b_track_a_capture_review as cap

q=n.q
LINUX_SHA="6891980a616f3765bc3faab39e551363368f2c521defe21205c29a4f344fb6b9"
LINUX_REV="670be9be99cd2258173ee081955d5907af03a307"
LINUX_BYTES=6951297
LINUX_ARCHIVE="original_option_b_population_linux_build.tar.gz"
HEADER_SHA="c16fe214df13a20c873a757499288e501914d2414435bd9d0e7d82d404a68f79"
WEIGHT_SHA="702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781"
HEADER_PATH="effective/drivers/misc/nbo1_option_b/m08_option_b_workload.h"
INPUTS=("scripts/m08_option_b_build_population_linux.py",*stage.INPUTS)
PINS={"Image":("69cf835bc47952ff94da369cd159fde2b26fbf7407076fb160906bfab17da08e",5435400),
      "linux_Image_padded.bin":("5579c7de4ae268ba1ce6df3b3825ddf796c1f98ca9ac9bd64cc38258851cda0c",6094848),
      "application_disabled.dtb":("1251c916246316bd22efed92fe0d00494f41db4db1292d702dfc44662aedaaf1",46070),
      "initramfs.cpio":("055a182db295499a1ba75ac70c51365e2bb468d0792eddb33571eed0364e48a3",3316),
      "bl33.bin":("e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb",152),
      "bl33.elf":("8d95d7daf923fd70f3a1bdf3f67fe774b8f8247fe53ca881fa58cc809d4169b2",66248)}


def workload(d):
    h=q.exact(d[HEADER_PATH],HEADER_SHA,"population workload header",4179511)
    w=cap.array(h,b"app_weight_image")
    p=cap.array(h,b"app_pixels")
    q.exact(w,WEIGHT_SHA,"population weights",26112)
    q.exact(p,pkg.POOL_SHA,"original population",802816)
    if h!=pkg.header(32,0,0,1024,w,p):
        raise ValueError("population header reconstruction")
    expected=dict(status="M08_OPTION_B_INPUT_PACKAGE_REVIEW_ONLY",hidden=32,lanes=16,
        trace=0,first=0,frames=1024,pool_sha256=pkg.POOL_SHA,pixels_sha256=pkg.POOL_SHA,
        weight_sha256=WEIGHT_SHA,weight_bytes=26112,image_sha256=list(pkg.m.PINS[32]),
        header_sha256=HEADER_SHA,reservation_bytes=1048576,physical_authorized=False,boot_package=False)
    if json.loads(d["workload.json"])!=expected:
        raise ValueError("population workload manifest")
    return expected


def accepted(raw,rev):
    d=q.records(q.exact(raw,LINUX_SHA,"accepted population Linux",LINUX_BYTES))
    if len(d)!=84 or d["owner_revision.txt"].decode().strip()!=LINUX_REV:
        raise ValueError("population receipt identity")
    n.fs.b.ex.verify_sources(d,INPUTS,LINUX_REV,rev)
    w=workload(d)
    r=json.loads(d["result.json"])
    if (r.get("status")!="M08_OPTION_B_POPULATION_LINUX_BUILD_ONLY_PASS" or "error" in r or
        r.get("linux_built") is not True or any(r.get(k) is not False for k in
        ("physical_authorized","board_access","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built")) or
        r.get("layout")!=dict(capture_bytes=86016,trace_cap=1,trace_mode=0,
        timing="LINUX_KTIME_GET_RAW_NS",layout=w,owner_enabled=False)):
        raise ValueError("population Linux result scope")
    for name,(digest,size) in PINS.items():q.exact(d[name],digest,name,size)
    if d["linux_Image_padded.bin"]!=d["Image"]+bytes(6094848-len(d["Image"])):
        raise ValueError("population Image padding")
    if (stage.check_symbols(d["owner_readelf.txt"].decode(),32)!=json.loads(d["owner_symbols.json"])
        or b"trace_rows" in d["vmlinux_readelf.txt"]):
        raise ValueError("population symbol extent")
    n.fs.b.linux.validate_dt(d["application_disabled.dtb"])
    return d


def combine(protected,bit,base,linux,path):
    """Keep original hardware intact; bind the new Linux and its exact DT."""
    _,rates,_=n.fs.recover(protected["accepted_original_boot_inputs.tar.gz"],q.current_revision())
    for name in ("protected_fsbl.elf","accepted_test3_pmufw.elf"):
        if name not in protected:raise ValueError("missing hardware "+name)
    d={name:protected[name] for name in ("protected_fsbl.elf","accepted_test3_pmufw.elf")}
    for name in ("Image","linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf","workload.json"):
        d[name]=linux[name]
    d["m08_option_b_workload.h"]=linux[HEADER_PATH]
    disabled,_,_=n.fs.b.final_dt(linux["application_disabled.dtb"],
        path.with_name("application_console_disabled.dtb"),d["initramfs.cpio"],rates)
    d["application_console_disabled.dtb"]=disabled
    dt,mem,res=n.enabled_dt(disabled,path)
    plan=n.fs.b.layout(d["Image"],dt,d["initramfs.cpio"])
    if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=len(d["linux_Image_padded.bin"]):
        raise ValueError("population kernel extent")
    used=dict(kernel=(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
        dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
    n.fs.b.validate_ranges(used,mem,res)
    n.fs.b.validate_ranges({k:(lo,(hi+4095)&~4095) for k,(lo,hi) in used.items()},mem,res)
    plan["dma_reserved"]=list(n.fs.b.linux.WINDOW)
    d["application_candidate.dtb"]=dt
    payloads={k:d[v] for k,v in n.PAYLOADS.items()}
    outer=dict(bitstream=q.sha(bit),pmu=q.sha(d["accepted_test3_pmufw.elf"]),fsbl=q.sha(d["protected_fsbl.elf"]))
    if outer!=dict(bitstream=n.fs.b.BIT_SHA,pmu=n.fs.prior.PMU_SHA,fsbl=n.FSBL_SHA):
        raise ValueError("population outer identities")
    header,binding,digest=n.package_header(payloads,outer,HEADER_SHA)
    # Binding trace is hardware capability, NOT runtime mode. Exact Linux
    # hash binds the trace-off 1024-frame execution and its timing contract.
    return d,header,binding,digest,dict(plan=plan,used=used,memory=mem,reserved=res)
