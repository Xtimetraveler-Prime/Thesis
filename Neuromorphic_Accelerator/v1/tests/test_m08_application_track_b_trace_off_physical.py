"""Offline three-frame physical gate regressions; never launch XSDB."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_trace_off_physical as p
import m08_application_track_b_trace_off_uart_review as r

def sample():
    counts=(25,)+(0,)*9
    expected=[(counts,0,())]*3
    raw=b"".join(struct.pack("<17IQQ",i+1,0,*counts,*r.COUNTERS,0,100+i*1000,500+i*1000) for i in range(3))
    return raw,expected

def uart(raw):
    return ("\n".join(["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
        "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
        "NOTICE: NPS1 op=1 rc=0 state=1 seq=100","NOTICE: NPS1 op=3 rc=0 state=3 seq=200",
        "M08_APPLICATION_OWNER terminal rc=0 frames=3 capture=1 retained=1","M08_APPLICATION_INIT",
        "M08_APPLICATION_CAPTURE_BEGIN"]+[raw.hex()[i:i+128] for i in range(0,len(raw)*2,128)]+
        ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS",""])).encode()

class TraceOffTests(unittest.TestCase):
    def test_capture_and_numeric(self):
        raw,expected=sample()
        self.assertEqual(r.capture(uart(raw)),raw)
        got=r.compare(raw,expected)
        self.assertEqual((got["count_comparisons"],got["commands"],got["reported_axi_bytes"]),(30,81,7997184))
        self.assertEqual(got["trace_rows"],0)
        for i in range(3):
            for off in (0,4,8,48,52,56,60,64):
                bad=bytearray(raw);bad[84*i+off]^=1
                with self.assertRaises(ValueError):r.compare(bad,expected)
        for bad in (raw[:-1],raw[84:168]+raw[:84]+raw[168:],
                    raw[:84+68]+struct.pack("<Q",499)+raw[84+76:],
                    raw[:76]+struct.pack("<Q",5000000100)+raw[84:]):
            with self.assertRaises(ValueError):r.compare(bad,expected)
        for bad in (uart(raw).replace(b"frames=3",b"frames=1"),uart(raw)+b"kernel panic\n",
                    uart(raw).replace(b"seq=200",b"seq=100"),uart(raw).replace(b"M08_APPLICATION_CAPTURE_END",b"")):
            with self.assertRaises(ValueError):r.capture(bad)

    def test_reference_causality(self):
        a=[0]*(1000*784);b=[0]*(10*1000);a[0]=33;b[0]=9
        counts,pred,rows=r.reference(a,b,bytes([255])+bytes(783))
        self.assertEqual((counts,pred),((25,)+(0,)*9,0))
        self.assertEqual(rows[1000],(0,0,0))
        self.assertEqual(rows[2010],(1,1,0))
        self.assertEqual(r.reference(a,b,bytes(784))[0],(0,)*10)

    def test_transport_exact_pad(self):
        dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
        d={"bound_linux.dtb":dt,p.q.RUNNER:b"runner"};rows=[]
        for n,addr in p.pack.ADDR.items():
            v=dt+b"\0\0" if n=="linux.dtb" else b"abcd"
            d["payloads/"+n]=v
            row=dict(name=n,bytes=len(v),sha256=p.q.sha(v))
            if addr is not None:row["address"]=addr
            rows.append(row)
        with patch.multiple(p,DT_SHA=p.q.sha(dt),RUNNER_SHA=p.q.sha(b"runner"),DDR_BYTES=46312+5*4):
            self.assertEqual(p.transport(d,{"payloads":rows})[1]["linux.dtb"],dt+b"\0\0")
            d["payloads/linux.dtb"]=dt+b"\0\1"
            with self.assertRaises(ValueError):p.transport(d,{"payloads":rows})

    def test_guard_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            raw=p.reserve(base,base/"out","rev",{"runner_sha256":"test"})
            self.assertEqual(json.loads(raw)["frames"],3)
            self.assertIs(json.loads(raw)["hardware_trace"],False)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"other","rev",{"runner_sha256":"test"})
            self.assertEqual((base/p.ATTEMPT).read_bytes(),raw)

    def test_wrong_pack_smoke_timer(self):
        with self.assertRaises(ValueError):p.validate(Path("."),b"bad","rev")
        smoke=b"\r\r\x1b[K\rM085_XSDB_TERMINAL_SMOKE_PASS\r\r\r\nOffline XSDB terminal smoke PASS; no board connection attempted.\n"
        p.verify_smoke_log(smoke)
        with self.assertRaises(ValueError):p.verify_smoke_log(smoke+b"\n")
        text=b"arch_timer: cp15 timer(s) running at 99.99MHz (phys).\nclocksource: Switched to clocksource arch_sys_counter\nM08_APPLICATION_OWNER terminal rc=0 frames=3 capture=1 retained=1\n"
        self.assertEqual(p.timer_evidence(text)["clocksource"],"arch_sys_counter")
        with self.assertRaises(ValueError):p.timer_evidence(text.replace(b"99.99",b"100.00"))

if __name__=="__main__":unittest.main()
