#!/usr/bin/env python3
"""Board-off scaled accumulator OOC synth + actual XSim functional netlist regression."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[1]
SELF="scripts/m08_option_b_bank_native.py"
TCL="scripts/m08_option_b_bank_native.tcl"
BENCH="rtl/m08/tb_m08_option_b_bank_native.sv"
INPUTS=(SELF,TCL,BENCH,"rtl/m08/m08_option_b_accumulator.v","rtl/m08/m08_option_b_weight_reader.v")
MARKER="M08_OPTION_B_BANK_RMW_PASS groups=192 sums=3030 beats=255 fault_cases=1"
PASS="M08_OPTION_B_BANK_POST_SYNTH_ONLY_PASS"
ARCHIVE="original_option_b_bank_native.tar.gz"
REQUIRED_VERSION="2025.2"

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def checked_log(path,marker):
    lines=path.read_text(errors="replace").splitlines()
    if sum(line.strip()==marker for line in lines)!=1 or any(
            line.lstrip().startswith(("ERROR:","FATAL:","Fatal:")) for line in lines):
        raise ValueError("required clean marker missing: "+marker)

def checked_version(path):
    actual=path.read_text().strip()
    if actual!=REQUIRED_VERSION:
        raise ValueError(f"Vivado {REQUIRED_VERSION} required; Tcl reported {actual!r}")
    return actual

def run_step(cmd,cwd,log,timeout):
    with log.open("x") as f:
        subprocess.run(cmd,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=timeout)

def run(out):
    receipt=out/"receipt";receipt.mkdir()
    work=out/"work";work.mkdir()
    result=dict(status="INCOMPLETE",hidden=1000,source_snapshot=False,synthesis_pass=False,
        post_synth_functional_sim_pass=False,route_performed=False,bitstream_created=False,
        physical_authorized=False,board_access=False)
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        for name in INPUTS:
            raw=(ROOT/name).read_bytes()
            committed=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)
            if raw!=committed:raise ValueError("uncommitted input "+name)
            path=receipt/"inputs"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        result["source_snapshot"]=True
        tools={n:shutil.which(n) for n in ("vivado","xvlog","xelab","xsim")}
        if not all(tools.values()):raise ValueError("source Vivado 2025.2 settings")
        (receipt/"tool_paths.json").write_text(json.dumps(tools,indent=2)+"\n")
        run_step([tools["vivado"],"-version"],work,receipt/"vivado_version.log",60)

        # The human-readable banner varies; the actual synthesis Tcl checks
        # version -short before reading any source. Preserve both records.
        run_step([tools["vivado"],"-mode","batch","-source",str(receipt/"inputs"/TCL),
            "-tclargs",str(receipt)],work,receipt/"synthesis.log",900)
        result["vivado_version"]=checked_version(receipt/"vivado_version_short.txt")
        checked_log(receipt/"synthesis.log","M08_OPTION_B_BANK_OOC_SYNTH_ONLY")
        netlist=receipt/"bank_funcsim.v"
        if not netlist.is_file() or not (receipt/"bank_synth.dcp").is_file():raise ValueError("actual netlist/checkpoint missing")
        cells=(receipt/"block_ram_cells.txt").read_text().splitlines()
        if not cells or len(set(cells))!=len(cells):raise ValueError("block RAM inventory")
        result.update(synthesis_pass=True,block_ram_cells=len(cells),netlist_sha256=sha(netlist))
        # Vivado versions/netlist modes may include glbl already. Compile
        # exactly one definition, preserving the external source if needed.
        netlist_sources=[str(netlist)]
        if not re.search(r"(?m)^\s*module\s+glbl\b",netlist.read_text(errors="strict")):
            glbl=Path(os.environ["XILINX_VIVADO"])/"data/verilog/src/glbl.v"
            if not glbl.is_file():raise ValueError("missing vendor glbl")
            shutil.copyfile(glbl,receipt/"glbl.v")
            netlist_sources.append(str(receipt/"glbl.v"))
        run_step([tools["xvlog"],*netlist_sources],work,receipt/"xvlog_netlist.log",180)
        run_step([tools["xvlog"],"--sv","--define","M08_BANK_NETLIST",str(receipt/"inputs"/BENCH)],
            work,receipt/"xvlog_bench.log",180)
        run_step([tools["xelab"],"-L","unisims_ver","-L","unimacro_ver","-L","secureip",
            "tb_m08_option_b_bank_native","glbl","-s","m08_bank_post_synth"],work,receipt/"xelab.log",300)
        run_step([tools["xsim"],"m08_bank_post_synth","-runall"],work,receipt/"xsim.log",300)
        checked_log(receipt/"xsim.log",MARKER)
        result.update(status=PASS,post_synth_functional_sim_pass=True,checked_sums=3030,
            checked_groups=192,checked_beats=255,fault_cases=1)
    except (Exception,KeyboardInterrupt) as e:
        result["error"]=str(e) or type(e).__name__
    finally:
        for name in ("vivado.log","vivado.jou"):
            if (work/name).is_file():shutil.copyfile(work/name,receipt/name)
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p)+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/ARCHIVE,"x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();out=a.out.resolve(strict=True)
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_option_b_bank_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh native bank evidence directory required")
    return run(out)

if __name__=="__main__":raise SystemExit(main())
