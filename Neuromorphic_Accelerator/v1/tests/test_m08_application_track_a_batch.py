"""Offline four-frame continuation and numerical/structural negative tests."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_batch as b


def fixture():
    a=[0]*(32*784);z=[0]*(10*32)
    a[0]=33;z[0]=9
    pool=bytes([255])+bytes(783)+bytes(784)+bytes([128])+bytes(783)+bytes([64])+bytes(783)+bytes(1020*784)
    records=b"".join(struct.pack("<iiIIiiiI",0,0,0,0,32 if i<32 else 8,0,0,0x10001000) for i in range(42))
    hdr=("#define APP_FRAMES 1U\n"+b.prep.array("app_input_weights","na_s32",a)+
         b.prep.array("app_output_weights","na_s32",z)+b.prep.array("app_records","na_u8",records)+
         b.prep.array("app_pixels","na_u8",pool[:784])).encode()
    w={"profile":"NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY","hidden":32,"lanes":8,"trace":True,
       "window":4608,"first":0,"frames":1,"checkpoint_sha256":b.prep.CHECKPOINT_SHA,
       "effective_weights_sha256":b.prep.WEIGHT_SHA,"pool_sha256":b.q.sha(pool),
       "header_sha256":b.q.sha(hdr),"selected_pixels_sha256":b.q.sha(pool[:784]),"physical_authorized":False}
    return hdr,json.dumps(w).encode(),pool,(a,z,pool[:4*784])


def synthetic_capture(model):
    a,z,pixels=model
    raw=b""
    for i in range(4):
        counts,pred,trace=b.pilot.reference(a,z,pixels[i*784:(i+1)*784])
        raw+=struct.pack("<17I",i+1,pred,*counts,*b.pilot.COUNTERS,1)
        raw+=b"".join(struct.pack("<IIi",*r) for r in trace)
    return raw


def gate_result(raw):
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NPS1 op=1 rc=0 state=1 seq=95","NOTICE: NPS1 op=3 rc=0 state=3 seq=297",
           "npc1: M08_APPLICATION_OWNER terminal rc=0 frames=4 capture=1 retained=1",
           "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN"]
    hexdata=raw.hex()
    lines += [hexdata[i:i+128] for i in range(0,len(hexdata),128)]
    lines += ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS"]
    return "\n".join(lines)+"\n"


def tcl_accept(text):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"uart").write_text(text)
        (root/"gate.tcl").write_text(b.gate()+r'''
set f [open [lindex $argv 0] r]
set text [read $f]
close $f
if {[catch {nps1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
        return subprocess.run(["tclsh",str(root/"gate.tcl"),str(root/"uart")],capture_output=True,timeout=5)


class BatchTests(unittest.TestCase):
    def test_wrong_pilot_refused(self):
        with patch.object(b.q,"records") as parse:
            with self.assertRaisesRegex(ValueError,"accepted original physical Track A pilot"):
                b.accepted_pilot(b"wrong","rev")
            parse.assert_not_called()

    def test_exact_batch_inputs(self):
        h,w,pool,model=fixture()
        with patch.object(b.prep,"POOL_SHA",b.q.sha(pool)),patch.multiple(b.pilot,HEADER_SHA=b.q.sha(h),PIXELS_SHA=b.q.sha(pool[:784])):
            hdr,rec,actual=b.batch_inputs(h,w,pool)
            self.assertEqual(actual,tuple(map(tuple,model[:2]))+(model[2],))
            self.assertEqual(rec["frames"],4)
            self.assertEqual(rec["selected_pixels_sha256"],b.q.sha(pool[:3136]))
            self.assertFalse(rec["physical_authorized"])
            self.assertEqual(hdr,h.replace(b"APP_FRAMES 1U",b"APP_FRAMES 4U").replace(
                b.prep.array("app_pixels","na_u8",pool[:784]).encode(),b.prep.array("app_pixels","na_u8",pool[:3136]).encode()))
            for bad in (pool[:-1],bytes([0])+pool[1:],pool[:784]+bytes([1])+pool[785:]):
                with self.assertRaises(ValueError):b.batch_inputs(h,w,bad)
            with self.assertRaises(ValueError):b.batch_inputs(h+b"x",w,pool)
            rec=json.loads(w);rec["first"]=1
            with self.assertRaises(ValueError):b.batch_inputs(h,json.dumps(rec).encode(),pool)

    def test_consecutive_frame_numeric_review(self):
        _,_,_,model=fixture()
        raw=synthetic_capture(model)
        checked=b.compare_capture(raw,model)
        self.assertEqual(checked["trace_fields"],13104)
        self.assertEqual(checked["commands"],108)
        self.assertEqual(checked["reported_axi_bytes"],502784)
        self.assertEqual([r["frame"] for r in checked["per_frame"]],[1,2,3,4])
        self.assertEqual([r["counts"][0] for r in checked["per_frame"]],[25,0,12,6])
        self.assertFalse(checked["physical_acceptance"])
        for offset in (b.FRAME_BYTES, b.FRAME_BYTES+8, b.FRAME_BYTES*2+48, b.FRAME_BYTES*3+68,len(raw)-1):
            bad=bytearray(raw);bad[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):b.compare_capture(bad,model)
        with self.assertRaises(ValueError):b.compare_capture(raw[:-1],model)

    def test_batch_tcl_exact_extent_and_order(self):
        _,_,_,model=fixture()
        text=gate_result(synthetic_capture(model))
        good=tcl_accept(text)
        self.assertEqual((good.returncode,good.stdout,good.stderr),(0,b"PASS\n",b""))
        for bad in (text.replace("frames=4","frames=1"),text.replace("0"*128,"0"*126,1),
                    text.replace("0"*128,"g"+"0"*127,1),text.replace("seq=297","seq=95"),
                    text.replace("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END")):
            self.assertNotEqual(tcl_accept(bad).returncode,0)


if __name__=="__main__":unittest.main()
