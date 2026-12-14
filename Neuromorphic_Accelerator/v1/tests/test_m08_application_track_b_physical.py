"""Scaled host-only numeric and transport gate regressions; no hardware."""
import sys
from pathlib import Path
import tempfile
import struct
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_physical as p
import m08_application_track_b_uart_review as r


class PilotTests(unittest.TestCase):
    def test_scalar_and_complete_trace(self):
        a=[0]*(1000*784);b=[0]*(10*1000)
        a[0]=33;b[0]=9
        expected=r.reference(a,b,bytes([255])+bytes(783))
        counts,pred,rows=expected
        self.assertEqual(counts,(25,)+(0,)*9)
        self.assertEqual(rows[0],(1,1,0))
        self.assertEqual(rows[1000],(0,0,0))
        self.assertEqual(rows[1010+1000],(1,1,0))
        self.assertEqual(rows[25*1010],(25,0,0))
        raw=struct.pack("<17I",1,pred,*counts,*r.COUNTERS,1)+b"".join(struct.pack("<IIi",*x) for x in rows)+struct.pack("<QQ",100,100000100)
        self.assertEqual(len(raw),315204)
        self.assertEqual(r.compare(raw,expected)["trace_fields"],78780)
        for off in (0,4,48,52,56,60,64,68,72,76,len(raw)-17):
            bad=bytearray(raw);bad[off]^=1
            with self.assertRaises(ValueError):r.compare(bad,expected)
        for end in (100,5000000100):
            with self.assertRaises(ValueError):r.compare(raw[:-8]+struct.pack("<Q",end),expected)
        text="\n".join(["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
             "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
             "NOTICE: NPS1 op=1 rc=0 state=1 seq=100","NOTICE: NPS1 op=3 rc=0 state=3 seq=200",
             "M08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1","M08_APPLICATION_INIT",
             "M08_APPLICATION_CAPTURE_BEGIN"]+[raw.hex()[i:i+128] for i in range(0,len(raw)*2,128)]+
             ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS",""])
        self.assertEqual(r.capture(text.encode()),raw)
        for bad in (text.replace("seq=200","seq=100"),text+"kernel panic\n",text.replace("M08_APPLICATION_CAPTURE_END","")):
            with self.assertRaises(ValueError):r.capture(bad.encode())

    def test_word_aligned_transport(self):
        dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
        sha=p.q.sha(dt)
        runner=("linux.dtb 46310 "+sha).encode()
        d={p.q.RUNNER:runner}
        rows=[]
        for n,addr in p.pack.ADDR.items():
            v=dt if n=="linux.dtb" else b"abcd"
            d["payloads/"+n]=v
            row=dict(name=n,bytes=len(v),sha256=p.q.sha(v))
            if addr is not None:row["address"]=addr
            rows.append(row)
        with patch.multiple(p,DT_SHA=sha,RUNNER_SHA=p.q.sha(runner),DDR_BYTES=46312+5*4):
            derived,values,tm=p.transport(d,{"payloads":rows})
            self.assertEqual(values["linux.dtb"],dt+b"\0\0")
            self.assertIn(b"linux.dtb 46312 ",derived)
            self.assertEqual(tm["dt_bound_sha256"],sha)
            bad=[dict(x) for x in rows]
            bad[-1]["address"]+=1
            with self.assertRaises(ValueError):p.transport(d,{"payloads":bad})

    def test_consumed_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            original=p.reserve(base,base/"out","rev",{"runner_sha256":"test"})
            with self.assertRaises(FileExistsError):p.reserve(base,base/"other","rev",{"runner_sha256":"test"})
            self.assertEqual((base/p.ATTEMPT).read_bytes(),original)

    def test_wrong_package(self):
        with self.assertRaises(ValueError):p.validate(Path("."),b"bad","rev")

    def test_archived_smoke_terminal_framing(self):
        marker=b"M085_XSDB_TERMINAL_SMOKE_PASS"
        done=b"Offline XSDB terminal smoke PASS; no board connection attempted."
        for raw in (marker+b"\n"+done+b"\n",
                    marker+b"\r\r\n"+done+b"\n",
                    b"\x1b[?2004h"+marker+b"\r\n\x1b[?2004l\n"+done+b"\n",
                    b"\r\n\x1b[0m"+marker+b"\x1b[0m\r\n"+done+b"\n"):
            with self.subTest(raw=raw):p.verify_smoke_log(raw)
        for raw in (marker+done,marker+b"\n",done+b"\n"+marker,
                    marker+b"\n"+marker+b"\n"+done,
                    marker+b"\nERROR: connection failed\n"+done,
                    marker+b"\x1b[2J\n"+done,
                    marker[:5]+b"\x1b[0m"+marker[5:]+b"\n"+done,
                    marker+b"\n"+done+b"\n\x00"):
            with self.subTest(raw=raw),self.assertRaises(ValueError):p.verify_smoke_log(raw)

    def test_timer_scope(self):
        text=b"arch_timer: cp15 timer(s) running at 99.99MHz (phys).\nclocksource: Switched to clocksource arch_sys_counter\nM08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1\n"
        self.assertEqual(p.timer_evidence(text)["clocksource"],"arch_sys_counter")
        with self.assertRaises(ValueError):p.timer_evidence(text.replace(b"99.99",b"100.00"))


if __name__=="__main__":unittest.main()
