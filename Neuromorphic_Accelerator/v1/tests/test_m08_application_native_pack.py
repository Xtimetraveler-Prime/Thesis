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
import m08_application_native_pack as p
import m08_application_uart_review as review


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
            with self.assertRaisesRegex(ValueError,"accepted application BL31 original"):
                p.native_records(b"bad",Path(tmp))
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

    def test_independent_scalar_trace_and_capture(self):
        # One always-active pixel drives one hidden neuron; only next-tick
        # hidden events may drive output, including tick 25 drain.
        a=[0]*(32*784);b=[0]*(10*32);pixels=bytes([255])+bytes(783)
        a[0]=33;b[0]=9
        expected=review.reference(a,b,pixels)
        counts,pred,rows=expected
        self.assertEqual(counts,(25,)+(0,)*9)
        self.assertEqual(rows[0],(1,1,0))
        self.assertEqual(rows[32],(0,0,0))
        self.assertEqual(rows[42+32],(1,1,0))
        self.assertEqual(rows[25*42],(25,0,0))
        self.assertEqual(rows[-10],(25,1,0))
        raw=struct.pack("<17I",1,pred,*counts,*review.COUNTERS,1)
        raw+=b"".join(struct.pack("<IIi",*row) for row in rows)
        self.assertEqual(len(raw),review.CAPTURE_BYTES)
        self.assertEqual(review.compare(raw,expected)["trace_fields"],3276)
        text=fixture()
        begin=text.index("M08_APPLICATION_CAPTURE_BEGIN\n")+len("M08_APPLICATION_CAPTURE_BEGIN\n")
        end=text.index("M08_APPLICATION_CAPTURE_END\n")
        hexdata=raw.hex()
        text=text[:begin]+"\n".join(hexdata[i:i+128] for i in range(0,len(hexdata),128))+"\n"+text[end:]
        self.assertEqual(review.capture(text.encode()),raw)
        for offset in (4,48,52,68,72,76,len(raw)-1):
            mutated=bytearray(raw);mutated[offset]^=1
            with self.assertRaises(ValueError):review.compare(mutated,expected)
        with self.assertRaises(ValueError):review.capture((text+"NPS1 op=2 rc=0 state=4 seq=300\n").encode())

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
