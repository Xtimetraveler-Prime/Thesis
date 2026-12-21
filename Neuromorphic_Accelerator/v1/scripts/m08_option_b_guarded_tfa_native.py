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

import m08_option_b_guarded_protected_fsbl as fs
import m08_option_b_stage_native as option_stage
import m08_application_tfa_native as prior_native
import struct
import m08_application_prepare_inputs as prep
import m08_application_stage_native as stage
import m08_m085_build_tfa_review as tfa
import m08_m085_qualified_physical_session as q
import m08_m085_test3_pack as old
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_boot_integration_review import git_blob
from m08_m085_volatile_boot_pack import load_segments

ORIGINAL_SHA = "14af95e8664fa6f2a3da1e4fd4d798388ddd84c4c4006b0315bffbbfe24d6292"
ORIGINAL_REV = "9e2a53def793f3414986c3e971db7249e9be10d1"
FSBL_SHA = "9661759b6db2e565b31b323de1e1528f572067857f40df33e2d873cee031135f"
SELF = "scripts/m08_option_b_guarded_tfa_native.py"
TEST = "tests/test_m08_option_b_guarded_tfa_native.py"
C_TEST = "tests/m08_option_b_lifetime_test.c"
SERVICE = "m08_option_b_custom_svc.c"
PKG = option_stage.APP_PKG
PASS = "M08_OPTION_B_GUARDED_BL31_NATIVE_PAYLOAD_REVIEW_ONLY"
ARCHIVE = "original_option_b_guarded_tfa_native.tar.gz"
CONFIG_ADDRESS = 0xfffcbe80
FW = "firmware/tfa2025_2/"
FW_NAMES = (SERVICE, "m08_option_b_provider.h", "m08_application_boot_hash.h",
    "m085_lifecycle_policy.h", "m085_boot_handoff.h", "m085_ps_route_readback.h",
    "m085_csr_probe.h", "m085_startup_qualify.h", "m085_startup_qualify_platform.h",
    "m085_hp0_xmpu.c", "m085_hp0_xmpu_addr_fix.h", "custom_pkg.option_b.mk")
INPUTS = tuple(dict.fromkeys((*fs.INPUTS, *prior_native.INPUTS, SELF, TEST, C_TEST,
    "tests/m08_option_b_provider_test.c", "scripts/m08_option_b_stage_native.py",
    "scripts/m08_m085_test3_pack.py", *(FW+n for n in FW_NAMES))))
PAYLOADS = {"image": "linux_Image_padded.bin", "dtb": "application_candidate.dtb",
            "initrd": "initramfs.cpio", "bl33": "bl33.bin"}


SECURE_AUTHORITY_SHA = "6f58394770a3b9087b9ffa47eb051d620c4b6daa19300d0320a9ba66ab4c7e4d"
FRAME_CONTROL_SHA = "c14cf68eb933acfe17b5a40e1e4e61f5e622915f9f7a4cc4ab68326af2d45c23"
PROVIDER_BLOB = "5077c84e608e9d71f5f95299ecf54600c0e2cc14"
SERVICE_BLOB = "39b99c0ac2b24dab3c2c7223532b1e01d558ae8d"


def guarded_scope():
    return dict(secure_descriptor_abi=0x10000,normal_application_abi=0x20000,
                linux_sha256=fs.b.ex.LINUX_SHA,frames=1024,trace_cap=1,trace_mode=0,
                frame_bytes=344,capture_bytes=352256,exchanges_per_live=96,
                coalescing_used=False,physical_authorized=False)


def review_abi(baseline):
    """Secure descriptor is unchanged; the normal held-result CSR ABI differs."""
    export=q.records(baseline["accepted_original_export.tar.gz"])
    route=q.records(export["accepted_original_route.tar.gz"])
    secure=q.exact(route["rtl_snapshot/m08_option_b_secure_authority.v"],
                   SECURE_AUTHORITY_SHA,"guarded secure authority")
    normal=q.exact(route["rtl_snapshot/m08_option_b_frame_control.v"],
                   FRAME_CONTROL_SHA,"guarded application CSR")
    if (secure != (q.ROOT/"rtl/m08/m08_option_b_secure_authority.v").read_bytes() or
        b"40'h00a4001030:descriptor=32'h00010000;" not in secure or
        b"12'h004:s_axi_rdata<=32'h00020000;" not in normal):
        raise ValueError("secure/application ABI boundary")
    return guarded_scope()


