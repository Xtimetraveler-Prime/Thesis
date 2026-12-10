"""No-board full1024 package gate tests."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_population_native as n


def structural():
    lines=["M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
           "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
           "NOTICE: NPS1 op=1 rc=0 state=1 seq=95","NOTICE: NPS1 op=3 rc=0 state=3 seq=297",
           "npc1: M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
           "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN"]
    return "\n".join(lines+["0"*128]*1344+
        ["M08_APPLICATION_CAPTURE_END","M08_APPLICATION_IDLE_NO_COMMANDS"])+"\n"


class PopulationNativeTests(unittest.TestCase):
    def test_wrong_original_refusal(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted population inputs"):
                n.population_records(b"bad",b"bad","rev",{}, {})
            records.assert_not_called()

    def test_exact_dt_delta(self):
        before=struct.pack(">Q",0x06200d1c);after=struct.pack(">Q",0x06200d04)
        raw=bytes(35736)+before+bytes(46310-35744)
        updated=raw[:35736]+after+raw[35744:]
        def tree(data):
            return {"/chosen":{"linux,initrd-end":data[35736:35744]}},[],0
        with patch.object(n.physical,"DT_SHA",n.q.sha(raw)), \
             patch.object(n,"DT_SHA",n.q.sha(updated)),patch.object(n,"parse",side_effect=tree):
            self.assertEqual(n.update_dt(raw),updated)
            self.assertEqual(sum(x!=y for x,y in zip(raw,updated)),1)
            with self.assertRaises(ValueError):n.update_dt(raw+b"x")
            with self.assertRaises(ValueError):n.update_dt(raw[:-1]+b"x")

    def test_full_gate_and_bounds(self):
        s=n.gate()
        self.assertIn("+300000",s)
        self.assertIn("[file size $uart]>262144",s)
        self.assertNotIn("+90000",s)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"gate.tcl";u=root/"uart"
            p.write_text(s+r'''
set f [open [lindex $argv 0] r]
set text [read $f]
close $f
if {[catch {nps1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
            text=structural()
            for candidate,expected in ((text,0),(text.replace("frames=1024","frames=4"),1),
                    (text.replace("0"*128,"0"*126,1),1),(text.replace("seq=297","seq=95"),1),
                    (text.replace("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END"),1)):
                u.write_text(candidate)
                self.assertEqual(subprocess.run(["tclsh",str(p),str(u)],capture_output=True,timeout=5).returncode,expected)

    def test_loader_and_alignment(self):
        sizes={"bl31_load0.bin":57344,"bl31_load1.bin":126976,"bl33_load0.bin":152,
               "linux_Image.bin":5308416,"linux.dtb":46312,"initramfs.cpio":3356}
        old={name:bytes(sizes.get(name,4)) for name in n.pack.NAMES}
        rows=[]
        for name,data in old.items():
            r={"name":name,"bytes":len(data),"sha256":n.q.sha(data)}
            if n.pack.ADDR[name] is not None:r["address"]=n.pack.ADDR[name]
            rows.append(r)
        runner=("# M08.5 distinct NPS1 Track A four-frame application candidate, XSDB 2025.2.\n"+n.batch.gate()+
            "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)+
            "\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n    nps1_wait $uart\n").encode()
        values=dict(old,**{"linux_Image.bin":bytes(6160384),"initramfs.cpio":bytes(3332)})
        with patch.object(n.prior_physical,"RUNNER_SHA",n.q.sha(runner)):
            r,manifest=n.derive({n.q.RUNNER:runner},{"payloads":rows},values)
            self.assertIn(n.gate().encode(),r)
            self.assertEqual(sum(a["bytes"] for a in manifest if "address" in a),6394500)
            self.assertEqual(r.count(b"mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"),1)
            with self.assertRaises(ValueError):n.derive({n.q.RUNNER:runner},{"payloads":rows},dict(values,**{"linux.dtb":bytes(46310)}))


if __name__=="__main__":unittest.main()
