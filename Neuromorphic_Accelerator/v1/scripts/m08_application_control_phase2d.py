#!/usr/bin/env python3
"""Phase 2D exact-route A53 polling source candidate; both MMIO reads retained."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

import m08_application_control_phase2c_irq_physical as prior
from m08_m085_boot_integration_review import find_archive

q=prior.q
ROOT=q.ROOT
PHYSICAL_SHA="08ae544f77f39837a5db717b5680fd09d409f62fd5f66be67c0db95c1e431728"
PHYSICAL_BYTES=82059798
PHYSICAL_OWNER="4ffff987161515f3df22de9f78f4bd60706371e7"
GUARD_SHA="fafc7826361df7e01ceb16d312acb99442680ccb513b955f0458072e80254a77"
IPI="plat/xilinx/common/pm_service/pm_ipi.c"
VENDOR_IPI="plat/xilinx/common/ipi.c"
TABLE="plat/xilinx/zynqmp/zynqmp_ipi.c"
IDS="plat/xilinx/zynqmp/include/plat_ipi.h"
ORIGINAL_SHA="99f578d9bb788d010daef2dbb4e34cd835eb6a3cba7b9c3d7562211eb382b51a"
PINS={VENDOR_IPI:"26a02982c6d511171bf3a18cca75db4874a1b055649c58b4d50380746c63f6b9",
      TABLE:"65a30a4adb4c8983d3ec8d57e98a7a8f0e57e1daf41a422d126b7d05bbe0911a",
      IDS:"f3ef1cd30c0b2c4a2fe3149628c09253a28646e305c54d984a292adf4f55a5b2"}
ANCHOR=b"int m085_test3_exchange_fixed(const uint32_t req[7],uint32_t res[7]);\n"
CALL=b"ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING"
HELPER=b"""/* Exact ZynqMP APU -> PMU0 route, admitted by the pinned platform table.
 * Preserve the ordered OBR and ISR reads; only SEND_PENDING is consumed.
 * Do not change the generic mailbox status API or other callers. */
