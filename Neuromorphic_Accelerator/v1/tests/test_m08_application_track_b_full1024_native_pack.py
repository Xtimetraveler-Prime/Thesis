"""Offline full1024 pack tests; Tcl parser only, no XSDB or board."""
from pathlib import Path
import hashlib
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_full1024_native_pack as p


def fixture():
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled",
           "NPS1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NPS1 op=1 rc=0 state=1 seq=100",
           "NOTICE: NPS1 op=3 rc=0 state=3 seq=200",
           "npc1: M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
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


class TraceOffPackTests(unittest.TestCase):
    def test_wrong_digest(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"^not accepted owner-identified full1024 BL31 original$"):
                p.native_records(b"bad","0"*64,Path(tmp),"bad")
            records.assert_not_called()

    def test_uart_gate(self):
        text=fixture()
        self.assertEqual(tcl_accept(text).returncode,0)
        self.assertEqual(p.CAPTURE_LINES,1344)
        self.assertEqual(p.CAPTURE_BYTES,86016)
        self.assertIn("+5400000}",p.GATE)
        self.assertGreaterEqual(p.UART_TIMEOUT_MS,1024*5000+120000)
        self.assertGreater(p.HOST_BACKSTOP_SECONDS*1000,p.UART_TIMEOUT_MS)
        for a,b in (("frames=1024","frames=1"),("seq=200","seq=100"),("capture=1","capture=0"),
                    ("0"*128+"\nM08_APPLICATION_CAPTURE_END","0"*126+"\nM08_APPLICATION_CAPTURE_END"),
                    ("0"*128,"g"+"0"*127),("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END")):
            self.assertNotEqual(tcl_accept(text.replace(a,b,1)).returncode,0)

    def test_transport_and_loader(self):
        old={n:{"name":n,"bytes":1,"sha256":hashlib.sha256(n.encode()).hexdigest()} for n in p.NAMES}
        for n,a in p.ADDR.items():
            if a is not None:old[n]["address"]=a
        old["bl31_load1.bin"]["address"]=0xe000
        values={v:b"abcd" for v in p.NAMES.values()}
        values["nps1_application.bit"]=b"new bit"
        dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
        values["application_candidate.dtb"]=dt
        rows=[dict(name=p.NAMES[n],address=a,bytes=len(values[p.NAMES[n]]),sha256=p.q.sha(values[p.NAMES[n]]))
              for n,a in p.ADDR.items() if a is not None]
        with patch.object(p.native,"DT_SHA",p.q.sha(dt)):
            padded=p.transport(values,{"staged_extents":rows})
            self.assertEqual(padded["application_candidate.dtb"],dt+b"\0\0")
            self.assertEqual(values["application_candidate.dtb"],dt)
            for key,val in (("address",0),("bytes",1),("sha256","0"*64)):
                bad=[dict(r) for r in rows];bad[0][key]=val
                with self.assertRaises(ValueError):p.transport(values,{"staged_extents":bad})
        table="\n".join("%s %d %s"%(n,r["bytes"],r["sha256"]) for n,r in old.items())
        addresses="\n".join("%s 0x%08x"%(n,r["address"]) for n,r in old.items() if "address" in r)
        template=("# M08.5 distinct Test4 full inference candidate, XSDB 2025.2.\n"
                  "proc m085_run {} {\n"
                  "m085_check_file $bit 7797837 "+p.q.BIT_SHA+"\n"+
                  table+"\n"+addresses+"\n"+
                  "mwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n"+p.TAIL+"}\n")
        runner,new=p.derive(template.encode(),old,padded)
        self.assertEqual(len(new),8)
        self.assertIn(b"bl31_load1.bin 0x0000f000",runner)
        self.assertIn(b"frames=1024 capture=1",runner)
        self.assertIn(b"    nps1_wait $uart\n",runner)
        with self.assertRaises(ValueError):p.derive(template.encode(),old,values)
        with self.assertRaises(ValueError):p.derive(template.replace(p.TAIL,"").encode(),old,padded)


if __name__=="__main__":unittest.main()
