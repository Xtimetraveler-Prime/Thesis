"""No hardware: structural Tcl negatives and exact transport boundaries."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_population_loader as p
import m08_option_b_track_a_native_pack as pilot
import m08_option_b_population_native_pack as pack


def fixture():
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled",
           "NBO1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NBO1 op=1 rc=0 state=1 seq=95","NOTICE: NBO1 op=3 rc=0 state=3 seq=297",
           p.TIMING,"M08_OPTION_B_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
           "M08_OPTION_B_INIT","M08_OPTION_B_CAPTURE_BEGIN"]
    return "\n".join(lines+["0"*128]*1344+["M08_OPTION_B_CAPTURE_END","M08_OPTION_B_IDLE_NO_COMMANDS"])+"\n"


class PopulationPackTests(unittest.TestCase):
    def test_uart_gate(self):
        gate=p.population_gate(pilot.GATE+"\n")
        text=fixture()
        bad=[text.replace("frames=1024","frames=1"),text.replace(p.TIMING,""),
            text.replace("0"*128,"0"*126,1),text.replace("0"*128,"g"+"0"*127,1),
            text.replace("seq=297","seq=95"),text+"kernel panic\n",
            text.replace("M08_OPTION_B_CAPTURE_END","M08_OPTION_B_CAPTURE_END\nM08_OPTION_B_CAPTURE_END"),
            text.replace("0"*128+"\n","",1),text.replace("trace_mode=0","trace_mode=1"),
            text.replace(p.TIMING+"\n","").replace("M08_OPTION_B_INIT",p.TIMING+"\nM08_OPTION_B_INIT"),
            text.replace("NBO1 op=3","NBO1 op=2"),text+"x"*524288]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"gate.tcl").write_text(gate+'''
set f [open [lindex $argv 0] r]
set txt [read $f]
close $f
if {[catch {nbo1_accept $txt} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
            for i,s in enumerate([text,*bad]):
                (d/"uart").write_text(s)
                r=subprocess.run(["tclsh",str(d/"gate.tcl"),str(d/"uart")],capture_output=True,timeout=5)
                self.assertEqual(r.returncode==0,i==0,r.stderr)
        self.assertIn("+1200000",gate)
        with self.assertRaises(ValueError):p.population_gate(pilot.GATE)

    def test_exact_transport(self):
        sizes={"pmufw.elf":876036,"fsbl.elf":417328,"bl31_load0.bin":57344,
               "bl31_load1.bin":126976,"bl33.bin":152,"linux_Image_padded.bin":6094848,
               "application_candidate.dtb":46310,"initramfs.cpio":3316,
               "nbo1_option_b.bit":1,"bl31.elf":1}
        v={k:bytes(n) for k,n in sizes.items()}
        dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
        v["application_candidate.dtb"]=dt
        inv={"artifacts":{k:dict(bytes=len(b),sha256=p.sha(b)) for k,b in v.items()},
             "staged_extents":[dict(name=p.NAMES[n],address=a,bytes=len(v[p.NAMES[n]]),sha256=p.sha(v[p.NAMES[n]]))
                               for n,a in p.ADDR.items() if a is not None]}
        with patch.object(p,"DT_SHA",p.sha(dt)):
            a=p.aligned_values(v,inv)
            self.assertEqual(a["application_candidate.dtb"],dt+b"\0\0")
            self.assertEqual(v["application_candidate.dtb"],dt)
            with self.assertRaises(ValueError):p.aligned_values(dict(v,oracle=b"x"),inv)
            with self.assertRaises(ValueError):p.aligned_values(dict(v,**{"initramfs.cpio":b"x"}),inv)
            with self.assertRaises(ValueError):p.aligned_values(v,dict(inv,staged_extents=inv["staged_extents"]+[inv["staged_extents"][0]]))
            inv["staged_extents"][0]["address"]+=4
            with self.assertRaises(ValueError):p.aligned_values(v,inv)

    def test_identity_gates(self):
        with self.assertRaises(ValueError):pack.accepted_native(b"bad",pack.NATIVE_REV)
        with self.assertRaises(ValueError):pack.accepted_pilot(b"bad")
        with self.assertRaises(ValueError):p.derive(b"bad",b"{}",{})
        self.assertEqual(len(set(pack.INPUTS)),len(pack.INPUTS))


if __name__=="__main__":unittest.main()