def binding_digest(binding):
    return q.sha(json.dumps(binding,sort_keys=True,separators=(",",":")).encode())


def enabled_dt(original,path):
    """Offline candidate: only the admitted static NBC1 owner may change status."""
    memory,reserved=fs.b.linux.validate_dt(original)
    nodes,memreserve,cpu=fs.b.parse(original)
    nodes[fs.b.linux.OWNER]["status"]=b"okay\0"
    q.write(path.parent,path.name,original)
    subprocess.run(["fdtput","-t","s",str(path),fs.b.linux.OWNER,"status","okay"],check=True)
    raw=path.read_bytes()
    if fs.b.parse(raw)!=(nodes,memreserve,cpu):
        raise ValueError("unexpected enabled DT semantic delta")
    return raw,memory,reserved


def package_header(payloads,outer,workload_sha):
    if set(payloads)!={x[0] for x in prep.BOOT} or set(outer)!=set(prep.OUTER):
        raise ValueError("NBO1 package shape")
    for digest in (*outer.values(),workload_sha):
        if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest) or not any(bytes.fromhex(digest)):
            raise ValueError("NBO1 package digest")
    rows=[]
    for name,base,limit in prep.BOOT:
        raw=payloads[name]
        if type(raw) is not bytes or not 0<len(raw)<=limit:
            raise ValueError("payload extent "+name)
        rows.append(dict(name=name,base=base,bytes=len(raw),sha256=q.sha(raw)))
    manifest=dict(schema="NBO1_BOOT_BINDING_V1",hidden=32,lanes=16,trace=1,window=1048576,
        base=0x7fe00000,reservation=1048576,boot=rows,outer_sha256=outer,
        workload_header_sha256=workload_sha,physical_authorized=False)
    digest=binding_digest(manifest)
    def init(h):return "{"+",".join("0x%02x"%v for v in bytes.fromhex(h))+"}"
    header=("#ifndef M08_OPTION_B_PACKAGE_H\n#define M08_OPTION_B_PACKAGE_H\n"
            "/* Expected offline NBO1 input binding; not physical approval. */\n"
            "static const struct nbo_binding app_binding = {"+init(digest)+
            ",32U,16U,1U,1048576U,0x7fe00000ULL,0x100000ULL};\n"
            "static const struct nps_boot_payload app_boot[NPS_BOOT_COUNT] = {\n")
    for r in rows:
        header+=f"    {{0x{r['base']:x}ULL,{r['bytes']}U,"+init(r["sha256"])+"},\n"
    return (header+"};\n#endif\n").encode(),manifest,digest


