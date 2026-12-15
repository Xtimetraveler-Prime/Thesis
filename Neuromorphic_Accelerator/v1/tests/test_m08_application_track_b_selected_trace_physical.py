"""Exact selected-trace physical gate tests, no board or XSDB access."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_selected_trace_physical as p
import m08_application_track_b_selected_trace_uart_review as r


def sample():
    # Real independent synthetic scalar recurrence; no original trained arrays.
    a=[0]*(1000*784);a[0]=33
    b=[0]*10000;b[0]=9
    expected=r.pilot.reference(a,b,bytes([255])+bytes(783))
    counts,pred,trace=expected
    body=b"".join(struct.pack("<IIi",*row) for row in trace)
    raw=struct.pack("<17I",1,pred,*counts,*r.pilot.COUNTERS,1)+body+struct.pack("<QQ",100,500)
    return raw,expected,r.pilot.sha(body)


def uart(raw):
    return ("\n".join(["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
        "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
        "NOTICE: NPS1 op=1 rc=0 state=1 seq=100","NOTICE: NPS1 op=3 rc=0 state=3 seq=200",
        "M08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1","M08_APPLICATION_INIT",
        "M08_APPLICATION_CAPTURE_BEGIN"]+[raw.hex()[i:i+128] for i in range(0,len(raw)*2,128)]+
        ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS",""])).encode()


class SelectedPhysicalTests(unittest.TestCase):
    def test_exact_trace_and_faults(self):
        raw,expected,digest=sample()
        self.assertEqual(r.capture(uart(raw)),raw)
        with patch.object(r,"REFERENCE_SHA",digest):
            checked=r.compare(raw,expected)
            self.assertEqual((checked["ordinal"],checked["trace_rows"],checked["trace_fields"]),(1023,26260,78780))
            self.assertEqual(checked["trace_sha256"],digest)
            for off in (0,4,8,48,52,56,60,64,68,72,76,68+12*1010, len(raw)-17):
                bad=bytearray(raw);bad[off]^=1
                with self.assertRaises(ValueError):r.compare(bad,expected)
            for bad in (raw[:-1],raw[:-8]+struct.pack("<Q",5000000100)):
                with self.assertRaises(ValueError):r.compare(bad,expected)
        with self.assertRaises(ValueError):r.compare(raw,expected)
        for bad in (uart(raw)+b"kernel panic\n",uart(raw).replace(b"seq=200",b"seq=100"),
                    uart(raw).replace(b"frames=1",b"frames=2"),uart(raw).replace(b"M08_APPLICATION_CAPTURE_END",b"")):
            with self.assertRaises(ValueError):r.capture(bad)

    def test_reference_and_workload_admission(self):
        h=b"fixture";pixel=bytes(784);digest=r.pilot.sha(pixel)
        w=dict(header_sha256=r.pilot.sha(h),selected_pixels_sha256=digest,pool_sha256=r.native.selected.b.POOL_SHA,
            effective_weights_sha256=r.native.selected.b.WEIGHT_SHA,comparison_only_oracle_sha256=r.native.selected.b.ORACLE_SHA,
            trace=True,first=1023,frames=1,hidden=1000,lanes=8,window=97536,physical_authorized=False)
        ref=dict(ordinal=1023,TRAIN_source_index=42925,pixels_sha256=digest,counts=list(r.COUNTS),prediction=0,
            reference_trace_rows=26260,reference_trace_fields=78780,reference_trace_sha256=r.REFERENCE_SHA,
            original_scalar_fnv64="0xF615552903E6C50F",fnv_scope_reproduced=False,accepted_untraced_service_ns=353650857,
            physical_trace_observed=False,comparison_only=True,physical_authorized=False)
        with patch.multiple(r,HEADER_SHA=r.pilot.sha(h),PIXELS_SHA=digest),patch.object(r.pilot,"inputs",return_value=((),(),pixel)):
            self.assertEqual(r.admit(h,json.dumps(w),json.dumps(ref))[2],pixel)
            for key,value in (("first",0),("trace",False),("physical_authorized",True),("selected_pixels_sha256","0"*64)):
                with self.assertRaises(ValueError):r.admit(h,json.dumps(dict(w,**{key:value})),json.dumps(ref))
            for key,value in (("ordinal",0),("TRAIN_source_index",1),("reference_trace_sha256","0"*64),("physical_trace_observed",True)):
                with self.assertRaises(ValueError):r.admit(h,json.dumps(w),json.dumps(dict(ref,**{key:value})))

    def test_guard_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            raw=p.reserve(base,base/"out","rev",{"runner_sha256":p.RUNNER_SHA})
            self.assertEqual(json.loads(raw)["ordinal"],1023)
            self.assertIs(json.loads(raw)["hardware_trace"],True)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"other","rev",{"runner_sha256":p.RUNNER_SHA})
            self.assertEqual((base/p.ATTEMPT).read_bytes(),raw)
            self.assertNotEqual(p.ATTEMPT,p.population.ATTEMPT)
            self.assertNotEqual(p.ATTEMPT,p.trace1.ATTEMPT)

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

    def test_embedded_native_receipt_key_and_identity(self):
        # Actual historical pack writer uses this member, NOT "accepted_"
        # concatenated with the native archive basename. Exercise a sealed
        # ledger roundtrip rather than a fabricated q.records return value.
        raw=b"native fixture"
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            (out/"receipt").mkdir()
            p.q.write(out/"receipt","accepted_original_track_b_selected_trace_tfa_native.tar.gz",raw)
            p.q.seal(out,"fixture.tar.gz")
            d=p.q.records((out/"fixture.tar.gz").read_bytes())
            with patch.multiple(p,NATIVE_SHA=p.q.sha(raw),NATIVE_BYTES=len(raw)):
                self.assertEqual(p.embedded_native(d),raw)
                for bad in ({}, {"accepted_"+p.pack.native.ARCHIVE:raw},
                            {p.NATIVE_MEMBER:raw+b"x"}, {p.NATIVE_MEMBER:b"x"*len(raw)}):
                    with self.assertRaises(ValueError):p.embedded_native(bad)
            with patch.multiple(p,NATIVE_SHA=p.q.sha(raw),NATIVE_BYTES=len(raw)+1):
                with self.assertRaises(ValueError):p.embedded_native(d)

    def test_exact_pack_refusal_and_timer(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaises(ValueError):p.validate(Path("."),b"bad","rev")
            records.assert_not_called()
        self.assertEqual(p.HOST_BACKSTOP_SECONDS,600)
        text=b"arch_timer: cp15 timer(s) running at 99.99MHz (phys).\nclocksource: Switched to clocksource arch_sys_counter\nM08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1\n"
        self.assertEqual(p.timer_evidence(text)["clocksource"],"arch_sys_counter")
        with self.assertRaises(ValueError):p.timer_evidence(text.replace(b"99.99",b"100.00"))

    def test_guard_chain_refusal_before_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with patch.object(p.population,"guards",side_effect=ValueError("missing historical guard")),patch.object(p,"find_archive") as find:
                with self.assertRaisesRegex(ValueError,"historical guard"):p.guards(base,"rev")
                find.assert_not_called()
            self.assertFalse((base/p.ATTEMPT).exists())

if __name__=="__main__":unittest.main()
