#!/usr/bin/env python3
"""Future reservation-only boot proof. Run on owner board with sudo; reads only."""
import json
import re
from pathlib import Path
import subprocess
import hashlib
import sys
START=0x01000000
END=0x7ff00000
SIZE=0x10000
OVERRIDE_SHA="6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0"
POOL=Path("/sys/firmware/devicetree/base/reserved-memory/m085-ddr-pool")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def decode(log,iomem):
    # Linux 6.8 dynamic reserved-memory diagnostic contains actual base.
    pat=r"(?im)^.*OF: reserved mem: (?:allocated memory for node m085-ddr-pool: base|0x([0-9a-f]+)\.\.0x([0-9a-f]+),.*m085-ddr-pool).*"
    hits=[l for l in log.splitlines() if "m085-ddr-pool" in l]
    ranges=set()
    for l in hits:
        m=re.search(r"0x([0-9a-fA-F]+)\.\.0x([0-9a-fA-F]+)",l)
        if m:
            lo,hi=(int(x,16) for x in m.groups())
            if hi-lo+1==SIZE: ranges.add(lo)
        m=re.search(r"base\s+0x([0-9a-fA-F]+),\s+size\s+(?:0x0*10000|64\s*KiB)",l,re.I)
        if m:ranges.add(int(m.group(1),16))
    # Upstream 6.8 prints whole MiB (0 for 64 KiB) in the DMA pool
    # creation line; only associate with the immediately following named
    # successful reserved-memory initialization. Size comes from live DT.
    lines=log.splitlines()
    for i,l in enumerate(lines):
        if not re.search(r"initialized node m085-ddr-pool, compatible id shared-dma-pool",l): continue
        if i:
            m=re.search(r"created DMA memory pool at (?:0x)?([0-9a-fA-F]+), size 0 MiB",lines[i-1])
            if m:ranges.add(int(m.group(1),16))
    need(not any(re.search(r"fail|error|overlap",l,re.I) for l in hits),"pool failure reported")
    need(len(ranges)==1,"no unique 64KiB allocation range in current kernel log")
    base=ranges.pop()
    need(START<=base and base%SIZE==0 and base+SIZE<=END,"reservation outside expected search")
    # no-map memory normally appears as a hole, rather than a labelled region.
    # Record matching or overlapping entries, never infer mapping from label.
    overlap=[]
    for l in iomem.splitlines():
        m=re.match(r"\s*([0-9a-fA-F]+)-([0-9a-fA-F]+)\s*:",l)
        if m:
            a,z=(int(x,16) for x in m.groups())
            if a<base+SIZE and z>=base: overlap.append(l)
    return {"physical_base":base,"physical_end_exclusive":base+SIZE,
            "kernel_log_pool_lines":hits,"iomem_overlap":overlap,
            "physical_dma_allowed":False,"dma_bus_base":None,
            "status":"RESERVATION_OBSERVED_NOT_DMA_READY"}
def main():
    need("KV260 revB" in Path("/proc/device-tree/model").read_text().rstrip("\0"),"wrong board")
    need(Path("/proc/sys/kernel/osrelease").read_text().strip()=="6.8.0-1036-xilinx","wrong kernel")
    need(POOL.is_dir(),"pool node absent")
    for k,v in {"compatible":b"shared-dma-pool\0","size":bytes.fromhex("0000000000010000"),
                "alignment":bytes.fromhex("0000000000010000"),"alloc-ranges":bytes.fromhex("0000000001000000000000007ef00000"),
                "no-map":b""}.items():
        need((POOL/k).read_bytes()==v,"wrong live property "+k)
    for k in ("reg","reusable","linux,cma-default","linux,dma-default"):
        need(not (POOL/k).exists(),"unexpected live pool property "+k)
    for p,h in (("image.fit","d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb"),
                ("boot.scr.uimg","6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be")):
        need(hashlib.sha256((Path("/boot/firmware")/p).read_bytes()).hexdigest()==h,"stock boot file changed")
    log=subprocess.run(["dmesg","--color=never"],check=True,capture_output=True,text=True).stdout
    iomem=Path("/proc/iomem").read_text()
    result=decode(log,iomem)
    result["boot_id"]=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    result["override_sha256"]=hashlib.sha256(Path("/boot/firmware/user-override.dtb").read_bytes()).hexdigest()
    need(result["override_sha256"]==OVERRIDE_SHA,"not accepted override")
    need(Path("/sys/class/fpga_manager/fpga0/state").read_text().strip()=="operating","unexpected FPGA manager state")
    result["fpga_state"]="operating"
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":
    try: main()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        print("RESERVATION_NOT_VERIFIED: "+str(exc),file=sys.stderr);sys.exit(2)
