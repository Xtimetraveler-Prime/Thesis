"""Actual C installer + actual Tcl and Python corrected gates; no board."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_xmpu_corrected_pack as p
from test_m08_m085_test3_diagnostic_physical import fixture

def corrected(raw):
    for addr in (b"fd030100",b"fd030104"):
        anchor=b"M085_CSR_READ_VALUE "+addr+b" 000007fe"
        assert raw.count(anchor)==6
        raw=raw.replace(anchor,b"M085_CSR_READ_VALUE "+addr+b" 0007fe00")
    return raw

class XmpuCorrectedTests(unittest.TestCase):
    def test_overlay_exact_and_no_permission_change(self):
        old=(ROOT/p.OLD_HEADER).read_bytes()
        new=(ROOT/p.HEADER).read_bytes()
        self.assertEqual(p.verify_overlay(old,new),new)
        for bad in (new.replace(b"0x03ff0280",b"0x00000280"),
                    new.replace(b"0x08U",b"0x0bU"),
                    new.replace(b"M085_XMPU_SECURE_RW 7U",b"M085_XMPU_SECURE_RW 15U"),
                    new.replace(b"M085_HP0_LO >> 12",b"M085_HP0_LO >> 20")):
            with self.assertRaises(ValueError):p.verify_overlay(old,bad)

    @unittest.skipUnless(shutil.which("cc"),"actual host C required")
    def test_actual_installer_and_address_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"test"
            a=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic",
                              "-I",str((ROOT/p.HEADER).parent),str(ROOT/p.CTEST),"-o",str(exe)],
                              capture_output=True,timeout=30)
            self.assertEqual(a.returncode,0,a.stderr)
            a=subprocess.run([str(exe)],capture_output=True,timeout=5)
            self.assertEqual(a.returncode,0,a.stderr)
            self.assertEqual(a.stdout,b"M085_XMPU_ADDRESS_FIELD_PASS\n")

    def test_python_success_fault_and_old_word_rejection(self):
        good,fault=fixture()
        good2,fault2=corrected(good),corrected(fault)
        r,data=p.review.review_success(good2)
        self.assertEqual(r["numerical_review"]["comparisons"],24)
        self.assertEqual(len(data),66048)
        r=p.review.review_fault(fault2)
        self.assertTrue(r["workload_failed"])
        self.assertFalse(r["physical_ddr_verified"])
        for fn,raw in ((p.review.review_success,good),(p.review.review_fault,fault)):
            with self.assertRaises(ValueError):fn(raw)
        for a,z in ((b"fd030100 0007fe00",b"fd030100 000007fe"),
                    (b"fd030108 03ff0280",b"fd030108 00000280"),
                    (b"fd03010c 00000007",b"fd03010c 0000000f"),
                    (b"fd030000 00000008",b"fd030000 0000000b")):
            self.assertIn(a,good2)
            with self.assertRaises(ValueError):p.review.review_success(good2.replace(a,z,1))
        # Historical evaluator still sees the original profile only.
        self.assertEqual(p.previous.review_fault(fault)["status"],r["status"])
        with self.assertRaises(ValueError):p.previous.review_fault(fault2)

    @unittest.skipUnless(shutil.which("tclsh"),"actual Tcl required")
    def test_real_corrected_tcl_gate(self):
        good,fault=fixture()
        gate=p.corrected_gate(p.old.boot_gate((ROOT/p.old.OLD_GATE).read_bytes()))
        gate+="\n"+(ROOT/p.old.GATE).read_text()+"\n"+(ROOT/p.native.GATE).read_text()
        with tempfile.TemporaryDirectory() as tmp:
            script=Path(tmp)/"gate.tcl";uart=Path(tmp)/"uart"
            script.write_text(gate+'\nset f [open [lindex $argv 0] rb];set text [read $f];close $f\n'
                              'if {[lindex $argv 1] eq "fault"} {puts [m085_diag_terminal $text]} '
                              'else {m085_test3_accept $text;puts PASS}\n')
            for kind,raw,ok in (("success",corrected(good),True),("fault",corrected(fault),True),
                                ("success",good,False),("fault",fault,False),
                                ("fault",corrected(fault).replace(b"fd030104 0007fe00",b"fd030104 000007fe",1),False)):
                with self.subTest(kind=kind,ok=ok):
                    uart.write_bytes(raw)
                    a=subprocess.run(["tclsh",str(script),str(uart),kind],capture_output=True,timeout=5)
                    self.assertEqual(a.returncode==0,ok,a.stderr)
                    if ok:self.assertEqual(a.stdout,b"COMPLETE\n" if kind=="fault" else b"PASS\n")

    def test_runner_only_two_payloads_and_gate_words(self):
        a={"bl31_load0.bin":{"address":4096,"bytes":10,"sha256":"a"*64},
           "bl31_load1.bin":{"address":8192,"bytes":20,"sha256":"b"*64}}
        z={n:dict(v) for n,v in a.items()}
        z["bl31_load0.bin"].update(bytes=11,sha256="c"*64)
        z["bl31_load1.bin"].update(address=12288,sha256="d"*64)
        baseline=("# M08.5 distinct Test3 diagnostic candidate, XSDB 2025.2.\n"+
                  "fd030100 0xffffffff 0x7fe\nfd030104 0xffffffff 0x7fe\n"+
                  "\n".join("%s %d %s"%(n,v["bytes"],v["sha256"]) for n,v in a.items())+
                  "\nbl31_load0.bin 0x00001000\nbl31_load1.bin 0x00002000\n"
                  "mwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n"
                  "    m085_diag_wait $uart\n    return\n")
        s=p.derive_runner(baseline.encode(),a,z).decode()
        self.assertIn("fd030100 0xffffffff 0x7fe00",s)
        self.assertIn("fd030104 0xffffffff 0x7fe00",s)
        self.assertIn("bl31_load0.bin 11 "+"c"*64,s)
        self.assertIn("bl31_load1.bin 0x00003000",s)
        self.assertEqual(s.count("mwr -bypass-cache-sync"),1)
        self.assertIn("    m085_diag_wait $uart\n    return\n",s)

    def test_unreviewed_original_never_builds(self):
        with self.assertRaises(ValueError):p.original_records(b"wrong","rev")
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";out.mkdir()
            with patch.object(p.q,"current_revision",return_value="rev"),\
                 patch.object(p.q,"git_bytes",side_effect=lambda rev,name:(ROOT/name).read_bytes()),\
                 patch.object(p,"find_archive",side_effect=ValueError("missing original")),\
                 patch.object(p,"native_build") as native,patch.object(p.host,"check_xsdb") as smoke:
                self.assertEqual(p.build(Path(tmp),out,"unused-"),1)
                native.assert_not_called();smoke.assert_not_called()
            d=p.q.records((out/p.ARCHIVE).read_bytes())
            result=json.loads(d["result.json"])
            self.assertEqual(result["stage"],"VERIFY_PRIOR")
            self.assertFalse(result["board_access"])
            self.assertFalse(result["bl31_built"])
