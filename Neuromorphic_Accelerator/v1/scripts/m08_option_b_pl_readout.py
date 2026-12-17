#!/usr/bin/env python3
"""Guarded read-only PL snapshot candidate: PC-only real CSR/HPM replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import m08_option_b_pl_profile as p

PINS={
    "m08_option_b_frame_control.v": "83bf69ac2137d3e0ab0fdad03fe9b3395970f22e",
    "m08_option_b_hpm_control.v": "e68c03ecd0b84fdf213d525b94623de9fa8bf411",
    "tb_m08_option_b_hpm_control.sv": "f0bec091aa9baa351d1cc7620ddb0bef1e7a34f9",
    "tb_m08_option_b_status.sv": "345201042bb0d4355c4b65547f203d38bdf53709",
    "m08_m085_normal_control_bridge.v": "f780f812b6d4149285b5c1872ed8306bbd13caaf",
    "m08_option_b_secure_authority.v": "bd9c97cad2adc41f1bca0cc1409258a87a27e774",
    "m08_option_b_read_observer.v": "c936dd661adbf288f417dbe5ff7dfd68e1474b31",
    "m08_option_b_native_pspl_top.v": "c3d584200f2c50644ddc486098d8221df187efd4"
}
ACCEPTED={
    "m08_option_b_accumulator.v": "73d8097eb584383f620e34baf609e9f259fc3894236fa59c077a28eba470f83c",
    "m08_option_b_tick_engine.v": "f82d049ed3508e1e0d68c6095ff058baaa0fb967de15f566003bcc6de822d025",
    "m08_option_b_frame_engine.v": "dd892421a2dfc285cb332dc8bc66dc61190c1c92ef650c2f778d2a0f7caf3270",
    "m08_option_b_burst_frame.v": "e856dc5c938e902ac02abdbe97af692789cb96bde12d9b0555b07cc95d54738e",
    "m08_option_b_axi_frame.v": "3aef2e7dfa0110fd72a6349645881fe0f8af3946e4ddb2523c05df204facba48",
    "m08_option_b_weight_reader.v": "f780bc91724585cbbe6ad603525ad29fe9702109601d23b4734934c8057f7fa8",
    "m08_option_b_burst_buffer.v": "433af4a1872f1f6423cdebd4d050c7a380eace0c9e47cf02962c8740a697f133",
    "m08_option_b_axi_read.v": "039fa7c344ddb7bd12f1399e56f60769acc6cef417eba949462b806b0b2e4794",
    "m08_application_lif24.v": "bee4a40d59b2f4b7d443f8c5d25a3fc293a5751b307a1d264add096359b08982",
    "tb_m08_option_b_axi_frame.sv": "0c5e378b438dc3aae27982cd8a9e1aed82e4dcdef2fe70500afb4e8c319cb4d0",
    "m08_option_b_pl_profile.v": "f836ffd96990590333645d1c79875ea264fe8d34d72d62b2e9557703204baf81",
    "tb_m08_option_b_pl_profile.sv": "dd424b1c4397cdf505fb408e7be73e0ab75d1c4c2d0629c419964ad447a9de97"
}
EDITS={
    "m08_option_b_frame_control.v": [
        [
            "    input wire clk,retention_resetn,authority_live,engine_fault,\n",
            "    input wire profile_valid,profile_error,\n    input wire [31:0] profile_epoch,\n    input wire [991:0] profile_counts,\n    input wire clk,retention_resetn,authority_live,engine_fault,\n"
        ],
        [
            "    wire header_ready=",
            "    reg profile_pending,profile_allowed;\n    reg [31:0] profile_word,profile_request_epoch;\n    wire profile_address=s_axi_araddr==12'h180 ||\n        (s_axi_araddr>=12'h184 && s_axi_araddr<=12'h1fc && s_axi_araddr[1:0]==0);\n    wire profile_live=live && engine_result && !result_ready &&\n        profile_valid && !profile_error && profile_epoch!=0 && profile_epoch==result_frame;\n    // The enclosing reviewed-master bridge serializes transactions.\n    // Also deny concurrent writes at this endpoint before offering data.\n    wire profile_safe=profile_live && !aw_pending && !w_pending &&\n        !s_axi_awvalid && !s_axi_wvalid;\n    wire header_ready="
        ],
        [
            "!s_axi_rvalid&&!status_pending;",
            "!s_axi_rvalid&&!status_pending&&!profile_pending;"
        ],
        [
            "            status_pending<=0;status_allowed<=0;status_snapshot<=0;",
            "            status_pending<=0;status_allowed<=0;status_snapshot<=0;\n            profile_pending<=0;profile_allowed<=0;profile_word<=0;profile_request_epoch<=0;"
        ],
        [
            "            if(status_pending)begin",
            "            if(profile_pending)begin\n                profile_pending<=0;profile_allowed<=0;\n                s_axi_rvalid<=1;trace_response<=0;\n                if(profile_allowed && profile_safe && profile_epoch==profile_request_epoch)begin\n                    s_axi_rresp<=0;s_axi_rdata<=profile_word;\n                end else begin s_axi_rresp<=3;s_axi_rdata<=0;end\n                profile_word<=0;profile_request_epoch<=0;\n            end else if(s_axi_arvalid&&s_axi_arready&&profile_address)begin\n                profile_pending<=1;\n                profile_allowed<=profile_safe&&s_axi_arprot==3'b011;\n                profile_request_epoch<=profile_safe&&s_axi_arprot==3'b011 ? profile_epoch : 0;\n                profile_word<=0;\n                if(profile_safe&&s_axi_arprot==3'b011)\n                    if(s_axi_araddr==12'h180)profile_word<=profile_epoch;\n                    else profile_word<=profile_counts[8*(s_axi_araddr-12'h184)+:32];\n            end else if(status_pending)begin"
        ],
        [
            "12'h004:s_axi_rdata<=32'h00010000;",
            "12'h004:s_axi_rdata<=32'h00020000;"
        ]
    ],
    "m08_option_b_hpm_control.v": [
        [
            "    m08_option_b_frame_control #",
            "    wire profile_valid,profile_error;\n    wire [31:0] profile_epoch;\n    wire [991:0] profile_counts;\n    m08_option_b_frame_control #"
        ],
        [
            "        .clk(clk),.retention_resetn(retention_resetn),.authority_live(permit),\n",
            "        .profile_valid(profile_valid),.profile_error(profile_error),\n        .profile_epoch(profile_epoch),.profile_counts(profile_counts),\n        .clk(clk),.retention_resetn(retention_resetn),.authority_live(permit),\n"
        ],
        [
            "        .clk(clk),.cold_resetn(retention_resetn),.permit(permit),\n",
            "        .profile_valid(profile_valid),.profile_error(profile_error),\n        .profile_epoch(profile_epoch),.profile_counts(profile_counts),\n        .clk(clk),.cold_resetn(retention_resetn),.permit(permit),\n"
        ]
    ],
    "tb_m08_option_b_hpm_control.sv": [
        [
            "    task finish_result;",
            "    integer profile_i,profile_sum,profile_total;\n    reg [991:0] profile_saved;\n    task profile_readout;\n        begin\n            // First status read gives the passive observer time to capture.\n            normal_read(12'h180,1);\n            if(!dut.profile_valid||dut.profile_error||dut.profile_epoch!=1)$fatal(1,\"profile identity\");\n            profile_saved=dut.profile_counts;\n            profile_total=profile_saved[31:0];profile_sum=0;\n            for(profile_i=0;profile_i<31;profile_i=profile_i+1)begin\n                normal_read(12'h184+4*profile_i,profile_saved[32*profile_i+:32]);\n                if(profile_i>=1&&profile_i<=18)profile_sum=profile_sum+profile_saved[32*profile_i+:32];\n                if(dut.profile_counts!==profile_saved||!dut.profile_valid)$fatal(1,\"snapshot changed\");\n            end\n            if(profile_total<=0||profile_total!=profile_sum||\n               profile_saved[32*2+:32]!=25||profile_saved[32*4+:32]!=HG+1||\n               profile_saved[32*6+:32]!=26*(HG+1)||\n               profile_saved[32*19+:32]!=actual_r||\n               profile_saved[32*21+:32]!=actual_ar||\n               profile_saved[32*23+:32]!=actual_r||\n               profile_saved[32*28+:32]!=1||\n               profile_saved[32*29+:32]!=HIDDEN||\n               profile_saved[32*30+:32]!=26)$fatal(1,\"profile conservation\");\n            normal_read(12'h180,1);\n            read_word(NORMAL+40'h184,SECURE_USER,3'b011,0,3);\n            read_word(NORMAL+40'h184,NORMAL_USER,3'b001,0,3);\n            read_word(NORMAL+40'h200,NORMAL_USER,3'b011,0,3);\n            read_word(NORMAL+40'h185,NORMAL_USER,3'b011,0,3);\n            if(!result_valid||fault||dut.profile_counts!==profile_saved)$fatal(1,\"readout perturbed result\");\n            $display(\"M08_OPTION_B_PROFILE_HPM_READOUT_PASS hidden=%0d words=31 total=%0d\",HIDDEN,profile_total);\n        end\n    endtask\n    task finish_result;"
        ],
        [
            "            normal_write(12'h07c,1,0);cycle;",
            "            profile_readout();\n            normal_write(12'h07c,1,0);cycle;\n            read_word(NORMAL+40'h180,NORMAL_USER,3'b011,0,3);\n            read_word(NORMAL+40'h184,NORMAL_USER,3'b011,0,3);"
        ],
        [
            "            normal_read(12,SIZE);normal_read(16,1);",
            "            normal_read(12,SIZE);normal_read(16,1);\n            normal_read(4,32'h00020000);\n            read_word(NORMAL+40'h180,NORMAL_USER,3'b011,0,3);"
        ],
        [
            "        cases=cases+1;\n        if(!ENABLE)",
            "        read_word(NORMAL+40'h180,NORMAL_USER,3'b011,0,3);\n        cases=cases+1;\n        if(!ENABLE)"
        ]
    ],
    "tb_m08_option_b_status.sv": [
        [
            "    integer cases=0;",
            "    reg profile_valid=0,profile_error=0;\n    reg [31:0] profile_epoch=1;\n    reg [991:0] profile_counts=0;\n    integer cases=0,profile_cases=0;\n    task profile_setup;\n        begin\n            cold();engine_result=1;result_frame=1;\n            profile_valid=1;profile_error=0;profile_epoch=1;\n            profile_counts=0;profile_counts[31:0]=32'h12345678;\n            profile_counts[991:960]=32'h87654321;\n        end\n    endtask\n    task profile_capture(input [11:0] addr,input [2:0] prot);\n        begin\n            s_axi_araddr=addr;s_axi_arprot=prot;s_axi_arvalid=1;#1;\n            if(!s_axi_arready)$fatal(1,\"profile AR\");\n            step;s_axi_arvalid=0;#1;\n            if(s_axi_rvalid||s_axi_arready||!dut.profile_pending)$fatal(1,\"profile capture\");\n        end\n    endtask\n    task profile_retire(input [1:0] resp,input [31:0] data);\n        begin\n            step;check_response(resp,data);\n            repeat(2)begin step;check_response(resp,data);end\n            s_axi_rready=1;step;s_axi_rready=0;#1;\n            if(s_axi_rvalid||!s_axi_arready||dut.profile_pending)$fatal(1,\"profile retire\");\n            profile_cases=profile_cases+1;\n        end\n    endtask"
        ],
        [
            "        $finish;",
            "        profile_setup();profile_capture(12'h180,3'b011);profile_retire(0,1);\n        profile_setup();profile_capture(12'h184,3'b011);profile_retire(0,32'h12345678);\n        profile_setup();profile_capture(12'h1fc,3'b011);profile_retire(0,32'h87654321);\n        profile_setup();profile_valid=0;profile_capture(12'h184,3'b011);profile_valid=1;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);profile_error=1;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);authority_live=0;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);engine_fault=1;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);engine_result=0;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);profile_epoch=2;result_frame=2;profile_retire(3,0);\n        profile_setup();profile_epoch=2;profile_capture(12'h184,3'b011);profile_epoch=1;profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b001);profile_retire(3,0);\n        profile_setup();profile_capture(12'h184,3'b011);s_axi_awvalid=1;s_axi_awaddr=12'h07c;\n        s_axi_wvalid=1;s_axi_wdata=1;step;s_axi_awvalid=0;s_axi_wvalid=0;check_response(3,0);\n        s_axi_rready=1;step;s_axi_rready=0;profile_cases=profile_cases+1;\n        if(profile_cases!=12)$fatal(1,\"profile coverage\");\n        $display(\"M08_OPTION_B_PROFILE_CSR_PASS hidden=%0d cases=%0d\",HIDDEN,profile_cases);\n        $finish;"
        ]
    ]
}
ABI=0x00020000

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def sources(root=p.RTL):
    data={name:p.project(name,root).encode("ascii") for name in p.PINS}
    for name in (p.MON,p.UNIT):data[name]=(root/name).read_bytes()
    p.need({n:sha(b) for n,b in data.items()}==ACCEPTED,"owner-verified projection drift")
    for name,identity in PINS.items():
        raw=(root/name).read_bytes()
        p.need(p.blob(raw)==identity,"guarded source drift: "+name)
        s=raw.decode("ascii")
        for a,b in EDITS.get(name,[]):
            p.need(s.count(a)==1,"guarded anchor: "+name);s=s.replace(a,b)
        restored=s
        for a,b in reversed(EDITS.get(name,[])):
            p.need(restored.count(b)==1,"guarded reverse anchor");restored=restored.replace(b,a)
        p.need(restored.encode("ascii")==raw,"guarded source mismatch")
        data[name]=s.encode("ascii")
    return data

def stage(out):
    p.need(out.is_absolute() and not out.resolve().is_relative_to(p.ROOT.parents[1]),"external directory required")
    data=sources()
    out.mkdir(exist_ok=False)
    for n,b in data.items():(out/n).write_bytes(b)
    return {n:sha(b) for n,b in data.items()}

def replay():
    p.simulator()
    result=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"candidate"; hashes=stage(root)
        rtl=sorted(str(root/n) for n in hashes if not n.startswith("tb_"))
        def run(top,params,files,markers,timeout):
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s",top,*[f"-P{top}.{k}={v}" for k,v in params.items()],"-o",str(exe),*files],check=True,timeout=60)
            r=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=timeout)
            p.need(r.returncode==0 and all(m in r.stdout for m in markers),"guarded replay failure: "+r.stdout+r.stderr)
            print(r.stdout,end="")
            result.append(dict(top=top,parameters=params,stdout=r.stdout))
        for h in (32,1000):
            run("tb_m08_option_b_status",dict(HIDDEN=h),[str(root/n) for n in ("m08_option_b_frame_control.v","tb_m08_option_b_status.sv")],
                [f"M08_OPTION_B_STATUS_SNAPSHOT_PASS hidden={h} cases=8",f"M08_OPTION_B_PROFILE_CSR_PASS hidden={h} cases=12"],30)
        for h,t,en in ((32,0,0),(32,1,1),(1000,0,1)):
            markers=["M08_OPTION_B_HPM_DEFAULT_DENY_PASS"] if not en else [f"M08_OPTION_B_PROTECTED_FRAME_PASS hidden={h} trace={t} records={26*(h+10) if t else 0} cases=6",f"M08_OPTION_B_PROFILE_HPM_READOUT_PASS hidden={h} words=31"]
            run("tb_m08_option_b_hpm_control",dict(HIDDEN=h,TRACE=t,ENABLE=en),rtl+[str(root/"tb_m08_option_b_hpm_control.sv")],markers,240)
        # Unmodified native pin wrapper must elaborate with projected HPM.
        subprocess.run(["iverilog","-g2012","-s","m08_option_b_native_pspl_top","-o",str(Path(tmp)/"native"),*rtl],check=True,timeout=60)
    return dict(schema="m08-option-b-guarded-pl-readout-rtl-v1",abi=ABI,
                original_git_blobs={**p.PINS,**PINS},candidate_source_sha256=hashes,
                owner_verified_projection_sha256=ACCEPTED,executions=result,
                native_wrapper_elaborated=True,actual_icarus_RTL=True,
                native_routed=False,physical_authorized=False,physical_measured=False)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    p.need(a.out.is_absolute() and a.out.parent.is_dir() and not a.out.exists()
           and not a.out.is_symlink() and not a.out.resolve().is_relative_to(p.ROOT.parents[1]),"fresh external report required")
    report=replay()
    with a.out.open("x") as f:json.dump(report,f,indent=2);f.write("\n")
    print("M08_7_2C_GUARDED_PL_READOUT_PASS csr_geometries=2 hpm_executions=3")
    print(a.out)

if __name__=="__main__":main()
