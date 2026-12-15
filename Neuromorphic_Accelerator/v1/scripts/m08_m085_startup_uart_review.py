#!/usr/bin/env python3
"""Read-only first-cause decode and strict two-phase UART acceptance."""
import argparse
import json
from pathlib import Path
import re

from m08_m085_deny_uart_review import review_uart, NS, RUNTIME, INIT, IDLE

# bit 9 is sampled operational_resetn; bit 10 is sampled operational_seen.
CAUSES=("source_fault","downstream_fault","unexpected_generation","reset_loss",
        "dirty_initial_cut","source_nonquiet","downstream_nonquiet",
        "source_counts_nonzero","downstream_counts_nonzero","operational_resetn",
        "operational_seen","generation_nonzero","publication_seen")

def decode(word):
    if word>>16!=0x4d08:raise ValueError("unknown startup diagnostic signature")
    first=bool(word&0x2000);bits=word&0x1fff
    if (not first and bits) or (first and not bits&0x1f):
        raise ValueError("inconsistent first-cause encoding")
    return {"word":f"{word:08x}","operational_resetn":bool(word&0x8000),
            "operational_seen":bool(word&0x4000),"first_cause_valid":first,
            "first_edge_context":[name for i,name in enumerate(CAUSES) if bits&(1<<i)]}

def review(raw):
    result={"status":"INCOMPLETE_OR_FAILED","arm_enabled":False,"physical_release":False,
            "observations":[]}
    try:
        s=raw.decode("ascii")
        if any(ord(c)<32 and c not in "\r\n\t" for c in s):
            raise ValueError("unexpected control bytes")
        for m in re.finditer(r"M085_CSR_READ_VALUE (a4001010|a40010f0) ([0-9a-fA-F]{8})(?=\s|$)",s):
            addr,value=m.groups()
            row={"address":addr,"value":value}
            if addr=="a40010f0":row["diagnostic"]=decode(int(value,16))
            result["observations"].append(row)
        # Base reviewer rejects all panics, capture, invalid PS/XMPU checks,
        # repeated or missing boot/idle markers. Keep parsed cause on failure.
        base=review_uart(raw)
        def one(token):
            if s.count(token)!=1:raise ValueError("missing/repeated "+token)
            return s.index(token)
        order=[]
        for phase in ("EL3_BOOT","LINUX_CLAIM"):
            begin=one(f"M085_CSR_PROBE {phase} BEGIN; ARM disabled")
            end=one(f"M085_CSR_PROBE {phase} PASS status=00000040; ARM disabled")
            if begin>=end:raise ValueError("misordered "+phase)
            reads=re.findall(r"M085_CSR_READ_(BEGIN|VALUE) (a4001010|a40010f0)(?: ([0-9a-fA-F]{8}))?",s[begin:end])
            if reads!=[("BEGIN","a4001010",""),("VALUE","a4001010","00000040"),
                       ("BEGIN","a40010f0",""),("VALUE","a40010f0","4d08c000")]:
                raise ValueError("phase read order/value mismatch "+phase)
            order.extend((begin,end))
        if not one(RUNTIME)<order[0]<order[1]<order[2]<order[3]<one(IDLE):
            raise ValueError("phase outside boot/idle boundaries")
        if len(result["observations"])!=4 or re.search(r"M085_CSR_PROBE [A-Z0-9_]+ FAILED",s):
            raise ValueError("unexpected CSR observation or failure")
        result.update(status="STARTUP_PROBE_UART_MATCHES",boot=base)
    except (ValueError,UnicodeError) as exc:result["error"]=str(exc)
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--uart-log",required=True,type=Path)
    r=review(ap.parse_args().uart_log.read_bytes());print(json.dumps(r,indent=2))
    return 0 if r["status"]=="STARTUP_PROBE_UART_MATCHES" else 1

if __name__=="__main__":raise SystemExit(main())
