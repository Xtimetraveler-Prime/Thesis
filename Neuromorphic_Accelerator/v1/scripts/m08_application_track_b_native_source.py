#!/usr/bin/env python3
"""Track B native geometry source staging only; never builds or releases hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import m08_application_track_b_source as b

ROOT=Path(__file__).resolve().parents[1]
TOP="rtl/m08/m08_application_native_pspl_top.v"
OWNER="kernel/m08_application_static_owner.c"
RPC="rtl/m08/tb_m08_application_host_rpc.sv"
RTL_PINS={
    TOP:"955087cf5256730b21087221fc6992f8a6749274",
    "rtl/m08/m08_application_hpm_control.v":"ba4579eb519ff51b2ca6c4b479b8a3aa20fe282e",
    "rtl/m08/m08_application_secure_authority.v":"f55655d71b9ea1266b2c750d33d1889b4ec9d0e9",
    "rtl/m08/m08_application_control.v":"2e4adeae3b87c4b537f1f145eb0dae6ee0b382b1",
    "rtl/m08/m08_application_bulk_transport.v":"92aa5c5622b6fe75d4bfeb41d9f12554401c841a",
    "rtl/m08/m08_application_resident_scheduler.v":"69f6cdfbd1a9c99689a30ebf97f984c7b8ee9fee",
    "rtl/m08/m08_m085_normal_control_bridge.v":"f780f812b6d4149285b5c1872ed8306bbd13caaf",
    "rtl/m08/m08_m085_axi128_retained_page_engine.v":"dc00c10a66058b6c1ba9d3d41426475d27f10d69",
    "rtl/m08/m08_m085_axi_retained_observer.v":"43e4ede8fbc7cccd5de87fcc2ec3422bfe907303",
    "rtl/m08/m08_m085_ps_reset_observe.v":"99082ba72ee914279315c5cbb02ea0aefdb5ff2b",
    "rtl/m08_d3c_fabric_por.v":"6815ea4473b425e523786d7902c13b733a3c22ac",
}
PINS={**RTL_PINS,OWNER:"ee32b5339fef6f18b3b292f148fa29e871639d99",
      "kernel/m08_application_native.h":"236e5c1d0bd40e57321c65600d62eacb705e7ef8",
      "firmware/tfa2025_2/m08_application_provider.h":"31ffa1faa8037644cd9ef171ad4727acb573170f",
      "firmware/tfa2025_2/m08_application_custom_svc.c":"13ea214d9f9bed82d737234bc078cf4f41201d57",
      "scripts/m08_application_prepare_inputs.py":"310eac98b8ec9d23966dc8d7daa1c79a9657b969",
      "scripts/m08_application_native_route.tcl":"1540810e7345f82e896780392c9b16f0466fd9c5",
      RPC:"3c0fd575cfd80af4970e29aa35f19d99a188d979"}
HEADER_SHA="c45d03a4cd3587bda61e606e51e83945a8809887d4d8ef81fa55d35d31b51473"
SELECTED_SHA="74a5c4eac870107b623652c0310e905054207cc92702e54d6415ad60da6a262a"
BASE=0x7fe00000
RESERVATION=0x100000
DEADLINE_MS=5000


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def checked(path,raw):
    if path not in PINS or blob(raw)!=PINS[path]:
        raise ValueError("original source identity: "+path)
    return raw


def replace(s,old,new):
    if s.count(old)!=1:
        raise ValueError("source anchor extent: "+old)
    return s.replace(old,new,1)


def top_name(trace):
    if type(trace) is not bool:
        raise ValueError("trace profile")
    return "m08_application_track_b_"+("trace" if trace else "live")+"_pspl_top"


def derive_top(raw,trace):
    s=checked(TOP,raw).decode("ascii")
    name=top_name(trace)
    s=replace(s,"// NPS1 Track A native route candidate. Default deny; explicit native build enable only.",
              "// NPS1 Track B source candidate. Default deny; no native or physical release.")
    s=replace(s,"module m08_application_native_pspl_top #(","module "+name+" #(")
    return replace(s,".HIDDEN(32),.LANES(8),.TRACE(1),",
                   f".HIDDEN(1000),.LANES(8),.TRACE({int(trace)}),").encode("ascii")


def derive_owner(raw,trace):
    top_name(trace)
    s=checked(OWNER,raw).decode("ascii")
    s=replace(s,"static_assert(APP_TRACE<=1 && (!APP_TRACE || APP_FRAMES<=16));",
              f"static_assert(APP_HIDDEN==1000 && APP_LANES==8 && APP_TRACE=={int(trace)});\n"
              "static_assert(APP_TRACE<=1 && (!APP_TRACE || APP_FRAMES<=16));")
    s=replace(s,"#include <linux/of_reserved_mem.h>",
              "#include <linux/of_reserved_mem.h>\n#include <linux/sched.h>")
    s=replace(s,"#define APP_FRAME_BYTES (17U*4U+APP_TRACE*26U*(APP_HIDDEN+10)*APP_ROW_BYTES)",
              "#define APP_CAPTURE_DATA (17U*4U+APP_TRACE*26U*(APP_HIDDEN+10)*APP_ROW_BYTES)\n"
              "#define APP_FRAME_BYTES (APP_CAPTURE_DATA+16U)")
    s=replace(s,"    for(i=0;i<APP_FRAMES;i++){\n        /* Absolute per-image deadline",
              "    for(i=0;i<APP_FRAMES;i++){\n"
              "        u64 begin_ns=ktime_get_raw_ns(),end_ns;\n"
              "        u8 *timing=capture+i*APP_FRAME_BYTES+APP_CAPTURE_DATA;\n"
              "        /* Absolute per-image deadline")
    s=replace(s,"        app_capture(i,&r);\n    }",
              "        app_capture(i,&r);\n"
              "        end_ns=ktime_get_raw_ns();\n"
              "        if(end_ns<=begin_ns || app_expired(NULL))goto done;\n"
              "        na_put(timing,(u32)begin_ns);na_put(timing+4,(u32)(begin_ns>>32));\n"
              "        na_put(timing+8,(u32)end_ns);na_put(timing+12,(u32)(end_ns>>32));\n"
              "        /* Outside service interval; no warm rearm or release. */\n"
              "        cond_resched();\n    }")
    return s.encode("ascii")


def plan(trace,frames):
    name=top_name(trace)
    if type(frames) is not int or not 1<=frames<=(16 if trace else 1024):
        raise ValueError("frame scope")
    layout,traffic=b.geometry(trace)
    window=layout.window_bytes
    if BASE%RESERVATION or BASE+RESERVATION!=0x7ff00000 or window>RESERVATION:
        raise ValueError("reservation geometry")
    reads=traffic["reads_per_frame"]*frames
    writes=traffic["writes_per_frame"]*frames
    if max(reads,writes,256*(reads+writes))>=1<<32:
        raise ValueError("counter rollover")
    capture=68+int(trace)*26*1010*12+16
    return dict(top=name,frames=frames,trace=trace,hidden=1000,lanes=8,
        expected_binding=dict(hidden=1000,lanes=8,trace=int(trace),window=window,
                              base=BASE,reservation=RESERVATION),
        secure_geometry_word=(1000<<16)|(8<<8)|int(trace),normal_abi=0x10000,
        transport=dict(ingress_slots=254,result_slots=127,first_result_slot=254,
                       last_result_slot=380,unused_config_slot=253,
                       ingress_end=BASE+254*256,window_end=BASE+window,
                       reservation_end=BASE+RESERVATION,untouched_tail=RESERVATION-window,
                       **traffic),
        counters=dict(reads=reads,writes=writes,axi_bytes=256*(reads+writes)),
        memory=dict(weight_bytes=3176000,record_bytes=32320,pixel_bytes=784*frames,
                    immutable_array_bytes=3176000+32320+784*frames,
                    capture_bytes=capture*frames,capture_frame_bytes=capture,
                    trace_workspace_bytes=(26*1010 if trace else 1)*12,
                    boot_regions={"bl31":[0,0x200000],"image":[0x02000000,0x06000000],
                                  "dtb":[0x06000000,0x06200000],"initrd":[0x06200000,0x08000000],
                                  "bl33":[0x08000000,0x08100000],"dma":[BASE,BASE+RESERVATION]},
                    actual_linked_image_reviewed=False),
        deadline=dict(arm_init_ms=DEADLINE_MS,per_image_ms=DEADLINE_MS,
                      poll_limit_per_command=1000000,service_budget_ms=frames*DEADLINE_MS,
                      service_budget_is_not_measured_or_session_timeout=True,
                      physical_deadline_qualified=False),
        lifetime=dict(required_exchanges_per_live=96,service_live_calls_per_frame=109,
                      coalescing=False,physical_lifetime_qualified=False),
        native_route=False,firmware_binding=False,physical_authorized=False)


def image_extent(raw):
    """Check only a future raw ARM64 Image runtime footprint; DT/LOAD review separate."""
    if len(raw)<64 or raw[56:60]!=b"ARM\x64":
        raise ValueError("ARM64 Image identity")
    offset,size,flags=struct.unpack_from("<QQQ",raw,8)
    if offset!=0 or flags&1 or size<len(raw) or size>0x04000000:
        raise ValueError("Image runtime extent/fixed entry")
    return [0x02000000,0x02000000+size]


def verify_admission_record(r):
    _,g=b.geometry(False)
    expected=dict(profile="NPS1_TRACK_B_ORIGINAL_INPUTS_SOURCE_ONLY",
        checkpoint_sha256=b.CHECKPOINT_SHA,effective_weights_sha256=b.WEIGHT_SHA,
        freeze_sha256=b.FREEZE_SHA,pool_sha256=b.POOL_SHA,
        comparison_only_oracle_sha256=b.ORACLE_SHA,first=0,frames=3,hidden=1000,lanes=8,
        trace=False,window=97536,bounds={"hidden_sum":[-2078,1762],"readout_sum":[-1849,1237]},
        geometry=g,selected_pixels_sha256=SELECTED_SHA,header_sha256=HEADER_SHA,
        trained_rtl_parity=False,physical_authorized=False)
    if json.dumps(r,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError("owner-admitted three-frame workload identity")
    return r


def read_admission(path):
    if path.is_symlink() or not path.is_dir():
        raise ValueError("original admission directory")
    meta=path/"workload.json"
    if meta.is_symlink() or not meta.is_file():
        raise ValueError("original admission metadata")
    record=verify_admission_record(json.loads(meta.read_bytes()))
    b.pinned(path/"m08_application_workload.h",HEADER_SHA)
    return record


def source_files(trace):
    raw={path:checked(path,(ROOT/path).read_bytes()) for path in PINS}
    files={path:raw[path] for path in RTL_PINS if path!=TOP}
    files["rtl/m08/"+top_name(trace)+".v"]=derive_top(raw[TOP],trace)
    files[OWNER]=derive_owner(raw[OWNER],trace)
    files["kernel/m08_application_native.h"]=raw["kernel/m08_application_native.h"]
    return files


def stage(admission,out):
    record=read_admission(admission)
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    if out.resolve().is_relative_to(admission.resolve()):
        raise ValueError("output inside original admission")
    profiles={}
    contents={}
    for name,trace,frames in (("trace_on",True,1),("trace_off",False,3)):
        files=source_files(trace)
        profiles[name]=dict(plan(trace,frames),files={path:b.sha(raw) for path,raw in files.items()})
        contents.update({name+"/"+path:raw for path,raw in files.items()})
    manifest=dict(status="M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY",
                  original_admission_header_sha256=record["header_sha256"],
                  original_git_blobs=PINS,profiles=profiles,
                  native_route=False,firmware_binding=False,physical_authorized=False)
    out.mkdir(exist_ok=False)
    for name,raw in contents.items():
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:f.write(raw)
    with (out/"manifest.json").open("x") as f:json.dump(manifest,f,indent=2);f.write("\n")
    return manifest


def rpc_fixture(raw,trace):
    """Test only: run the existing RPC BFM through the actual native boundary."""
    s=checked(RPC,raw).decode("ascii")
    s=replace(s,"BASE=64'h10000","BASE=64'h7fe00000")
    s=replace(s,"SECURE_USER=16'h0040","SECURE_USER=16'h0080")
    for name in ("awid","arid","bid","rid"):
        s=replace(s,"wire [0:0] m_axi_"+name+";","wire [5:0] m_axi_"+name+";")
    start=s.index("    m08_application_hpm_control #(")
    end=s.index("    reg [2047:0] mem",start)
    s=s[:start]+"""    wire m_axi_awuser,m_axi_aruser;
    wire [3:0] s_axi_awcache=0,s_axi_arcache=0,s_axi_awqos=0,s_axi_arqos=0;
    """+top_name(trace)+""" #(.ENABLE_APPLICATION(ENABLE)) dut(
        .operational_ok(resetn),.*);
"""+s[end:]
    s=replace(s,"        @(negedge clk);reset;grant;",
              """        @(negedge clk);reset;
        if(!ENABLE)begin
            qualify;
            if(ready || authority_live || active_generation || m_axi_awvalid || m_axi_arvalid)
                $fatal(1,"disabled native top granted authority");
            $display("M08_TRACK_B_NATIVE_TOP_DEFAULT_DENY_PASS");$finish;
        end
        grant;""")
    return s.encode("ascii")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--admission",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    if a.out.parent.resolve()!=base or not a.out.name.startswith("m08_track_b_native_source_"):
        p.error("fresh M08 evidence directory required")
    stage(a.admission,a.out)
    print("M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY PHYSICAL_AUTHORIZED=0")


if __name__=="__main__":
    main()
