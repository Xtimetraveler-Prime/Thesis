"""Test4 offline native pack and real UART gates. No native or board fixture pass."""
from pathlib import Path
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test4_full_native_pack as p
import m08_m085_test4_uart_review as review
import m08_paged_m06_lif_fixture as fixture
from test_m08_m085_test3_diagnostic_physical import fixture as transcript
from test_m08_m085_test3_xmpu_corrected_pack import corrected

def full_fixture():
    good,fault=map(corrected,transcript())
    gold=fixture.golden_words()
    pages=[struct.pack("<64I",*fixture.edge_words())]
    masks=[0]*32
    for tick in range(4):
        for slot in range(6):
            w=list(fixture.neural_words(slot,tick))
            for local in range(fixture.neurons_in_page(slot)):
                n=slot*6+local;i=(tick*32+n)*4;b=local*10
                masks[n]|=(gold[i+2]&1)<<tick
                w[b],w[b+8],w[b+9]=gold[i+1],masks[n],gold[i+3]
            pages.append(struct.pack("<64I",*w))
    data=b"".join(pages+pages[19:25]+pages[:1])+p.capture.input_image()[1792:]
    good=good.replace(b"M085 owner terminal",b"M085_FULL owner counters commands=75 captures=25\nM085 owner terminal")
    begin=good.index(b"M085_CAPTURE_BEGIN");end=good.index(b"M085_CAPTURE_END")
    good=good[:begin]+b"M085_CAPTURE_BEGIN bytes=71936\n"+b"".join(
        data[i:i+64].hex().encode()+b"\n" for i in range(0,len(data),64))+good[end:]
    fault=fault.replace(b"M085 owner terminal",b"M085_FULL owner counters commands=1 captures=0\nM085 owner terminal")
    return good,fault,data

def source_gate():
    old=p.prior.pack.old.boot_gate((ROOT/p.prior.pack.old.OLD_GATE).read_bytes())
    old=p.prior.pack.corrected_gate(old)
    old+="\n"+(ROOT/p.prior.pack.old.GATE).read_text()+"\n"+(ROOT/p.prior.pack.native.GATE).read_text()
    a={n:{"bytes":1,"sha256":"a"*64} for n in ("linux_Image.bin","linux.dtb","initramfs.cpio")}
    z={n:{"bytes":2,"sha256":"b"*64} for n in a}
    raw=("# M08.5 distinct Test3 XMPU address correction candidate, XSDB 2025.2.\n"+
         old+"\n# "+"\n# ".join("%s 1 %s"%(n,v["sha256"]) for n,v in a.items())+
         "\nproc m085_run {} {\n mwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n"
         "    m085_diag_wait $uart\n    return\n}\n").encode()
    return p.derive_runner(raw,a,z)

class Test4NativePackTests(unittest.TestCase):
    def test_full_uart_and_fault_review(self):
        good,fault,data=full_fixture()
        r,c=review.review_success(good)
        self.assertEqual(c,data)
        self.assertEqual(r["numerical_review"]["comparisons"],512)
        self.assertEqual(r["commands"],75)
        self.assertTrue(review.review_fault(fault)["workload_failed"])
        for a,z in ((b"commands=75",b"commands=74"),(b"captures=25",b"captures=24"),
                    (b"71936",b"66048"),(b"M085_CAPTURE_END",b"M085_CAPTURE_UNAVAILABLE"),
                    (b"fd030100 0007fe00",b"fd030100 000007fe")):
            with self.assertRaises(ValueError):review.review_success(good.replace(a,z,1))
        with self.assertRaises(ValueError):review.review_fault(fault.replace(b"captures=0",b"captures=1"))
        with self.assertRaises(ValueError):review.review_success(corrected(transcript()[0]))

    @unittest.skipUnless(shutil.which("tclsh"),"actual Tcl required")
    def test_real_full_gate(self):
        good,fault,_=full_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            script=Path(tmp)/"gate.tcl";log=Path(tmp)/"uart"
            script.write_bytes(source_gate()+b'\nset f [open [lindex $argv 0] rb];set text [read $f];close $f\n'
                b'if {[lindex $argv 1] eq "fault"} {puts [m085_diag_terminal $text]} else {m085_test3_accept $text; puts PASS}\n')
            for kind,raw,ok in (("success",good,True),("fault",fault,True),
                ("success",good.replace(b"commands=75",b"commands=74"),False),
                ("success",corrected(transcript()[0]),False),
                ("fault",fault.replace(b"captures=0",b"captures=1"),False),
                ("fault",fault.replace(b"fd030104 0007fe00",b"fd030104 000007fe",1),False)):
                log.write_bytes(raw)
                a=subprocess.run(["tclsh",str(script),str(log),kind],capture_output=True,timeout=5)
                self.assertEqual(a.returncode==0,ok,a.stderr)
                if ok:self.assertEqual(a.stdout,b"COMPLETE\n" if kind=="fault" else b"PASS\n")

    def test_exact_original_gate_and_no_build_on_rejection(self):
        with self.assertRaises(ValueError):p.original_records(b"wrong","rev")
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";out.mkdir()
            with patch.object(p.q,"current_revision",return_value="rev"),\
                 patch.object(p,"inputs",return_value=(p.SELF,)),\
                 patch.object(p.q,"git_bytes",side_effect=lambda rev,n:(ROOT/n).read_bytes()),\
                 patch.object(p,"find_archive",side_effect=ValueError("missing original")),\
                 patch.object(p,"native_build") as native,patch.object(p.host,"check_xsdb") as smoke:
                self.assertEqual(p.build(Path(tmp),out,"unused-"),1)
                native.assert_not_called();smoke.assert_not_called()
            d=p.q.records((out/p.ARCHIVE).read_bytes())
            result=json.loads(d["result.json"])
            self.assertEqual(result["stage"],"VERIFY_TEST3")
            self.assertFalse(result["board_access"])
            self.assertFalse(result["linux_built"])

    def test_dt_only_exact_extent_change(self):
        # Minimal real FDT byte structure, not mocked parser.
        def align(b):return b+bytes(-len(b)%4)
        def token(n):return struct.pack(">I",n)
        def prop(offset,value):return token(3)+struct.pack(">II",len(value),offset)+align(value)
        st=token(1)+align(b"\0")+token(1)+align(b"chosen\0")
        names=b"linux,initrd-start\0linux,initrd-end\0"
        st+=prop(0,struct.pack(">Q",0x6200000))+prop(19,struct.pack(">Q",0x6200000+100))
        st+=token(2)+token(2)+token(9)
        dt=struct.pack(">10I",0xd00dfeed,56+len(st)+len(names),56,56+len(st),40,17,16,0,len(names),len(st))+bytes(16)+st+names
        updated=p.edit_dt(dt,bytes(100),bytes(101))
        self.assertEqual(len(updated),len(dt))
        self.assertEqual(p.parse(updated)[0]["/chosen"]["linux,initrd-end"],struct.pack(">Q",0x6200000+101))
        with self.assertRaises(ValueError):p.edit_dt(dt,bytes(99),bytes(101))
