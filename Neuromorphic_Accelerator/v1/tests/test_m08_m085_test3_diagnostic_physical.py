"""Offline actual oracle and diagnostic launcher tests. No board."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_diagnostic_physical as t
from test_m08_m085_test3_pack import transcript
from test_m08_m085_test3_diagnostic_bl31 import DIAG,TAIL

def fixture():
    raw,_=transcript()
    s=raw.decode().replace("\r","").replace(t.uart.READY+"\n",t.uart.READY+"\n"+t.READY+"\n")
    failed=s.split(t.uart.OWNER,1)[0]+\
        "M085_TEST3 PMU_FAILED seq=1434 rc=0 status=00000001 state=2 reason=3 event=5\n"+DIAG+TAIL
    return s.encode(),failed.encode()

class DiagnosticPhysicalTests(unittest.TestCase):
    def test_real_oracle_and_fault_review(self):
        good,fault=fixture()
        result,data=t.uart.review(t.strip_ready(t.normalize(good)).encode())
        self.assertEqual(result["numerical_review"]["comparisons"],24)
        self.assertEqual(len(data),66048)
        checked=t.review_fault(fault)
        self.assertEqual(checked["status"],"DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED")
        self.assertTrue(checked["workload_failed"])
        self.assertFalse(checked["physical_ddr_verified"])
        self.assertEqual(checked["xpu_base"],"fd030000")
        unavailable=fault.replace(DIAG.encode(),b"M085_DIAG UNAVAILABLE seq=1434 event=5\n")
        self.assertEqual(t.review_fault(unavailable)["status"],"DIAGNOSTIC_EVIDENCE_UNAVAILABLE_WORKLOAD_FAILED")
        for a,z in ((b"bank=1",b"bank=2"),(b"base=fd030000",b"base=dead0000"),
                    (b"seq=1434 event=5 bank",b"seq=1433 event=5 bank"),
                    (b"capture_valid=0",b"capture_valid=1"),(b"M085_INIT_IDLE_NO_COMMANDS",b""),
                    (DIAG.encode(),b""),(DIAG.encode(),DIAG.encode()*2),
                    (b"status=03000000",b"status=00000001"),(b"raw1=abcdef01",b"raw1=abcdef"),
                    (b"M085_RESEARCH_INIT",b"PANIC: reset\nM085_RESEARCH_INIT")):
            with self.subTest(a=a,z=z),self.assertRaises(ValueError):t.review_fault(fault.replace(a,z,1))
        with self.assertRaises(ValueError):t.strip_ready(t.normalize(fault))

    def test_wrong_archive_no_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"archive";p.write_bytes(b"bad")
            with patch.object(t.q,"current_revision",return_value="rev"),patch.object(t.host,"run") as run:
                with self.assertRaises(ValueError):t.physical(root,p,root/"out",root/"uart")
                run.assert_not_called()
            self.assertFalse((root/t.ATTEMPT_NAME).exists())

    def test_one_attempt_fault_nonzero_and_success_distinct(self):
        good,fault=fixture()
        for rc,raw,status,expected in (
                (1,fault,"DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED",1),
                (1,b"truncated","INCOMPLETE_OR_FAILED",1),
                (0,good,"TEST3_DIAGNOSTIC_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED",0),
                (0,fault,"INCOMPLETE_OR_FAILED",1)):
            with self.subTest(rc=rc,status=status),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);p=root/"archive";p.write_bytes(b"fixture")
                out=root/"out";out.mkdir()
                old=root/t.pack.historical.ATTEMPT_NAME;old.write_bytes(b"original guard")
                def run(path,session,uart,**kw):
                    self.assertEqual(kw["execution_bundle"],session/"verified_bundle")
                    (session/"uart.log").write_bytes(raw)
                    return rc
                with patch.object(t.q,"current_revision",return_value="rev"), \
                     patch.object(t,"validate",return_value={}),patch.object(t.host,"run",side_effect=run) as launch:
                    self.assertEqual(t.physical(root,p,out,root/"uart"),expected)
                    with self.assertRaises(FileExistsError):
                        t.physical(root,p,root/"second",root/"uart")
                    self.assertEqual(launch.call_count,1)
                self.assertEqual(old.read_bytes(),b"original guard")
                attempt=json.loads((root/t.ATTEMPT_NAME).read_bytes())
                self.assertTrue(attempt["operator_approved_cold_diagnostic"])
                self.assertNotIn("operator_cooling_observation",attempt)
                result=json.loads((out/"receipt/test3_session_result.json").read_text())
                self.assertEqual(result["status"],status)
                self.assertFalse(result["physical_ddr_verified"])
                self.assertTrue((out/t.ARCHIVE).exists())
                self.assertEqual((out/"receipt/commission_capture.bin").exists(),expected==0)
