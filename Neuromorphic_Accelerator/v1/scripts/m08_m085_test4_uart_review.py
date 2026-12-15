#!/usr/bin/env python3
"""Full Test4 physical UART reviewer, numerical oracle and final pool."""
import re
import m08_m085_test3_uart_review as uart
import m08_m085_test3_xmpu_review as corrected
import m08_m085_full_capture as full

PROFILE="VOLATILE_JTAG_TEST4_FULL_INFERENCE"
COUNTERS="M085_FULL owner counters commands=75 captures=25"
BEGIN="M085_CAPTURE_BEGIN bytes=71936"
COUNTER_RE=re.compile(r"M085_FULL owner counters commands=([0-9]+) captures=([0-9]+)")

def counters(s,owner,success):
    uart.require(s.count("M085_FULL owner counters")==1,"full owner counters absent or repeated")
    m=COUNTER_RE.search(s)
    uart.require(m is not None and s[m.end():].startswith("\n"),"malformed full owner counters")
    c,n=map(int,m.groups())
    uart.require(0<=c<=75 and 0<=n<=25 and n<=c//3 and
                 m.start()<uart.one(s,owner),"full owner counter bounds/order")
    if success:
        uart.require((c,n)==(75,25) and
                     uart.one(s,COUNTERS)>s.index("M085_TEST3 STATUS 00000073"),"full owner count/order")
    return c,n

def review_success(raw):
    s=corrected.strip_ready(corrected.normalize(raw))
    uart.require(not uart.FAULT.search(s),"fault or unavailable capture")
    corrected.check_boot(s)
    seq=uart.check_provider(s)
    commands,captures=counters(s,uart.OWNER,True)
    lines=s.splitlines()
    starts=[i for i,line in enumerate(lines) if line==BEGIN]
    ends=[i for i,line in enumerate(lines) if line==uart.END]
    uart.require(s.count("M085_CAPTURE_BEGIN")==s.count("M085_CAPTURE_END")==1 and
                 len(starts)==len(ends)==1 and ends[0]-starts[0]==1125,"full capture frame")
    uart.require(uart.one(s,uart.boot.INIT)<uart.one(s,BEGIN)<uart.one(s,uart.END)<uart.one(s,uart.boot.IDLE),"full capture order")
    rows=lines[starts[0]+1:ends[0]]
    uart.require(all(re.fullmatch("[0-9a-f]{128}",row) for row in rows),"malformed full capture row")
    data=bytes.fromhex("".join(rows))
    numeric=full.review(data)
    return {"status":"TEST4_UART_AND_CAPTURE_MATCH","profile":PROFILE,
            "commands":commands,"captures":captures,"last_observed_pmu_sequence":seq,
            "capture_bytes":len(data),"numerical_review":numeric,
            "expected_axi_read_bytes":12800,"expected_axi_write_bytes":6400,
            "physical_ddr_verified":False,"allocation_release_authorized":False,
            "physical_release":False,"boot_authorized":False},data

def review_fault(raw):
    result=corrected.review_fault(raw)
    s=corrected.normalize(raw)
    commands,captures=counters(s,corrected.FAULT_OWNER,False)
    uart.require(s.index("M085_FULL owner counters")>s.index("M085_TEST3 LIVE_FAILED"),"fault counter order")
    return dict(result,profile=PROFILE,commands=commands,captures=captures)
