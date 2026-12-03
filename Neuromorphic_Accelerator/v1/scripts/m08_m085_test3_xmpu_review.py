#!/usr/bin/env python3
"""Corrected XMPU profile: check actual corrected CSR words, not rewritten logs.

Historical reviewers and their archived input bytes remain unchanged.
"""
import re

import m08_m085_test3_uart_review as uart
import m08_m085_test3_diagnostic_physical as diag
from m08_m085_test3_uart_review import boot,qualified,require,one
from m08_m085_test3_diagnostic_physical import normalize,strip_ready,READY,FAILED,COMPLETE,UNAVAILABLE,FAULT_OWNER

WORD=0x0007fe00
PROFILE="VOLATILE_JTAG_TEST3_XMPU_ADDRESS_CORRECTION"

def expected_events():
    old=qualified.expected_events()
    rows=[]
    count=0
    for prefix,mask,value in old:
        if prefix in ("M085_CSR_READ_VALUE fd030100 ","M085_CSR_READ_VALUE fd030104 "):
            require(mask==0xffffffff and value==0x7fe,"historical XMPU event anchor")
            value=WORD;count+=1
        rows.append((prefix,mask,value))
    require(count==12,"corrected XMPU event inventory")
    return rows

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
    expected=expected_events()[:-3]+[(boot.INIT,None,None),(boot.IDLE,None,None)]
    actual=list(qualified.events(s))
    require(len(actual)==len(expected),"qualification event count")
    for observed,(prefix,mask,value) in zip(actual,expected):
        if mask is None:
            require(observed==prefix,"qualification marker: "+prefix)
        else:
            tail=observed[len(prefix):]
            require(observed.startswith(prefix) and re.fullmatch("[0-9a-f]{8}",tail) and
                    int(tail,16)&mask==value,"qualification read: "+prefix)

def review_fault(raw):
    s=normalize(raw)
    # Preserve the original failure evidence; remove only the expected
    # unavailable-capture marker from the original boot/probe checker.
    uart.require(s.count("M085_CAPTURE_UNAVAILABLE")==1,"fault capture availability marker")
    boot=s.replace("M085_CAPTURE_UNAVAILABLE","")
    uart.require(not uart.FAULT.search(boot) and "M085_CAPTURE_BEGIN" not in s and
                 "M085_CAPTURE_END" not in s and "M085_TEST3 PMU_TRANSPORT_FAILED" not in s,
                 "safety/transport fault or unexpected capture")
    check_boot(boot)
    entries=[]
    for line in s.splitlines():
        marks=list(re.finditer(r"M085_TEST3 |M085_DIAG ",line))
        if marks:
            uart.require(len(marks)==1,"repeated provider marker")
            entries.append(line[marks[0].start():].strip())
    uart.require(len(entries) in (12,13) and entries[:2]==[uart.READY,READY],"diagnostic event inventory")
    fail,diag,live=entries[-3:]
    m=FAILED.fullmatch(fail)
    uart.require(m is not None,"failed LIVE reply")
    seq,event=map(int,m.groups())
    uart.require(seq<=0xffffffff and live=="M085_TEST3 LIVE_FAILED state=5 seq=%d"%seq,"terminal LIVE state")
    prefix=entries[2:-3]
    specs=[(uart.SEAL,(),1),(uart.STATUS,("00000040",),None),(uart.OP,("1","1"),None),
           (uart.ARM,(),None),(uart.STATUS,("0000004b",),None),(uart.OP,("3","2"),None)]
    if len(prefix)==8:specs.append((uart.STATUS,("0000006b",),None))
    specs.append((uart.STATUS,("00000073",),None))
    uart.require(len(prefix)==len(specs),"active generation prefix")
    last=0
    for row,(pattern,values,first) in zip(prefix,specs):
        m=pattern.fullmatch(row)
        uart.require(m is not None and m.groups()[:-1]==values,"provider prefix")
        n=int(m.groups()[-1])
        uart.require(last<n<seq and (first is None or n==first),"provider sequence")
        last=n
    result={"status":"DIAGNOSTIC_EVIDENCE_UNAVAILABLE_WORKLOAD_FAILED",
            "failed_sequence":seq,"event":event,"workload_failed":True,"arm_observed":True,
            "physical_ddr_verified":False,"allocation_release_authorized":False}
    m=UNAVAILABLE.fullmatch(diag)
    if m is not None:
        uart.require(tuple(map(int,m.groups()))==(seq,event),"unavailable echo")
    else:
        m=COMPLETE.fullmatch(diag)
        uart.require(m is not None,"missing or malformed diagnostic record")
        ds,de,bank=map(int,m.groups()[:3])
        status,base,isr,r1,r2,offset=map(lambda x:int(x,16),m.groups()[3:])
        uart.require((ds,de,bank)==(seq,event,6-event),"diagnostic sequence/event/bank")
        allowed=(base in range(0xfd000000,0xfd060000,0x10000) or
                 base in (0xfd5d0000,0xffa70000,0xff980000))
        uart.require((not base and not any((isr,r1,r2,offset))) or
                     (allowed and event==5 and status&0x03000000 and isr),"diagnostic XPU consistency")
        uart.require(base==0xff980000 or not offset,"unexpected XPPU offset")
        result.update(status="DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED",bank=bank,
                      bank_status="%08x"%status,xpu_base="%08x"%base,isr="%08x"%isr,
                      raw1="%08x"%r1,raw2="%08x"%r2,xppu_offset="%08x"%offset)
    markers=["M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled",
             uart.READY,READY,"M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled",
             *prefix,fail,diag,live,FAULT_OWNER,uart.boot.INIT,"M085_CAPTURE_UNAVAILABLE",uart.boot.IDLE]
    positions=[uart.one(s,x) for x in markers]
    uart.require(positions==sorted(set(positions)) and s.count("M085 owner terminal")==1,"terminal marker order")
    return result

def review_success(raw):
    s=strip_ready(normalize(raw))
    require(not uart.FAULT.search(s),"fault or unavailable capture")
    check_boot(s)
    seq=uart.check_provider(s)
    data=uart.decode_frame(s)
    numeric=uart.capture.review(data)
    return {"status":uart.PASS,"profile":PROFILE,"last_observed_pmu_sequence":seq,
            "qualification_callback_reads":210,"qualification_secure_reads":10,
            "arm_writes":1,"capture_bytes":len(data),"numerical_review":numeric,
            "expected_axi_read_bytes":1024,"expected_axi_write_bytes":512,
            "physical_ddr_verified":False,"physical_release":False,
            "allocation_release_authorized":False,"boot_authorized":False},data
