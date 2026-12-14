#!/usr/bin/env python3
"""Phase 2D.2 OBR-only poll study. Source/native review only, no release."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import m08_application_control_phase2d_physical as prior
from m08_m085_boot_integration_review import find_archive

q=prior.q
ROOT=q.ROOT
PHYSICAL_SHA="3b4bc65328918b3f795272c3a9e2254829ecbe4516d9dd1d48f87068d33e81fa"
PHYSICAL_BYTES=83292481
PHYSICAL_OWNER="59fd47f0bf0b6890311d6ea29996b4cac8345768"
GUARD_SHA="7d7797ea91d3d356022f4b099d1f8ec006188df744f934ab5fe8119727e67390"
IPI=prior.candidate.s.IPI
ORIGINAL_SHA=prior.SOURCE_SHA
CANDIDATE_SHA="67b71450e4be401a4911423b9da69c1330ede3985e4f262407055112560b8715"
OLD=prior.candidate.s.HELPER
READ=b"    (void)mmio_read_32(0xff300010U);\n"
OLD_COMMENT=b" * Preserve the ordered OBR and ISR reads; only SEND_PENDING is consumed.\n"
NEW_COMMENT=b" * Only OBR SEND_PENDING is consumed; receiver ISR is write-to-clear.\n"
NEW=OLD.replace(READ,b"").replace(OLD_COMMENT,NEW_COMMENT)
SELF="scripts/m08_application_control_phase2d2.py"
TEST="tests/test_m08_application_control_phase2d2.py"
PASS="M08_PHASE2D2_OBR_ONLY_SOURCE_REVIEW"


def specialize(raw):
    q.exact(raw,ORIGINAL_SHA,"accepted two-read effective IPI")
    if OLD.count(READ)!=1 or raw.count(OLD)!=1 or raw.count(READ)!=1:
        raise ValueError("exact polling helper extent")
    return q.exact(raw.replace(OLD,NEW,1),CANDIDATE_SHA,"OBR-only candidate")


def physical_receipt(raw):
    d=q.records(q.exact(raw,PHYSICAL_SHA,"accepted Phase 2D.1 physical",PHYSICAL_BYTES))
    if len(d)!=218 or d["owner_revision.txt"].decode().strip()!=PHYSICAL_OWNER:
        raise ValueError("Phase 2D.1 physical identity")
    r=json.loads(d["application_session_result.json"])
    if (r["status"]!=prior.SUCCESS or r["frames"]!=1024 or r["verified_output_counts"]!=10240
        or r["sum_service_ns"]!=251305588979 or r["population_span_ns"]!=251307569988
        or r["rcu_or_lockup_warnings"]!=0 or r["physical_acceptance"] is not False
        or any(r.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved"))):
        raise ValueError("Phase 2D.1 physical terminal")
    q.exact(d["attempt.json"],GUARD_SHA,"consumed Phase 2D.1 guard")
    return d


def differential(original,candidate,cc="cc"):
    """Same OBR samples and nonfaulting MMIO: equal decisions, exactly one less read.
    Receiver state is modeled as write-to-clear, not read-to-clear. Does not prove
    equal physical sampling instants, bus-error coverage or total exchange time.
    """
    if original.count(OLD)!=1 or candidate.count(NEW)!=1 or READ in candidate:
        raise ValueError("actual helper extent")
    pre=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static uint32_t obr,isr,reads;
static uint64_t addresses[2];
static uint32_t mmio_read_32(uint64_t addr) {
    assert(reads<2U); addresses[reads++]=addr;
    if(addr==0xff300004U)return obr;
    assert(addr==0xff300010U);return isr;
}
'''
    post=r'''
static void check(uint32_t a,uint32_t b) {
    obr=a;isr=b;reads=0;
    uint32_t old=old_pending();
    assert(reads==2U && addresses[0]==0xff300004U && addresses[1]==0xff300010U);
    assert(isr==b);
    reads=0;addresses[0]=addresses[1]=0;
    uint32_t now=m085_test3_pending_fixed();
    assert(reads==1U && addresses[0]==0xff300004U && addresses[1]==0U);
    assert(isr==b && old==now && now==((a&0x10000U)!=0U));
}
int main(void) {
    unsigned count=0;uint32_t x=0x13579bdfU;
    for(unsigned a=0;a<32;a++)for(unsigned b=0;b<32;b++)
        for(unsigned flags=0;flags<4;flags++){
            check(((1U<<a)&~0x10000U)|((flags&1U)<<16),
                  ((1U<<b)&~0x10000U)|((flags&2U)<<15));count++;
        }
    for(unsigned i=0;i<65536U;i++){
        x=x*1664525U+1013904223U;uint32_t a=x;
        x=x*1664525U+1013904223U;check(a,x);count++;
    }
    check(0,0);check(~0U,~0U);count+=2;
    printf("M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=%u reads=2_to_1\n",count);
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);src=t/"poll.c";exe=t/"poll"
        src.write_bytes(pre.encode()+OLD.replace(b"m085_test3_pending_fixed",b"old_pending")+NEW+post.encode())
        subprocess.run([cc,"-std=c11","-O2","-Wall","-Wextra","-Werror",str(src),"-o",str(exe)],check=True,timeout=30)
        log=subprocess.check_output([str(exe)],timeout=30)
    if log!=b"M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=69634 reads=2_to_1\n":
        raise ValueError("differential terminal")
    return log


def source_candidate(base,out):
    phys=physical_receipt(find_archive(base,prior.ARCHIVE,PHYSICAL_SHA).read_bytes())
    raw=q.exact(phys["accepted_"+prior.candidate.ARCHIVE],prior.PACK_SHA,"accepted Phase 2D.1 native",prior.PACK_BYTES)
    d=q.records(raw)
    old=d["effective/"+IPI];new=specialize(old)
    log=differential(old,new)
    q.write(out,"pm_ipi.c",new)
    q.write(out,"differential.txt",log)
    q.put_json(out,"result.json",dict(status=PASS,original_sha256=q.sha(old),candidate_sha256=q.sha(new),
        exchange_callsites=2,ordered_reads_per_poll=1,exchanges_per_live=96,
        conditional_nonfaulting_mmio=True,physical_release=False))
    print(log.decode(),end="");print(PASS)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True);out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_control_phase2d2_source_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh Phase 2D.2 source output required")
    source_candidate(base,out)


if __name__=="__main__":main()
