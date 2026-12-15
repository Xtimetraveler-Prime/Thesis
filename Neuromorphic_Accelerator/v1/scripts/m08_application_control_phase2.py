#!/usr/bin/env python3
"""Phase 2A source-only study; never builds a native or physical package.

Coalesced provider is TEST ONLY pending proof of continuous/latched lifetime
invalidation. The PMU fixed-record specialization retains every observation.
"""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]
PHYSICAL_SHA="15f6dd23c01425c26eae4901e5d85d2a0df06ba9e64fd6305e302743dc933888"
NATIVE_SHA="a03dbf64d3eb739406c40e4d1a54466b43931c68919e0d184fa9beab236a3104"
PROVIDER="firmware/tfa2025_2/m08_application_provider.h"
PROVIDER_SHA="2156fdd600a0ccdc36b2eabf6997d74138562c07ddf57c907f0dcdc6931a7675"
PMU_PATCH="scripts/m08_m085_test3_pmu_patch.py"
PMU_PATCH_SHA="fbfd4420f4a13a03a4e436be4a77ea7f29a58038d1e8607781709c53857f2007"
PASS="M08_PHASE2A_CONTROL_SOURCE_STUDY_ONLY"
BASELINE_CHECKS=96
STUDY_CHECKS=49
LIVE_PER_FRAME=109
FRAMES=1024

def sha(b):return hashlib.sha256(b).hexdigest()

def exact(b,h,name):
    if sha(b)!=h:raise ValueError("unaccepted "+name)
    return b

def once(s,a,b):
    if s.count(a)!=1:raise ValueError("Phase 2 anchor "+a)
    return s.replace(a,b,1)

def provider(raw):
    """Only defer successful post-observation in ARMED LIVE until next
    pre-observation. CLAIM/ARM unchanged, all 48 actions retained. Final
    observation before returning success. Not equivalent for transient
    non-latched readiness changes; never admit to native/physical runner.
    """
    s=exact(raw,PROVIDER_SHA,"provider").decode("ascii")
    s=once(s,'#include <stdint.h>','#include <stdint.h>\n'
           '#ifndef M08_PHASE2_TEST_ONLY\n#error "Unproved Phase 2 study; not a deployable provider"\n#endif')
    s=once(s,'       !nps_lifetime(s)){nps_fail(s);return 0;}\n    return 1;\n}\nstatic inline int nps_expect',
           '       (s->state!=NPS_ARMED && !nps_lifetime(s))){nps_fail(s);return 0;}\n    return 1;\n}\nstatic inline int nps_expect')
    s=once(s,'if(!nps_lifetime(s) || s->ops->barrier(s->ctx) || !nps_lifetime(s)){',
           'if(!nps_lifetime(s) || s->ops->barrier(s->ctx) ||\n       (s->state!=NPS_ARMED && !nps_lifetime(s))){')
    s=once(s,'       !nps_lifetime(s)){nps_fail(s);return 0;}\n    return 1;\n}\n/* CLAIM:',
           '       (s->state!=NPS_ARMED && !nps_lifetime(s))){nps_fail(s);return 0;}\n    return 1;\n}\n/* CLAIM:')
    s=once(s,'!nps_read(s,M085_PROBE_STATUS,&v) ||\n       (v!=0x53',
           '!nps_read(s,M085_PROBE_STATUS,&v) || !nps_lifetime(s) ||\n       (v!=0x53')
    return s.encode("ascii")

def pmu_record():
    """Fixed direct reads, same order and early failure as m085_t3_final_record.
    No skipped word, cached readiness, relaxed fault or changed PMU protocol.
    Compiler may already optimize old loop; native benefit unknown.
    """
    lines=["static int M085Test3FinalRecordFast(void)","{"]
    pairs=[(0xffd80048,0)]+[(0xfffe9e00+4*i,{0:0x3538304d,1:1,2:0x08000000,4:0x10}.get(i,0)) for i in range(34)]
    for a,v in pairs:
        lines.append("    if(XPfw_Read32(UINT32_C(0x%08x))!=UINT32_C(0x%08x))return 0;"%(a,v))
    return ("\n".join(lines+["    return 1;","}"])+"\n").encode("ascii")

def pmu_adapter(raw):
    tree=ast.parse(exact(raw,PMU_PATCH_SHA,"PMU adapter generator").decode("ascii"))
    nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PM_ADAPTER" for t in n.targets)]
    if len(nodes)!=1:raise ValueError("PMU adapter identity")
    old=ast.literal_eval(nodes[0].value)
    new=once(old,"static uint32_t M085Test3ReadWord(uint32_t address)\n{\n    return XPfw_Read32(address);\n}\n",pmu_record().decode("ascii"))
    return once(new,"m085_t3_final_record(M085Test3ReadWord)","M085Test3FinalRecordFast()").encode("ascii")

def member(t,n):
    if t.getnames().count(n)!=1 or not t.getmember(n).isfile():
        raise ValueError("archive member "+n)
    return t.extractfile(n).read()

def candidate(archive):
    raw=exact(archive.read_bytes(),PHYSICAL_SHA,"physical diagnostic original")
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
        nested=exact(member(t,"receipt/accepted_original_control_snapshot_bl31.tar.gz"),NATIVE_SHA,"nested native original")
    with tarfile.open(fileobj=io.BytesIO(nested),mode="r:gz") as t:
        p=member(t,"receipt/inputs/"+PROVIDER)
        if p!=member(t,"receipt/effective/plat/xilinx/zynqmp/nps1_application/m08_application_provider.h"):
            raise ValueError("provider drift")
        a=member(t,"receipt/inputs/"+PMU_PATCH)
    return {"study_only/m08_application_provider.h":provider(p),
            "pmu_candidate/final_record.inc":pmu_record(),
            "pmu_candidate/PM_ADAPTER.c.txt":pmu_adapter(a)}

def model():
    # All observed exchange time scales with count; everything else fixed.
    service=292932370911/1024/1e6
    exchange=28471723593*1e9/99999000/1024/1e6
    hypothetical=service-exchange+exchange*STUDY_CHECKS/BASELINE_CHECKS
    return {"baseline_exchanges_per_live":BASELINE_CHECKS,"study_exchanges_per_live":STUDY_CHECKS,
            "baseline_exchanges_per_frame":BASELINE_CHECKS*LIVE_PER_FRAME,
            "study_exchanges_per_frame":STUDY_CHECKS*LIVE_PER_FRAME,
            "study_population_exchanges":STUDY_CHECKS*LIVE_PER_FRAME*FRAMES,
            "modeled_mean_ms":hypothetical,"modeled_speedup":service/hypothetical,
            "measured_speedup":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    files=candidate(a.archive)
    a.out.mkdir()
    for n,b in files.items():
        dst=a.out/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    (a.out/"manifest.json").write_text(json.dumps({"status":PASS,
        "physical_original_sha256":PHYSICAL_SHA,"native_original_sha256":NATIVE_SHA,
        "source_sha256":{n:sha(v) for n,v in files.items()},
        "coalesced_provider_test_only":True,"transient_readiness_equivalence_proved":False,
        "pmu_candidate_preserves_all_record_reads":True,"native_built":False,
        "physical_authorized":False,"model":model()},indent=2,sort_keys=True)+"\n")
    print(PASS)

if __name__=="__main__":raise SystemExit(main())
