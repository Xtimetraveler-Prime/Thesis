"""Real native active RTL startup chain; synthetic PS pins, not board evidence."""
from pathlib import Path
import sys
import tempfile
import unittest
from test_m08_m085_secure_authority import REAL_RTL, run

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from m08_m085_native_route_review import SOURCES


class PhysicalStartupTests(unittest.TestCase):
    @unittest.skipUnless(REAL_RTL,"real RTL required")
    def test_native_por_ps_reset_and_retained_fault_first_cause(self):
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/"startup"
            run(["iverilog","-g2012","-s","tb_m08_m085_physical_startup",
                 "-o",exe,*[ROOT/p for p in SOURCES],
                 ROOT/"rtl/m08/tb_m08_m085_physical_startup.sv"])
            for case in range(9):
                with self.subTest(case=case):
                    output=run(["vvp",exe,f"+CASE={case}"])
                    self.assertIn(f"M085_PHYSICAL_STARTUP_PASS case={case} ",output)

    @unittest.skipUnless(REAL_RTL,"real RTL required")
    def test_explicit_secure_startup_qualification(self):
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/"explicit"
            run(["iverilog","-g2012","-s","tb_m08_m085_physical_startup",
                 "-Ptb_m08_m085_physical_startup.EXPLICIT=1",
                 "-o",exe,*[ROOT/p for p in SOURCES],
                 ROOT/"rtl/m08/tb_m08_m085_physical_startup.sv"])
            for case in range(9,15):
                with self.subTest(case=case):
                    output=run(["vvp",exe,f"+CASE={case}"])
                    self.assertIn(f"M085_PHYSICAL_STARTUP_PASS case={case} ",output)
