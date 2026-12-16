"""Actual integrated reader/accumulator and independent vector arithmetic."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_accumulator_replay as r
import m08_option_b_bank_native as native


class AccumulatorTests(unittest.TestCase):
    def test_expected_signed_vectors(self):
        dense=(((127,-128)+(0,)*782,(-128,127)+(0,)*782),
               ((-128,127)+(0,)*30,))
        lines=list(r.expected_lines(dense,32))
        self.assertEqual(len(lines),8)
        def values(i):return struct.unpack("<16i",bytes.fromhex(lines[i])[::-1])
        self.assertEqual(values(0),(0,)*16)
        self.assertEqual(values(2),(-1,-1)+(0,)*14)
        self.assertEqual(values(3),(-1,)+(0,)*15)
        self.assertEqual(values(4),(127,-128)+(0,)*14)
        self.assertEqual(values(5),(-128,)+(0,)*15)

    def test_simulator_timeout_reports_last_progress(self):
        for hidden,budget in ((32,60),(1000,240)):
            with self.subTest(hidden=hidden):
                args=["vvp","fixture"]
                err=subprocess.TimeoutExpired(args,budget,
                    output=b"earlier\nM08_OPTION_B_ACCUMULATOR_PROGRESS phase=beat-checkpoint beats=4096\n",
                    stderr=b"diagnostic stderr\n")
                with patch.object(r.subprocess,"run",side_effect=err) as run:
                    with self.assertRaises(RuntimeError) as caught:
                        r.run_vvp(args,hidden)
                    self.assertIn(f"hidden={hidden} wall_seconds={budget}",str(caught.exception))
                    self.assertIn("beats=4096",str(caught.exception))
                    self.assertIn("diagnostic stderr",str(caught.exception))
                    run.assert_called_once_with(args,capture_output=True,text=True,timeout=budget)

    def test_native_marker_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sim.log"
            for bad in ("",native.MARKER+"\n"+native.MARKER+"\n",native.MARKER+"\nERROR: failure\n"):
                p.write_text(bad)
                with self.assertRaises(ValueError):native.checked_log(p,native.MARKER)
            p.write_text(native.MARKER+"\n")
            native.checked_log(p,native.MARKER)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_scaled_bank_public_port_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_bank_native","-o",str(exe),
                *(str(ROOT/n) for n in native.INPUTS if n.startswith("rtl/"))],
                check=True,timeout=30)
            run=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn(native.MARKER,run.stdout)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_integrated_reader_accumulator(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                result=r.run(hidden)
                if hidden==1000:
                    for phase in ("simulation-start","beat-checkpoint","result-complete","fault-tests-start"):
                        self.assertIn("phase="+phase,result)
                print(result,end="")


if __name__=="__main__":unittest.main()
