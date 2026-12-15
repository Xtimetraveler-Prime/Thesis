#!/usr/bin/env python3
"""Exact accepted PMU + qualified BL31 source -> separate Test3 native build.

No hardware, deployable pack, boot authorization or physical release.
Reuses exact accepted vendor tree (new checkout, never edits old one).
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

import m08_m085_build_tfa_review as tfa
from m08_m085_boot_integration_review import ROOT, sha, find_archive, read_archive
from m08_m085_boot_firmware_review import write
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_pmu_review import is_microblaze_elf
from m08_m085_volatile_boot_pack import load_segments
from m08_m085_test3_pmu_native import successful_build
from m08_m085_test3_pmu_repair import repair_sources, FAILED_SHA

PMU_ARCHIVE="7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec"
PMU_BYTES=3700952
PMU_SHA="8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f"
PMU_REV="1f3b3b34748224528958dc94c961119a3c1cde92"
OLD_TFA="af8809d539a78605904a10aff9555d71f047bc3d7ce3bd225de08d67fad12101"
OLD_ELF="3544b88faab866d60a255da16d2156107b3f9cf9d1c55eebbcf3ea534e646757"
PROFILE="VOLATILE_JTAG_TEST3_COMMISSION_BUILD_ONLY"
SERVICE="firmware/tfa2025_2/m085_csr_probe_svc.c"
PLATFORM="plat/xilinx/zynqmp/include/platform_def.h"
IPI="plat/xilinx/common/pm_service/pm_ipi.c"
EXTRA_PINS={
    IPI:"7e98828bf078aa3acaa871b6c626acbd21a5a94d",
    "plat/xilinx/common/ipi.c":"8dc6da0a64fb9406b4d15f2c4106fdbcb9a884ea",
    "plat/xilinx/common/include/ipi.h":"c628496ff06628865c4a505f82269ed5b90fd5cd",
    "plat/xilinx/common/include/pm_ipi.h":"976abd61a8ea7ba6c749bfc1a44d4eebb2d5c7e7",
    "plat/xilinx/common/include/pm_common.h":"583d001883f4522879d253dd05854ab14cb6af1f",
    "plat/xilinx/common/include/pm_client.h":"1291ea5b6ac142df048d8e7fa597d74d68b2c2c5",
    "plat/xilinx/zynqmp/include/plat_ipi.h":"4007b91dc158820d0999ce49f7decf4a53dc59be",
    "plat/xilinx/zynqmp/zynqmp_ipi.c":"439bd6f9f7630112f32269895f6cb93efd76c625",
    "plat/xilinx/zynqmp/pm_service/pm_client.c":"289bfa7bcce046af41bc49205d47d45c63c33fd1",
    "plat/xilinx/zynqmp/pm_service/zynqmp_pm_api_sys.c":"cf3d8ca9721be31718b4a0e124ef670000407274",
}
INPUTS=tuple(dict.fromkeys(tuple(tfa.INPUTS)+(
    "firmware/boot/m085_test3_lifetime.h",
    "firmware/tfa2025_2/m085_bounded_provider.h",
    "firmware/tfa2025_2/m085_test3_profile.h",
    "firmware/tfa2025_2/m085_test3_platform.h",
    "scripts/m08_m085_test3_tfa_native.py",
    "scripts/m08_m085_test3_pmu_native.py",
    "scripts/m08_m085_test3_pmu_repair.py",
    "scripts/m08_m085_test3_pmu_patch.py",
    "scripts/m08_m085_boot_firmware_resume.py",
    "scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_boot_firmware_review.py",
    "scripts/m08_m085_pmu_review.py",
    "scripts/m08_m085_pmu_resume.py",
    "scripts/m08_m085_native_boot_review.py",
    "scripts/m08_m085_volatile_boot_pack.py",
    "tests/test_m08_m085_test3_tfa_native.py",
    "tests/m08_m085_test3_profile_test.c")))

# The ordinary vendor synchronous send waits without a deadline, and
# discards the notify completion indication. Add ONE private fixed helper
# inside that same translation unit to reuse the existing PM lock, fixed
# mailbox and response reader. On uncertain transport, stop BL31 rather
# than allow another caller to overwrite a pending exchange.
IPI_HELPER=r"""
/* Fixed Test3 APU0 -> PMU0 lifetime request. No SMC entry or caller
 * selected processor/address. The accepted PMU uses seven data words. */