def generate_binding(d,bit,path):
    fs.verify_workload(d)
    dt,mem,res=enabled_dt(d["application_console_disabled.dtb"],path)
    plan=fs.b.layout(d["Image"],dt,d["initramfs.cpio"])
    if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=len(d["linux_Image_padded.bin"]):
        raise ValueError("kernel extent")
    used=dict(kernel=(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
              dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
    fs.b.validate_ranges(used,mem,res)
    # Page-rounded secure mappings must not overlap reserved memory or each other.
    rounded={n:(lo,(hi+4095)&~4095) for n,(lo,hi) in used.items()}
    fs.b.validate_ranges(rounded,mem,res)
    plan["dma_reserved"]=list(fs.b.linux.WINDOW)
    payloads={n:(dt if n=="dtb" else d[name]) for n,name in PAYLOADS.items()}
    outer=dict(bitstream=q.sha(bit),pmu=q.sha(d["accepted_test3_pmufw.elf"]),fsbl=q.sha(d["protected_fsbl.elf"]))
    if outer!=dict(bitstream=fs.b.BIT_SHA,pmu=fs.prior.PMU_SHA,fsbl=FSBL_SHA):
        raise ValueError("outer boot identities")
    header,manifest,digest=package_header(payloads,outer,q.sha(d["m08_option_b_workload.h"]))
    d=dict(d)
    d["application_candidate.dtb"]=dt
    return d,header,manifest,digest,dict(plan=plan,used=used,memory=mem,reserved=res)


def tfa_overlay(header,binding,digest,upstream):
    if binding_digest(binding)!=digest or binding["schema"]!="NBO1_BOOT_BINDING_V1" or binding["physical_authorized"] is not False:
        raise ValueError("binding receipt")
    files={PKG+"/"+n:(q.ROOT/FW/n).read_bytes() for n in FW_NAMES
           if n not in ("m085_hp0_xmpu_addr_fix.h","custom_pkg.option_b.mk")}
    files[PKG+"/m085_hp0_xmpu.h"]=(q.ROOT/FW/"m085_hp0_xmpu_addr_fix.h").read_bytes()
    files[PKG+"/custom_pkg.mk"]=(q.ROOT/FW/"custom_pkg.option_b.mk").read_bytes()
    for n in ("m085_volatile_handoff.h","m085_test3_lifetime.h"):
        files[PKG+"/"+n]=(q.ROOT/"firmware/boot"/n).read_bytes()
    files[PKG+"/m08_option_b_package.h"]=header
    files[tfa.SIP]=option_stage.app_sip(upstream[tfa.SIP])
    files[tfa.STD]=tfa.patch_std(upstream[tfa.STD].decode("ascii")).encode()
    files[tfa.SETUP]=tfa.patch_setup(upstream[tfa.SETUP].decode("ascii"),True).encode()
    files[fs.prior.PLATFORM]=stage.app_platform(upstream[fs.prior.PLATFORM])
    files[fs.prior.IPI]=stage.app_ipi(upstream[fs.prior.IPI])
    return files,dict(binding=binding,binding_sha256=digest,custom_pkg_path=PKG,physical_authorized=False)


BASELINE_PAYLOADS = ("linux_Image_padded.bin", "application_console_disabled.dtb",
    "initramfs.cpio", "bl33.bin", "bl33.elf", "boot_layout.json", "workload.json",
    "m08_option_b_workload.h", "baseline_fsbl.elf", "baseline_config.words")


def verify_baseline_payloads(protected, baseline):
    """Require exact Option B payload names and bytes in both original receipts."""
    for name in BASELINE_PAYLOADS:
        if name not in protected or name not in baseline:
            raise ValueError("missing Option B baseline payload: " + name)
        if protected[name] != baseline[name]:
            raise ValueError("baseline payload drift " + name)


def accepted(raw,rev):
    d = q.records(q.exact(raw, ORIGINAL_SHA, "accepted guarded Option B protected FSBL original", 29804232))
    if len(d)!=138 or d["owner_revision.txt"].decode().strip() != ORIGINAL_REV:
        raise ValueError("protected receipt identity")
    if {n[7:] for n in d if n.startswith("inputs/")} != set(fs.INPUTS):
        raise ValueError("protected source set")
    for n in fs.INPUTS:
        if d["inputs/"+n] != q.git_bytes(ORIGINAL_REV,n) or d["inputs/"+n] != q.git_bytes(rev,n) or d["inputs/"+n] != (q.ROOT/n).read_bytes():
            raise ValueError("protected source drift "+n)
    r = json.loads(d["result.json"])
    if (r.get("status") != fs.PASS or r.get("protected_config_sha256")!=fs.CONFIG_SHA or
            r.get("fsbl_sha256") != FSBL_SHA or r.get("pmu_sha256") != fs.prior.PMU_SHA or
            r.get("config_address") != CONFIG_ADDRESS or "error" in r or
            any(r.get(k) is not True for k in ("baseline_recovered","workspace_modified","protected_fsbl_built","pmu_config_compatible")) or
            any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized","pmu_rebuilt","bl31_built","physical_authorized","binding_created","owner_enabled","dt_enabled"))):
        raise ValueError("protected result scope")
    base, _, words = fs.recover(d["accepted_original_boot_inputs.tar.gz"],rev)
    fs.review_nested(base,rev)
    verify_baseline_payloads(d,base)
    review_abi(base)
    for n,v in fs.patch_sources(base).items():
        if d["before/"+n] != base[fs.PREFIX+n] or d["effective/"+n] != v:
            raise ValueError("protected FSBL patch replay "+n)
    for n in fs.HEADERS:
        if d["effective/"+Path(n).name] != d["inputs/"+n]:
            raise ValueError("protected FSBL header")
    elf = q.exact(d["protected_fsbl.elf"], FSBL_SHA, "guarded Option B protected FSBL",417472)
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
    bit = base["nbo1_option_b.bit"]
    fs.verify_workload(d)
    return d,bit,base


def build_log_ok(log):
    required = (PKG+"/"+SERVICE, PKG+"/m085_hp0_xmpu.c",
                tfa.SIP, tfa.STD, tfa.SETUP, fs.prior.IPI)
    return (log.endswith("exit=0\n") and "bl31.bin successfully" in log and
            re.search(r"(?m)^\s*LD\s+.*bl31/bl31\.elf$",log) is not None and
            all(re.search(r"(?m)^\s*CC\s+"+re.escape(n)+r"\s*$",log) for n in required) and
            not re.search(r"(?im)\bfatal error:|\berror:|undefined reference",log))


def linked_tables(load,binding):
    """Verify complete linked descriptor and all four measured payload rows."""
    desc=bytes.fromhex(binding_digest(binding))+struct.pack("<IIIIQQ",32,16,1,1048576,0x7fe00000,0x100000)
    table=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4)
                   for r in binding["boot"])
    if len(table)!=192 or load.count(table)!=1 or load.count(desc)!=1:
        raise ValueError("linked NBO1 binding or boot table")
    return dict(descriptor_offset=load.index(desc),boot_table_offset=load.index(table))


def overlay_scope(files):
    # The bound PMU is the original protected image, not the later optimized
    # Track A IRQ PMU. Keep the general 0x10000 provider and full transport;
    # do not import packed ABI, 1024-frame profiling or coalescing variants.
    provider=files[PKG+"/m08_option_b_provider.h"]
    service=files[PKG+"/"+SERVICE]
    if (provider!=(q.ROOT/FW/"m08_option_b_provider.h").read_bytes() or
        service!=(q.ROOT/FW/SERVICE).read_bytes() or
        git_blob(provider)!=PROVIDER_BLOB or
        git_blob(service)!=SERVICE_BLOB or
        b"nbo_expect(s,0xa4001030U,UINT32_MAX,NBO_VERSION)" not in provider or
        b"#define NBO_VERSION UINT32_C(0x00010000)" not in provider or
        b"#define NBO_FID UINT32_C(0xc2002002)" not in provider or
        b"m085_t3_client_call(&lifetime,app_exchange,NULL,M085_T3_LIVE)" not in service):
        raise ValueError("incompatible NBO1 provider or lifetime service")
    return dict(secure_descriptor_abi="0x00010000",normal_application_abi="0x00020000",
                exchanges_per_live=96,coalescing_used=False,packed_live=False,track_a_profile_reused=False)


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
    values = {"nbo1_option_b.bit":bit,"fsbl.elf":d["protected_fsbl.elf"],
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
    return values,{"schema":"NBO1_OFFLINE_PAYLOAD_INVENTORY_V1","binding_sha256":binding_digest(binding),
        "protected_original_sha256":ORIGINAL_SHA,"artifacts":{n:{"bytes":len(v),"sha256":q.sha(v)} for n,v in values.items()},
        "staged_extents":rows,"physical_release":False,"boot_authorized":False,"arm_authorized":False,
        "loader_validated":False}


def build(base,out,archive,cross):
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
        d=dict(d,Image=baseline["Image"])
        d,header,binding,digest,plan=generate_binding(d,bit,receipt/"application_candidate.dtb")
        q.write(receipt,"binding/m08_option_b_package.h",header)
        q.put_json(receipt,"binding/binding.json",dict(binding=binding,binding_sha256=digest))
        q.put_json(receipt,"candidate_boot_layout.json",plan)
        q.put_json(receipt,"guarded_scope.json",guarded_scope())
        q.write(receipt,"workload.json",d["workload.json"])
        result.update(binding_created=True,dt_candidate_created=True,offline_owner_enabled=True)
        # Reuse only the vendor Git object, not the previous working tree.
        source,prior=fs.prior.accepted_tfa(base,receipt)
        for tool in ("git","make","cc","fdtput",cross+"gcc",cross+"readelf",cross+"objdump"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        # Exercise the existing full96 provider callbacks before vendor compilation.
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
        manifest["guarded_scope"]=guarded_scope()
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
            guarded_scope=guarded_scope())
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
    if (out.parent!=base or not out.name.startswith("m08_option_b_guarded_tfa_native_") or
            not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
            archive.name!=fs.ARCHIVE or a.out.is_symlink() or a.protected.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and exact protected original required")
    return build(base,out,archive,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
