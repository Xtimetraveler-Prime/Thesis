"""Offline application pack tests; Tcl runs only UART parser, never XSDB."""
import hashlib
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_native_pack as p



def fixture():
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled",
           "NPS1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NPS1 op=1 rc=0 state=1 seq=100",
           "NOTICE: NPS1 op=3 rc=0 state=3 seq=200",
           "npc1: M08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1",
           "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN"]
    raw=bytes(p.CAPTURE_BYTES).hex()
    lines += [raw[i:i+128] for i in range(0,len(raw),128)]
    lines += ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS"]
    return "\n".join(lines)+"\n"


def tcl_accept(text):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"uart").write_text(text)
        (root/"gate.tcl").write_text(p.GATE+r'''
set f [open [lindex $argv 0] r]
set text [read $f]
close $f
if {[catch {nps1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
        return subprocess.run(["tclsh",str(root/"gate.tcl"),str(root/"uart")],
                              capture_output=True,timeout=5)


class PackTests(unittest.TestCase):
    def test_wrong_archive_stops(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted scaled BL31 original"):
                p.native_records(b"bad",Path(tmp),p.CLOCK_REV)
            records.assert_not_called()

    def test_uart_gate(self):
        text=fixture()
        good=tcl_accept(text)
        self.assertEqual((good.returncode,good.stdout,good.stderr),(0,b"PASS\n",b""))
        for bad in (text.replace("state=3 seq=200","state=2 seq=200"),
                    text.replace("seq=200","seq=100"),
                    text.replace("frames=1","frames=0"),
                    text.replace("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END"),
                    text.replace("0"*128,"0"*126,1),
                    text.replace("0"*128,"g"+"0"*127,1),
                    text.replace("M08_APPLICATION_INIT\n",""),
                    text.replace("NPS1 op=3","NPS1 op=2")):
            with self.subTest(sample=bad[:250]):
                self.assertNotEqual(tcl_accept(bad).returncode,0)

    def test_clock_coverage_and_scope(self):
        r=dict(check_timing_counts={n:0 for n in p.clock.REQUIRED_CHECKS},
               missing_categories=[],nonzero_categories={},zero_reported_check_counts=True,
               timed_clock_pairs=[["clk_pl_0","clk_pl_0"]],failing_endpoints=0,timed_endpoints=55203,
               cdc_full_coverage_proven=False,full_timing_coverage_accepted=False)
        p.require_coverage(r)
        for k,v in (("missing_categories",["no_clock"]),("nonzero_categories",{"loops":1}),
                    ("check_timing_counts",{}),("timed_endpoints",0),
                    ("cdc_full_coverage_proven",True),("full_timing_coverage_accepted",True)):
            with self.assertRaises(ValueError):p.require_coverage(dict(r,**{k:v}))

    def test_scaled_capture_extent(self):
        text=fixture()
        self.assertEqual(p.CAPTURE_LINES,4926)
        self.assertEqual(p.CAPTURE_BYTES,315204)
        self.assertEqual(p.DDR_BYTES,9212586)
        self.assertEqual(tcl_accept(text).returncode,0)
        last="0"*8+"\nM08_APPLICATION_CAPTURE_END"
        self.assertIn(last,text)
        self.assertNotEqual(tcl_accept(text.replace(last,"0"*10+"\nM08_APPLICATION_CAPTURE_END")).returncode,0)

    def test_loader_transform_exact_anchors(self):
        old={n:{"name":n,"bytes":1,"sha256":hashlib.sha256(n.encode()).hexdigest()} for n in p.NAMES}
        for n,a in p.ADDR.items():
            if a is not None:old[n]["address"]=a
        old["bl31_load1.bin"]["address"]=0xe000
        values={v:b"new "+v.encode() for v in p.NAMES.values()}
        values["nps1_application.bit"]=b"new bit"
        rows="\n".join("%s %d %s"%(n,r["bytes"],r["sha256"]) for n,r in old.items())
        addresses="\n".join("%s 0x%08x"%(n,r["address"]) for n,r in old.items() if "address" in r)
        template=("# M08.5 distinct Test4 full inference candidate, XSDB 2025.2.\n"
                  "proc m085_run {} {\n"
                  "m085_check_file $bit 7797837 "+p.q.BIT_SHA+"\n"+
                  rows+"\n"+addresses+"\n"+
                  "mwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n"+p.TAIL+"}\n")
        total=sum(len(values[p.NAMES[n]]) for n in p.ADDR if p.ADDR[n] is not None)
        with patch.object(p,"DDR_BYTES",total):
            out,manifest=p.derive(template.encode(),old,values)
            self.assertEqual(len(manifest),8)
            self.assertIn(b"bl31_load1.bin 0x0000f000",out)
            self.assertIn(b"    nps1_wait $uart\n",out)
            self.assertNotIn(p.q.BIT_SHA.encode(),out)
            for bad in (template.replace(p.TAIL,""),template.replace("7797837","0"),
                        template.replace("mwr -bypass-cache-sync","mwr"),template+rows):
                with self.assertRaises(ValueError):p.derive(bad.encode(),old,values)


if __name__=="__main__":unittest.main()
