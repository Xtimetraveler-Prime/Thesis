"""Offline tests for exact Test3 physical binding, never board access."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_physical_session as t

class Test3PhysicalTests(unittest.TestCase):
    def test_unknown_pack_rejected_before_uart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"archive";p.write_bytes(b"wrong archive")
            with patch.object(t.q,"current_revision",return_value="rev"), \
                 patch.object(t.host,"run",side_effect=AssertionError("no hardware")):
                with self.assertRaises(ValueError):
                    t.physical(root,p,root/"out",root/"uart")
            self.assertFalse((root/t.ATTEMPT_NAME).exists())

    def test_one_shot_attempt_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            first=t.reserve_attempt(root,root/"first","rev")
            self.assertEqual(json.loads(first)["pack_sha256"],t.PACK_SHA)
            with self.assertRaises(FileExistsError):
                t.reserve_attempt(root,root/"second","rev")
            self.assertEqual((root/t.ATTEMPT_NAME).read_bytes(),first)

    def test_failure_preserved_and_second_run_never_launches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"archive";p.write_bytes(b"fixture")
            out=root/"first";out.mkdir()
            with patch.object(t.q,"current_revision",return_value="rev"), \
                 patch.object(t,"validate",return_value={}), \
                 patch.object(t.host,"run",return_value=1) as run, \
                 patch.object(t.uart_review,"review",side_effect=AssertionError("no numerical success")):
                self.assertEqual(t.physical(root,p,out,root/"uart"),1)
                self.assertEqual(run.call_count,1)
                self.assertTrue((out/"original_test3_physical.tar.gz").is_file())
                result=json.loads((out/"receipt/test3_session_result.json").read_text())
                self.assertIsNone(result["arm_observed"])
                self.assertIs(result["physical_ddr_verified"],False)
                with self.assertRaises(FileExistsError):
                    t.physical(root,p,root/"second",root/"uart")
                self.assertEqual(run.call_count,1)

    def test_host_pass_requires_independent_numeric_review(self):
        for failed in (False,True):
            with self.subTest(failed=failed),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);p=root/"archive";p.write_bytes(b"fixture")
                out=root/"out";out.mkdir()
                def host_run(path,session,uart,**kwargs):
                    self.assertEqual(kwargs["execution_bundle"],session/"verified_bundle")
                    (session/"uart.log").write_bytes(b"fixture")
                    return 0
                def review(raw):
                    if failed:raise ValueError("capture mismatch")
                    return {"physical_ddr_verified":False},bytes(66048)
                with patch.object(t.q,"current_revision",return_value="rev"), \
                     patch.object(t,"validate",return_value={}), \
                     patch.object(t.host,"run",side_effect=host_run), \
                     patch.object(t.uart_review,"review",side_effect=review):
                    self.assertEqual(t.physical(root,p,out,root/"uart"),int(failed))
                result=json.loads((out/"receipt/test3_session_result.json").read_text())
                self.assertIs(result["physical_ddr_verified"],False)
                self.assertEqual((out/"receipt/commission_capture.bin").exists(),not failed)
                self.assertEqual(result["arm_observed"],None if failed else True)
