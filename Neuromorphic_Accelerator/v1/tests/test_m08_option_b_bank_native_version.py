"""Offline exact version guard regression; no Vivado or hardware required."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_bank_native as native


class NativeVersionTests(unittest.TestCase):
    def test_exact_version_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"version.txt"
            p.write_text("2025.2\n")
            self.assertEqual(native.checked_version(p),"2025.2")
            for bad in ("2025.1","2025.20","2025.2.1","Vivado v2025.2","2025.2\n2025.1",""):
                with self.subTest(bad=bad):
                    p.write_text(bad)
                    with self.assertRaises(ValueError):native.checked_version(p)

    @unittest.skipUnless(shutil.which("tclsh"),"tclsh required")
    def test_actual_synthesis_tcl_checks_version_before_sources(self):
        # Stub only the vendor query and first source read. Test the actual
        # Tcl preamble, not synthesis or any functional hardware behavior.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            driver=p/"driver.tcl"
            driver.write_text("""set script [lindex $argv 0]
set receipt [lindex $argv 1]
set fake_version [lindex $argv 2]
set argv [list $receipt]
set argc 1
proc version {arg} {
    if {$arg ne "-short"} {error "unexpected version query"}
    return $::fake_version
}
proc read_verilog {args} {puts "SOURCE_READ_REACHED"; error "stop before vendor operation"}
source $script
""")
            for version in ("2025.2","2025.1","2025.20","2025.2.1"):
                with self.subTest(version=version):
                    run=subprocess.run(["tclsh",str(driver),str(ROOT/native.TCL),str(p),version],
                        capture_output=True,text=True,timeout=10)
                    self.assertNotEqual(run.returncode,0)
                    self.assertEqual((p/"vivado_version_short.txt").read_text().strip(),version)
                    if version=="2025.2":
                        self.assertIn("SOURCE_READ_REACHED",run.stdout)
                    else:
                        self.assertNotIn("SOURCE_READ_REACHED",run.stdout)
                        self.assertIn("Vivado 2025.2 required",run.stderr)

if __name__=="__main__":unittest.main()
