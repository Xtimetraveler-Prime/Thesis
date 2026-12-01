#!/usr/bin/env python3
"""Strict offline Test3 transcript + independent two-page/full-pool oracle.

Does not establish physical provenance on its own, count bus beats from
UART, prove drain or authorize another run. Test3 success requires original
host session/readbacks and exact bound firmware review separately.
"""
import argparse
import json
from pathlib import Path
import re
import m08_m085_deny_uart_review as boot
import m08_m085_qualified_uart_review as qualified
import m08_m085_commission_capture as capture

PROFILE="VOLATILE_JTAG_TEST3_COMMISSION"
PASS="TEST3_UART_AND_CAPTURE_MATCH"
READY="M085_TEST3 PROFILE_READY; supervised cold session only"
OWNER="M085 owner terminal rc=0 state=5 capture_valid=1"
BEGIN="M085_CAPTURE_BEGIN bytes=66048"
END="M085_CAPTURE_END"
FAULT=re.compile(r"(?i)M085_STARTUP_QUALIFY FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|"
                 r"(?:^|\s)PANIC(?:\s|:|$)|\bSError\b|unhandled exception|"
                 r"M085_CAPTURE_UNAVAILABLE|M085_SYSFS_MOUNT_FAILED|"
                 r"M085 capture export failed|BL31: Secure code at")
STATUS=re.compile(r"M085_TEST3 STATUS ([0-9a-f]{8}) seq=([1-9][0-9]*)")
SEAL=re.compile(r"M085_TEST3 PMU_SEAL seq=([1-9][0-9]*) state=1")
OP=re.compile(r"M085_TEST3 OP ([13]) rc=0 state=([12]) seq=([1-9][0-9]*)")
ARM=re.compile(r"M085_TEST3 ARM_WRITE a4001000 00000001 seq=([1-9][0-9]*)")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def one(s,marker):
    require(s.count(marker)==1,"missing or repeated marker: "+marker)
    return s.index(marker)

def check_boot(s):
    rows=list(boot.PS_RE.finditer(s))
    require(s.count("M085_PS ")==len(rows)==10,"not ten original PS readbacks")
    for match,(address,mask,expected) in zip(rows,boot.ps_expected()):
        a,v,m,e=map(lambda x:int(x,16),match.groups())
        require((a,m,e)==(address,mask,expected) and v&m==e,"PS readback mismatch")
    locks=list(boot.XMPU_RE.finditer(s))
    require(s.count("M085 HP0 XMPU3 ctrl=")==len(locks)==1 and
            tuple(int(x,16) for x in locks[0].groups())==(8,0x100000,1,0),"XMPU mismatch")
    order=[one(s,boot.STAGE),one(s,boot.FINAL)]+[m.start() for m in rows]+[
        one(s,boot.HANDOFF),locks[0].start(),one(s,boot.LOCKED),one(s,boot.NS),one(s,boot.RUNTIME)]
    require(order==sorted(set(order)),"boot marker order")
    expected=qualified.expected_events()[:-3]+[(boot.INIT,None,None),(boot.IDLE,None,None)]
    actual=list(qualified.events(s))
    require(len(actual)==len(expected),"qualification event count")
    for observed,(prefix,mask,value) in zip(actual,expected):
        if mask is None:
            require(observed==prefix,"qualification marker: "+prefix)
        else:
            tail=observed[len(prefix):]
            require(observed.startswith(prefix) and re.fullmatch("[0-9a-f]{8}",tail) and
                    int(tail,16)&mask==value,"qualification read: "+prefix)

def check_provider(s):
    entries=[]
    for line in s.splitlines():
        if "M085_TEST3" in line:
            require(line.count("M085_TEST3")==1,"repeated provider marker")
            entries.append(line[line.index("M085_TEST3"):].strip())
    require(len(entries) in (8,9) and entries[0]==READY,"provider event count/readiness")
    require(one(s,"M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled")<
            one(s,READY)<one(s,"M085_CSR_PROBE LINUX_CLAIM BEGIN; ARM disabled"),
            "profile readiness order")
    # After the pre-ARM CLAIM probe: seal, cap, CLAIM, one ARM, initial,
    # ARM success, optional transient published-before-grant, grant.
    specs=[(SEAL,(),1),(STATUS,("00000040",),None),(OP,("1","1"),None),
           (ARM,(),None),(STATUS,("0000004b",),None),(OP,("3","2"),None)]
    if len(entries)==9:specs.append((STATUS,("0000006b",),None))
    specs.append((STATUS,("00000073",),None))
    last=0;pos=one(s,"M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled")
    for event,(pattern,values,first) in zip(entries[1:],specs):
        m=pattern.fullmatch(event)
        require(m is not None and m.groups()[:-1]==values,"unexpected provider event: "+event)
        seq=int(m.groups()[-1])
        require(last<seq<=0xffffffff and (first is None or seq==first),"provider sequence")
        where=one(s,event)
        require(pos<where,"provider event order")
        last=seq;pos=where
    require(s.count("M085 owner terminal")==1 and pos<one(s,OWNER)<one(s,boot.INIT),
            "owner completion absent or out of order")
    return last

def decode_frame(s):
    lines=s.replace("\r","").splitlines()
    starts=[i for i,l in enumerate(lines) if l==BEGIN]
    ends=[i for i,l in enumerate(lines) if l==END]
    require(s.count("M085_CAPTURE_BEGIN")==s.count("M085_CAPTURE_END")==1 and
            len(starts)==len(ends)==1 and ends[0]-starts[0]==1033,"not one complete capture frame")
    require(one(s,boot.INIT)<one(s,BEGIN)<one(s,END)<one(s,boot.IDLE),"capture order")
    rows=lines[starts[0]+1:ends[0]]
    require(all(re.fullmatch("[0-9a-f]{128}",row) for row in rows),"malformed capture row")
    data=bytes.fromhex("".join(rows))
    require(len(data)==66048,"capture size")
    return data

def review(raw):
    s=raw.decode("ascii")
    require(not any(ord(c)<32 and c not in "\t\r\n" for c in s),"UART control bytes")
    require(not FAULT.search(s),"fault or unavailable capture")
    check_boot(s)
    seq=check_provider(s)
    data=decode_frame(s)
    numeric=capture.review(data)
    return {"status":PASS,"profile":PROFILE,"last_observed_pmu_sequence":seq,
            "qualification_callback_reads":210,"qualification_secure_reads":10,
            "arm_writes":1,"capture_bytes":len(data),"numerical_review":numeric,
            "expected_axi_read_bytes":1024,"expected_axi_write_bytes":512,
            "physical_ddr_verified":False,"physical_release":False,
            "allocation_release_authorized":False,"boot_authorized":False},data

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uart-log",type=Path,required=True)
    ap.add_argument("--capture-out",type=Path)
    a=ap.parse_args()
    try:
        result,data=review(a.uart_log.read_bytes())
        if a.capture_out:
            with a.capture_out.open("xb") as f:f.write(data)
    except (ValueError,OSError) as exc:
        result={"status":"INCOMPLETE_OR_FAILED","error":str(exc),"physical_ddr_verified":False,
                "physical_release":False,"allocation_release_authorized":False}
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1

if __name__=="__main__":raise SystemExit(main())