#include "m085_test3_lifetime.h"
#include "pm_client.h"
#if IPI_CRC_CHECK || PAYLOAD_ARG_CNT != M085_T3_WORDS
#error Test3 native PMU and TF-A must agree on the seven-word non-CRC protocol
#endif
int m085_test3_exchange_fixed(const uint32_t req[7],uint32_t res[7]);
int m085_test3_exchange_fixed(const uint32_t req[7],uint32_t res[7])
{
    uint32_t payload[PAYLOAD_ARG_CNT];
    uint64_t start,freq;
    const struct pm_proc *proc=primary_proc;
    if(plat_my_core_pos()!=0 || !res || !m085_t3_request_shape(req,7))
        return -1;
    if(!proc || !proc->ipi ||
       proc->ipi->local_ipi_id!=IPI_ID_APU ||
       proc->ipi->remote_ipi_id!=IPI_ID_PMU0 ||
       proc->ipi->buffer_base!=IPI_BUFFER_LOCAL_BASE)
        return -1;
    freq=read_cntfrq_el0();
    if(freq<1000000U || freq>500000000U)return -1;
    for(unsigned i=0;i<7;i++){payload[i]=req[i];res[i]=0;}
    pm_ipi_lock_get();
    if(ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING){
        ERROR("M085_TEST3 PMU_TRANSPORT_FAILED pending before send\n");
        panic();
    }
    dsbsy();
    if(pm_ipi_send_common(proc,payload,IPI_NON_BLOCKING)!=PM_RET_SUCCESS){
        ERROR("M085_TEST3 PMU_TRANSPORT_FAILED send\n");
        panic();
    }
    dsbsy();
    start=read_cntpct_el0();
    while(ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING){
        if(read_cntpct_el0()-start>=freq/10U){
            ERROR("M085_TEST3 PMU_TRANSPORT_FAILED timeout\n");
            panic();
        }
    }
    dsbsy();
    res[0]=ERROR_CODE_MASK & (uint32_t)pm_ipi_buff_read(proc,res+1,6U);
    pm_ipi_lock_release();
    return 0;
}
"""

def patch_ipi(raw):
    if tfa.blob(raw)!=EXTRA_PINS[IPI]:
        raise ValueError("unexpected vendor IPI source")
    return raw+("\n"+IPI_HELPER).encode()

def service_source(old):
    s=old.decode("ascii")
    start=s.index("static int unavailable_lock(")
    end=s.index("uint64_t custom_smc_handler(",start)
    s=s[:start]+'#include "m085_test3_platform.h"\n'+s[end:]
    s=tfa.once(s,"    spin_lock(&service_lock);",
        "    spin_lock(&service_lock);\n"
        "    if(!m085_test3_permit(&t3,plat_my_core_pos(),(unsigned)x1)){\n"
        "        spin_unlock(&service_lock);\n"
        "        SMC_RET1(handle,(uint64_t)(int64_t)(x1==M085_FW_LIVE?0:-1));\n"
        "    }")
    s=tfa.once(s,"    rc=m085_fw_call(&service,&ops,0,1,(unsigned)x1,x2,x3);",
        "    rc=m085_fw_call(&service,&m085_bounded_provider_ops,&t3_provider,1,(unsigned)x1,x2,x3);\n"
        "    if(x1==M085_FW_CLAIM || x1==M085_FW_ARM)\n"
        '        NOTICE("M085_TEST3 OP %u rc=%d state=%u seq=%u\\n",(unsigned)x1,rc,(unsigned)service.state,t3.client.sequence);\n'
        "    if(x1==M085_FW_LIVE && rc!=1){\n"
        '        ERROR("M085_TEST3 LIVE_FAILED state=%u seq=%u\\n",(unsigned)service.state,t3.client.sequence);\n'
        "    }")
    s=tfa.once(s,'    probe_once("EL3_BOOT");','    probe_once("EL3_BOOT");\n'
        '    t3.boot_ready=1;\n'
        '    NOTICE("M085_TEST3 PROFILE_READY; supervised cold session only\\n");')
    return s.encode("ascii")

def git_bytes(rev,name):
    return subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)

def accepted_pmu(base,receipt):
    path=find_archive(base,"original_test3_pmu_repair.tar.gz",PMU_ARCHIVE)
    raw=path.read_bytes()
    if len(raw)!=PMU_BYTES or sha(raw)!=PMU_ARCHIVE:raise ValueError("PMU receipt identity")
    old=read_archive(path,PMU_ARCHIVE)
    result=json.loads(old["receipt/result.json"])
    if (len(old)!=35 or old["receipt/owner_revision.txt"].decode().strip()!=PMU_REV or
        result["status"]!="TEST3_PMU_REPAIR_NATIVE_BUILD_ONLY_PASS" or
        result["pmu_built"] is not True or result["pmu_sha256"]!=PMU_SHA or
        any(result.get(k) is not False for k in ("physical_release","arm_enabled","boot_authorized"))):
        raise ValueError("not accepted PMU native result")
    elf=old["receipt/test3_pmufw.elf"]
    if (len(elf)!=876036 or sha(elf)!=PMU_SHA or elf!=old["receipt/observed_pmufw.elf"] or
        not is_microblaze_elf(elf) or loaded_config(elf,old["receipt/reviewed_config.words"])!=0xffdd1ca0 or
        not successful_build(old["receipt/vitis_stdout.txt"].decode())):
        raise ValueError("accepted PMU native executable mismatch")
    if sha(old["receipt/original_failed_test3_pmu_native.tar.gz"])!=FAILED_SHA:
        raise ValueError("missing original failure provenance")
    for name,data in repair_sources(old["receipt/failed_source/xpfw_mod_pm.c"],
                                   old["receipt/failed_source/xpfw_mod_common.c"]).items():
        if data!=old["receipt/repaired_source/"+name]:
            raise ValueError("repaired source differs: "+name)
    inputs={k.removeprefix("receipt/inputs/"):v for k,v in old.items() if k.startswith("receipt/inputs/")}
    if len(inputs)!=14:raise ValueError("accepted PMU source count")
    for name,data in inputs.items():
        if data!=git_bytes(PMU_REV,name) or data!=(ROOT/name).read_bytes():
            raise ValueError("accepted PMU input changed: "+name)
    macros=old["receipt/native_common_macros.txt"].decode()
    for key in ("ENABLE_EM","ENABLE_MOD_OVERTEMP","ENABLE_SCHEDULER",
                "ENABLE_SECURE","USE_DDR_FOR_APU_RESTART"):
        if not re.search(r"(?m)^#define "+key+r"(?:\s|$)",macros):
            raise ValueError("accepted safety macro absent: "+key)
    for key in ("ENABLE_RECOVERY","ENABLE_POS","ENABLE_CUSTOM_MOD","ENABLE_RUNTIME_OVERTEMP",
                "ENABLE_CSU_MULTIBOOT","ENABLE_IPI_CRC"):
        if re.search(r"(?m)^#define "+key+r"(?:\s|$)",macros):
            raise ValueError("unsupported native PMU macro: "+key)
    if "#define XPAR_MICROBLAZE_DDR_RESERVE_SA 2146435072" not in macros.splitlines():
        raise ValueError("accepted PMU reserve changed")
    write(receipt,"accepted_pmu_original.tar.gz",raw)
    write(receipt,"accepted_test3_pmufw.elf",elf)
    # Capture real linked native code with compiler's companion disassembler,
    # not another PMU compile or a source-level substitute.
    import shlex
    db=json.loads(old["receipt/build_inputs/compile_commands.json"])
    compilers={shlex.split(row["command"])[0] for row in db}
    if len(compilers)!=1:raise ValueError("native PMU compiler identity not unique")
    compiler=Path(compilers.pop())
    if compiler.name!="mb-gcc":raise ValueError("unexpected native PMU compiler")
    objdump=compiler.with_name("mb-objdump")
    if not objdump.is_file():raise ValueError("native PMU objdump missing: "+str(objdump))
    tfa.command([objdump,"-d",receipt/"accepted_test3_pmufw.elf"],
                receipt,receipt/"pmu_disassembly.txt")
    return old

def accepted_tfa(base,receipt):
    path=find_archive(base,"original_tfa_build_receipt.tar.gz",OLD_TFA)
    old=read_archive(path,OLD_TFA)
    result=json.loads(old["receipt/result.json"])
    if (len(old)!=42 or result["status"]!="BUILD_ONLY_PASS" or
        result["profile"]!="VOLATILE_JTAG_STARTUP_QUALIFY" or
        sha(old["receipt/bl31.elf"])!=OLD_ELF or
        not old["receipt/build.txt"].endswith(b"exit=0\n")):
        raise ValueError("not accepted qualified BL31")
    rev=old["receipt/owner_revision.txt"].decode().strip()
    for name in tfa.INPUTS:
        data=old["receipt/inputs/"+name]
        if data!=git_bytes(rev,name) or data!=(ROOT/name).read_bytes():
            raise ValueError("accepted TF-A input changed: "+name)
    for name,pin in {**tfa.PINS,PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f"}.items():
        if tfa.blob(old["receipt/upstream/"+name])!=pin:
            raise ValueError("accepted TF-A vendor source changed: "+name)
    for name,fn in ((tfa.SIP,tfa.patch_sip),(tfa.STD,tfa.patch_std),
                    (tfa.SETUP,lambda s:tfa.patch_setup(s,True))):
        if fn(old["receipt/upstream/"+name].decode()).encode()!=old["receipt/patched/"+name]:
            raise ValueError("accepted TF-A source transform mismatch: "+name)
    expected=b"#define M085_CSR_PROBE 1\n#define M085_STARTUP_QUALIFY 1\n"+old["receipt/inputs/"+SERVICE]
    if old["receipt/probe_custom_svc.c"]!=expected:raise ValueError("qualified service mismatch")
    raw=path.read_bytes()
    if sha(raw)!=OLD_TFA:raise ValueError("qualified TF-A archive changed")
    write(receipt,"accepted_qualified_tfa.tar.gz",raw)
    return path.parent/"tfa",old

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"arm_enabled":False,
            "physical_release":False,"boot_authorized":False,"pmu_rebuilt":False,
            "bitstream_created":False,"bl31_built":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=git_bytes(rev,name):raise ValueError("uncommitted source: "+name)
            write(receipt,"inputs/"+name,data)
        accepted_pmu(base,receipt)
        previous,old=accepted_tfa(base,receipt)
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=previous,text=True).strip()!=tfa.REV:
            raise ValueError("accepted TF-A workspace revision changed")
        for tool in ("gcc","readelf","objdump"):
            if not shutil.which(cross+tool):raise ValueError("missing AArch64 "+tool)
        src=out/"tfa"
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",previous,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=tfa.REV:
            raise ValueError("unexpected vendor checkout")
        pins={**tfa.PINS,PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f",**EXTRA_PINS}
        for name,pin in pins.items():
            data=(src/name).read_bytes()
            if tfa.blob(data)!=pin:raise ValueError("vendor pin mismatch: "+name)
            write(receipt,"upstream/"+name,data)
        for name in (tfa.SIP,tfa.STD,tfa.SETUP,PLATFORM):
            data=old["receipt/patched/"+name]
            (src/name).write_bytes(data)
            write(receipt,"patched/"+name,data)
        ipi=patch_ipi((src/IPI).read_bytes())
        (src/IPI).write_bytes(ipi)
        write(receipt,"patched/"+IPI,ipi)
        pkg=src/tfa.PKG;pkg.mkdir()
        for name in INPUTS:
            if name.startswith("firmware/"):
                (pkg/Path(name).name).write_bytes((receipt/"inputs"/name).read_bytes())
        svc=service_source(old["receipt/probe_custom_svc.c"])
        (pkg/"m085_custom_svc.c").write_bytes(svc)
        write(receipt,"test3_custom_svc.c",svc)
        tfa.command(["git","diff","--",tfa.SIP,tfa.STD,tfa.SETUP,PLATFORM,IPI],
                    src,receipt/"dispatcher.diff")
        env=dict(os.environ)
        for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(key,None)
        tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+tfa.PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        for name in ("bl31.elf","bl31.map"):
            write(receipt,name,(src/"build/zynqmp/debug/bl31"/name).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        if sha(elf)==OLD_ELF:raise ValueError("unchanged qualified BL31")
        segs=load_segments(elf,0x1000,0,0x200000)
        if len(segs)!=2 or segs[0][2]!=5 or segs[1][2]!=6:
            raise ValueError("unexpected BL31 load layout")
        layout=[{"name":"bl31_load%d.bin"%i,"address":addr,"bytes":len(data),"flags":flags,"sha256":sha(data)}
                for i,(addr,data,flags) in enumerate(segs)]
        write(receipt,"load_layout.json",(json.dumps(layout,indent=2)+"\n").encode())
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        symbols=(receipt/"readelf.txt").read_text()
        for name in ("m085_test3_exchange_fixed","custom_smc_handler","custom_runtime_setup","t3_command"):
            if not re.search(r"\b"+name+r"(?:\.\w+)*\s*$",symbols,re.M):
                raise ValueError("missing linked Test3 symbol: "+name)
        result.update(status="TEST3_BL31_NATIVE_BUILD_ONLY_PASS",bl31_built=True,
                      bl31_sha256=sha(elf),bl31_bytes=len(elf),pmu_sha256=PMU_SHA,load_layout=layout)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        ledger=[sha(q.read_bytes())+"  "+q.relative_to(receipt).as_posix()
                for q in sorted(receipt.rglob("*")) if q.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(ledger)+"\n").encode())
        with tarfile.open(out/"original_test3_tfa_native.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_tfa_native.tar.gz")
    return 0 if result["bl31_built"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_m085_test3_tfa_native_") or
        not out.is_dir() or any(out.iterdir())):
        ap.error("use fresh empty output directory under M08")
    return build(base,out,a.cross)

if __name__=="__main__":
    raise SystemExit(main())
