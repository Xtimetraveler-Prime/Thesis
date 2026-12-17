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
import m08_option_b_track_b_native_pack as p



def fixture():
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled",
           "NBO1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NBO1 op=1 rc=0 state=1 seq=100",
           "NOTICE: NBO1 op=3 rc=0 state=3 seq=200",
           "npc1: M08_OPTION_B_OWNER terminal rc=0 frames=1 capture=1 retained=1",
           "M08_OPTION_B_INIT","M08_OPTION_B_CAPTURE_BEGIN"]
    raw=bytes(p.CAPTURE_BYTES).hex()
    lines += [raw[i:i+128] for i in range(0,len(raw),128)]
    lines += ["M08_OPTION_B_CAPTURE_END","M08_OPTION_B_IDLE_NO_COMMANDS"]
    return "\n".join(lines)+"\n"


def tcl_accept(text):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"uart").write_text(text)
        (root/"gate.tcl").write_text(p.GATE+r'''
set f [open [lindex $argv 0] r]
set text [read $f]
close $f
if {[catch {nbo1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
        return subprocess.run(["tclsh",str(root/"gate.tcl"),str(root/"uart")],
                              capture_output=True,timeout=5)


class PackTests(unittest.TestCase):
    def test_wrong_archive_stops(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted Option B capture review"):
                p.accepted_review(b"bad",p.REVIEW_REV)
            records.assert_not_called()

    def test_uart_gate(self):
        text=fixture()
        good=tcl_accept(text)
        self.assertEqual((good.returncode,good.stdout,good.stderr),(0,b"PASS\n",b""))
        for bad in (text.replace("state=3 seq=200","state=2 seq=200"),
                    text.replace("seq=200","seq=100"),
                    text.replace("frames=1","frames=0"),
                    text.replace("M08_OPTION_B_CAPTURE_END","M08_OPTION_B_CAPTURE_END\nM08_OPTION_B_CAPTURE_END"),
                    text.replace("0"*128,"0"*126,1),
                    text.replace("0"*128,"g"+"0"*127,1),
                    text.replace("M08_OPTION_B_INIT\n",""),
                    text.replace("NBO1 op=3","NBO1 op=2"),
                    text.replace("M08_OPTION_B_CAPTURE_END","0"*128+"\nM08_OPTION_B_CAPTURE_END"),
                    text.replace("0"*72+"\nM08_OPTION_B_CAPTURE_END","0"*70+"\nM08_OPTION_B_CAPTURE_END"),
                    text+"kernel panic\n"):
            with self.subTest(sample=bad[:250]):
                self.assertNotEqual(tcl_accept(bad).returncode,0)

    def test_uart_budget_and_bounded_wait(self):
        # 8N1: ten wire bits per byte, including hex and CRLF.
        minimum_ms=(2*p.CAPTURE_BYTES+2*p.CAPTURE_LINES)*10*1000/115200
        self.assertGreater(minimum_ms,90000)
        self.assertGreater(p.UART_TIMEOUT_MS,minimum_ms)
        self.assertEqual((p.CAPTURE_LINES,p.UART_TIMEOUT_MS),(9849,240000))
        # Drive the real Tcl wait with a fake clock/file reader; no target.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"uart").write_text(fixture())
            (root/"wait.tcl").write_text(p.GATE+r'''
set f [open [lindex $argv 0] r]
set full [read $f]
close $f
set elapsed 0
set complete [lindex $argv 1]
rename clock real_clock
proc clock {arg} {global elapsed; return $elapsed}
rename after real_after
proc after {ms} {global elapsed; incr elapsed 120000}
proc m085_uart {uart} {
    global elapsed full complete
    if {$complete && $elapsed>=120000} {return $full}
    return ""
}
proc m085_log {msg} {}
if {[catch {nbo1_wait dummy} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
            for complete in (1,0):
                r=subprocess.run(["tclsh",str(root/"wait.tcl"),str(root/"uart"),str(complete)],
                                 capture_output=True,timeout=5)
                if complete:self.assertEqual((r.returncode,r.stdout),(0,b"PASS\n"))
                else:
                    self.assertEqual(r.returncode,1)
                    self.assertIn(b"NBO1 UART timeout",r.stderr)

    def test_transport_alignment(self):
        # Independent fixture using actual lengths/addresses, but synthetic bytes.
        sizes={"pmufw.elf":876036,"fsbl.elf":417328,"bl31_load0.bin":57344,
               "bl31_load1.bin":126976,"bl33.bin":152,"linux_Image_padded.bin":7929856,
               "application_candidate.dtb":46310,"initramfs.cpio":3356,
               "nbo1_option_b.bit":1,"bl31.elf":1}
        values={k:bytes(v) for k,v in sizes.items()}
        dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
        values["application_candidate.dtb"]=dt
        inv={"artifacts":{k:{"bytes":len(v),"sha256":p.q.sha(v)} for k,v in values.items()},
             "staged_extents":[{"name":p.NAMES[k],"address":a,"bytes":len(values[p.NAMES[k]]),
                 "sha256":p.q.sha(values[p.NAMES[k]])} for k,a in p.ADDR.items() if a is not None]}
        with patch.object(p,"DT_SHA",p.q.sha(dt)):
            out=p.aligned_values(values,inv)
            self.assertEqual(out["application_candidate.dtb"],dt+b"\0\0")
            self.assertEqual(values["application_candidate.dtb"],dt)
            with self.assertRaises(ValueError):p.aligned_values(dict(values,oracle=b"x"),inv)
            with self.assertRaises(ValueError):p.aligned_values(dict(values,**{"initramfs.cpio":b"x"}),inv)
            inv["staged_extents"].append(dict(inv["staged_extents"][0]))
            with self.assertRaises(ValueError):p.aligned_values(values,inv)
            inv["staged_extents"].pop()
            inv["staged_extents"][0]["address"]+=4
            with self.assertRaises(ValueError):p.aligned_values(values,inv)

    def test_loader_transform_exact_anchors(self):
        old={n:{"name":n,"bytes":1,"sha256":hashlib.sha256(n.encode()).hexdigest()} for n in p.NAMES}
        for n,a in p.ADDR.items():
            if a is not None:old[n]["address"]=a
        old["bl31_load1.bin"]["address"]=0xe000
        values={v:b"new "+v.encode() for v in p.NAMES.values()}
        values["nbo1_option_b.bit"]=b"new bit"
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
            self.assertIn(("m085_check_file $bit %d %s"%(len(values["nbo1_option_b.bit"]),p.q.sha(values["nbo1_option_b.bit"]))).encode(),out)
            self.assertEqual({r["name"]:r["sha256"] for r in manifest},
                             {name:p.q.sha(values[key]) for name,key in p.NAMES.items()})
            self.assertIn(b"bl31_load1.bin 0x0000f000",out)
            self.assertIn(b"    nbo1_wait $uart\n",out)
            self.assertNotIn(p.q.BIT_SHA.encode(),out)
            for bad in (template.replace(p.TAIL,""),template.replace("7797837","0"),
                        template.replace("mwr -bypass-cache-sync","mwr"),template+rows):
                with self.assertRaises(ValueError):p.derive(bad.encode(),old,values)


if __name__=="__main__":unittest.main()