static inline uint32_t m085_test3_pending_fixed(void)
{
    uint32_t obr=mmio_read_32(0xff300004U);
    (void)mmio_read_32(0xff300010U);
    return (obr & 0x00010000U) != 0U;
}
"""
SELF="scripts/m08_application_control_phase2d.py"
TEST="tests/test_m08_application_control_phase2d.py"
PASS="M08_PHASE2D_FIXED_ROUTE_SOURCE_ONLY"


def specialize(raw):
    q.exact(raw,ORIGINAL_SHA,"accepted Phase 2C effective PM IPI")
    if raw.count(ANCHOR)!=1 or raw.count(CALL)!=2:
        raise ValueError("fixed exchange anchors")
    head,tail=raw.split(ANCHOR)
    if CALL in head or tail.count(CALL)!=2:
        raise ValueError("fixed exchange call extent")
    return head+HELPER+ANCHOR+tail.replace(CALL,b"m085_test3_pending_fixed()")


def route_sources(d):
    for path,sha in PINS.items():
        q.exact(d["upstream/"+path],sha,"pinned IPI route "+path)
    return d["upstream/"+VENDOR_IPI]


def physical_receipt(raw):
    d=q.records(q.exact(raw,PHYSICAL_SHA,"accepted Phase 2C physical",PHYSICAL_BYTES))
    if len(d)!=211 or d["owner_revision.txt"].decode().strip()!=PHYSICAL_OWNER:
        raise ValueError("Phase 2C physical identity")
    r=json.loads(d["application_session_result.json"])
    if (r["status"]!=prior.SUCCESS or r["frames"]!=1024 or r["verified_output_counts"]!=10240 or
            r["sum_service_ns"]!=251293017142 or r["population_span_ns"]!=251294983702 or
            r["rcu_or_lockup_warnings"]!=0 or
            any(r.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved")) or
            r.get("physical_acceptance") is not False):
        raise ValueError("Phase 2C physical terminal")
    q.exact(d["attempt.json"],GUARD_SHA,"consumed IRQ guard")
    return d


def generic_function(raw):
    # Exact pinned body is compiled, not a handwritten approximation.
    q.exact(raw,PINS[VENDOR_IPI],"vendor status function")
    m=re.search(rb"(?m)^uint32_t ipi_mb_enquire_status\(uint32_t local, uint32_t remote\)\n\{.*?^\}",raw,re.S|re.M)
    if not m:
        raise ValueError("vendor status function extent")
    return m.group()


def differential(raw,candidate,cc="cc"):
    if candidate.count(HELPER)!=1:
        raise ValueError("actual candidate helper absent")
    generic=generic_function(raw)
    pre=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#define PM_RET_SUCCESS 0U
#define IPI_MB_STATUS_SEND_PENDING 1U
#define IPI_MB_STATUS_RECV_PENDING 2U
#define IPI_OBR_OFFSET 4U
#define IPI_ISR_OFFSET 16U
#define IPI_REG_BASE(i) (bases[(i)])
#define IPI_BIT_MASK(i) (masks[(i)])
static const uint32_t bases[]={0xff300000U,0xff310000U,0xff320000U,0xff330000U};
static const uint32_t masks[]={1U,0x100U,0x200U,0x10000U};
static uint32_t values[2],index;
static uint64_t addresses[2];
static uint32_t mmio_read_32(uint64_t addr)
{
    assert(index<2U);
    addresses[index]=addr;
    return values[index++];
}
'''
    post=r'''
static void check(uint32_t a,uint32_t b)
{
    values[0]=a;values[1]=b;index=0;
    uint32_t old=ipi_mb_enquire_status(0U,3U)&IPI_MB_STATUS_SEND_PENDING;
    assert(index==2U && addresses[0]==0xff300004U && addresses[1]==0xff300010U);
    index=0;addresses[0]=addresses[1]=0;
    uint32_t now=m085_test3_pending_fixed();
    assert(index==2U && addresses[0]==0xff300004U && addresses[1]==0xff300010U);
    assert(old==now && now==((a&0x10000U)!=0U));
}
int main(void)
{
    unsigned count=0;
    uint32_t x=0x13579bdfU;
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
    printf("M08_PHASE2D_POLL_DIFFERENTIAL_PASS cases=%u ordered_reads=2\n",count);
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);src=t/"poll.c";exe=t/"poll"
        src.write_bytes(pre.encode()+generic+b"\n"+HELPER+post.encode())
        subprocess.run([cc,"-std=c11","-O2","-Wall","-Wextra","-Werror",str(src),"-o",str(exe)],check=True,timeout=30)
        text=subprocess.check_output([str(exe)],timeout=30)
    if text!=b"M08_PHASE2D_POLL_DIFFERENTIAL_PASS cases=69634 ordered_reads=2\n":
        raise ValueError("differential terminal")
    return text


def source_candidate(base,out):
    raw=find_archive(base,prior.ARCHIVE,PHYSICAL_SHA).read_bytes()
    phys=physical_receipt(raw)
    pack_raw=q.exact(phys["accepted_"+prior.candidate.ARCHIVE],prior.PACK_SHA,"accepted IRQ package",prior.PACK_BYTES)
    d=q.records(pack_raw)
    vendor=route_sources(d)
    old=d["effective/"+IPI];new=specialize(old)
    log=differential(vendor,new)
    q.write(out,"pm_ipi.c",new)
    q.write(out,"differential.txt",log)
    q.put_json(out,"result.json",dict(status=PASS,original_sha256=q.sha(old),candidate_sha256=q.sha(new),
        exchange_callsites=2,ordered_reads_per_poll=2,exchanges_per_live=96,physical_release=False))
    print(log.decode(),end="");print(PASS)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_control_phase2d_source_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh Phase 2D source output required")
    source_candidate(base,out)


if __name__=="__main__":main()
