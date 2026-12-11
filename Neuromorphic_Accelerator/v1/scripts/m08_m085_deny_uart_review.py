#!/usr/bin/env python3
"""Offline decoder of one original deny-only UART session.
A complete transcript is diagnostic evidence, not proof of physical
isolation, cold POR, safe cooling, source identity, or authority to ARM.
"""
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
STAGE="M085 JTAG STAGING ONLY"
FINAL="M085 JTAG FINAL DENY HANDOFF"
HANDOFF="M085: volatile JTAG deny-only handoff; ARM disabled"
LOCKED="M085: HP0 XMPU3 locked; ARM still disabled"
NS="BL31: Non secure code at 0x8000000"
RUNTIME="M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled"
INIT="M085_RESEARCH_INIT"
UNAVAILABLE="M085_CAPTURE_UNAVAILABLE"
IDLE="M085_INIT_IDLE_NO_COMMANDS"
PS_RE=re.compile(r"M085_PS ([0-9a-fA-F]{8}) ([0-9a-fA-F]{8}) mask=([0-9a-fA-F]{8}) expected=([0-9a-fA-F]{8})")
XMPU_RE=re.compile(r"M085 HP0 XMPU3 ctrl=([0-9a-fA-F]{8}) poison=([0-9a-fA-F]{8}) lock=([0-9a-fA-F]{8}) isr=([0-9a-fA-F]{8})")
FORBIDDEN=re.compile(r"(?im)M085_CAPTURE_(?:BEGIN|END)|M085_SYSFS_MOUNT_FAILED|Kernel panic|Unhandled Exception|Unhandled SError|(?:^|\s)PANIC(?:\s|:|$)|BL31: Secure code at")

def ps_expected():
    header=(ROOT/"firmware/tfa2025_2/m085_ps_route_readback.h").read_text()
    rows=re.findall(r"\{(0x[0-9a-f]+)U,(0x[0-9a-f]+)U,(0x[0-9a-f]+)U\}",header)
    result=[tuple(int(v,16) for v in row) for row in rows]
    if len(result)!=10 or len({r[0] for r in result})!=10:
        raise ValueError("PS expected table changed")
    return result

def review_uart(raw):
    # No sanitizing a corrupt UART transcript into a success.
    s=raw.decode("ascii")
    if any(ord(c)<32 and c not in "\t\r\n" for c in s):
        raise ValueError("unexpected control bytes in UART log")
    if FORBIDDEN.search(s):raise ValueError("fault, unexpected capture, or failed sysfs mount in UART")
    def one(token):
        if s.count(token)!=1:raise ValueError("missing or repeated boot marker: "+token)
        return s.index(token)
    stage,final,handoff,locked,ns,runtime,init,unavailable,idle=map(one,
        (STAGE,FINAL,HANDOFF,LOCKED,NS,RUNTIME,INIT,UNAVAILABLE,IDLE))
    rows=list(PS_RE.finditer(s))
    if s.count("M085_PS ")!=10 or len(rows)!=10:
        raise ValueError("not exactly ten PS readbacks")
    values=[]
    for match,(address,mask,expected) in zip(rows,ps_expected()):
        a,v,m,e=(int(x,16) for x in match.groups())
        if (a,m,e)!=(address,mask,expected) or v&m!=e:
            raise ValueError("PS register mismatch at "+hex(a))
        values.append({"address":a,"observed":v,"mask":m,"expected":e})
    locks=list(XMPU_RE.finditer(s))
    if s.count("M085 HP0 XMPU3 ctrl=")!=1 or len(locks)!=1:
        raise ValueError("not exactly one XMPU report")
    lock=locks[0]
    if tuple(int(x,16) for x in lock.groups())!=(8,0x100000,1,0):
        raise ValueError("XMPU control/poison/lock/ISR mismatch")
    order=[stage,final]+[m.start() for m in rows]+[handoff,lock.start(),locked,ns,runtime,init,unavailable,idle]
    if order!=sorted(set(order)):raise ValueError("out-of-order boot markers")
    return {"status":"DENY_UART_TRANSCRIPT_MATCHES","ps_registers":values,
            "hp0_xmpu":{"ctrl":8,"poison":0x100000,"lock":1,"isr":0},
            "capture_unavailable":True,"pid1_idle":True,
            "physical_release":False,"arm_enabled":False,"boot_authorized":False,
            "limitations":"transcript only; independent physical and provenance review required"}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uart-log",type=Path,required=True)
    a=ap.parse_args()
    try:
        r=review_uart(a.uart_log.read_bytes())
    except (ValueError,UnicodeError,OSError) as exc:
        print(json.dumps({"status":"INCOMPLETE_OR_FAILED","error":str(exc),
                          "physical_release":False,"arm_enabled":False},indent=2))
        return 1
    print(json.dumps(r,indent=2));return 0

if __name__=="__main__":raise SystemExit(main())
