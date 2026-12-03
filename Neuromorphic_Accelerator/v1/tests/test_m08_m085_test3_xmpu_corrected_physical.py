"""Corrected one-shot launch and real independent numeric/fault review; offline."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_xmpu_corrected_physical as t
from test_m08_m085_test3_diagnostic_physical import fixture
from test_m08_m085_test3_xmpu_corrected_pack import corrected

class CorrectedPhysicalTests(unittest.TestCase):
    def test_wrong_archive_never_touches_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"archive";p.write_bytes(b"wrong")
            with patch.object(t.q,"current_revision",return_value="rev"),patch.object(t.host,"run") as run:
                with self.assertRaises(ValueError):t.physical(root,p,root/"out",root/"uart")
                run.assert_not_called()
            self.assertFalse((root/t.ATTEMPT_NAME).exists())

    def test_one_attempt_and_real_review(self):
        good,fault=fixture()
        for rc,raw,status,expected in (
                (0,corrected(good),t.SUCCESS,0),
                (1,corrected(fault),"DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED",1),
                (1,b"truncated","INCOMPLETE_OR_FAILED",1),
                (0,good,"INCOMPLETE_OR_FAILED",1),
                (1,fault,"INCOMPLETE_OR_FAILED",1),
                (0,corrected(fault),"INCOMPLETE_OR_FAILED",1)):
            with self.subTest(rc=rc,status=status),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);p=root/"archive";p.write_bytes(b"fixture")
                out=root/"out";out.mkdir()
                guards=[root/t.pack.previous.ATTEMPT_NAME,root/t.pack.previous.pack.historical.ATTEMPT_NAME]
                for guard in guards:guard.write_bytes(b"historical")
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
                for guard in guards:self.assertEqual(guard.read_bytes(),b"historical")
                attempt=json.loads((root/t.ATTEMPT_NAME).read_bytes())
                self.assertNotIn("operator_cooling_observation",attempt)
                result=json.loads((out/"receipt/test3_session_result.json").read_text())
                self.assertEqual(result["status"],status)
                self.assertFalse(result["physical_ddr_verified"])
                self.assertTrue((out/t.ARCHIVE).exists())
                self.assertEqual((out/"receipt/commission_capture.bin").exists(),expected==0)
