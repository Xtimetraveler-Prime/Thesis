"""Test4 physical wrapper: real UART/oracle, simulated host only."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test4_full_physical as t
from test_m08_m085_test4_full_native_pack import full_fixture
from test_m08_m085_test3_diagnostic_physical import fixture as old_fixture

class Test4PhysicalTests(unittest.TestCase):
    def test_exact_native_pty_smoke_and_environment(self):
        # Actual 104 bytes from the independently accepted owner archive.
        raw=b"\r\r\x1b[K\rM085_XSDB_TERMINAL_SMOKE_PASS\r\r\r\nOffline XSDB terminal smoke PASS; no board connection attempted.\n"
        path=t.pack.prior.pack.previous.XSDB_PATH
        result={"xsdb_path":path}
        self.assertEqual(len(raw),t.SMOKE_BYTES)
        self.assertEqual(t.q.sha(raw),t.SMOKE_SHA)
        with patch.object(t.shutil,"which",return_value=path),\
             patch.object(t.Path,"resolve",return_value=Path(path)):
            t.verify_smoke(raw,result)
            for bad in (raw.replace(b"\r",b""),raw+b"\n",raw.replace(b"PASS",b"FAIL",1)):
                with self.assertRaisesRegex(ValueError,"reviewed Test4 XSDB smoke log"):
                    t.verify_smoke(bad,result)
            with self.assertRaisesRegex(ValueError,"archived XSDB path"):
                t.verify_smoke(raw,{"xsdb_path":"/wrong"})
        for wrong in (None,"/wrong/xsdb"):
            with patch.object(t.shutil,"which",return_value=wrong),\
                 patch.object(t.Path,"resolve",return_value=Path("/wrong/xsdb")):
                with self.assertRaisesRegex(ValueError,"current XSDB path"):
                    t.verify_smoke(raw,result)

    def test_wrong_original_never_reserves_or_launches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/"wrong";archive.write_bytes(b"wrong")
            with patch.object(t.q,"current_revision",return_value="rev"),patch.object(t.host,"run") as launch:
                with self.assertRaises(ValueError):t.physical(root,archive,root/"out",root/"uart")
                launch.assert_not_called()
            self.assertFalse((root/t.ATTEMPT_NAME).exists())

    def test_one_shot_full_review_and_fault(self):
        good,fault,data=full_fixture()
        for rc,raw,status in ((0,good,t.SUCCESS),
                (1,fault,"DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED"),
                (1,b"truncated","INCOMPLETE_OR_FAILED"),
                (0,good.replace(b"commands=75",b"commands=74"),"INCOMPLETE_OR_FAILED"),
                (0,old_fixture()[0],"INCOMPLETE_OR_FAILED"),
                (0,fault,"INCOMPLETE_OR_FAILED")):
            with self.subTest(rc=rc,status=status),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);archive=root/"fixture";archive.write_bytes(b"fixture")
                out=root/"out";out.mkdir()
                old=root/t.pack.prior.ATTEMPT_NAME;old.write_bytes(b"accepted Test3 guard")
                def run(path,session,uart,**kwargs):
                    self.assertEqual(kwargs["execution_bundle"],session/"verified_bundle")
                    (session/"uart.log").write_bytes(raw)
                    return rc
                with patch.object(t.q,"current_revision",return_value="rev"),\
                     patch.object(t,"validate",return_value={}),patch.object(t.host,"run",side_effect=run) as launch:
                    self.assertEqual(t.physical(root,archive,out,root/"uart"),0 if status==t.SUCCESS else 1)
                    with self.assertRaises(FileExistsError):t.physical(root,archive,root/"second",root/"uart")
                    self.assertEqual(launch.call_count,1)
                self.assertEqual(old.read_bytes(),b"accepted Test3 guard")
                a=json.loads((root/t.ATTEMPT_NAME).read_bytes())
                self.assertTrue(a["operator_approved_cold_test4"])
                self.assertNotIn("operator_cooling_observation",a)
                result=json.loads((out/"receipt/test4_session_result.json").read_text())
                self.assertEqual(result["status"],status)
                self.assertFalse(result["physical_ddr_verified"])
                self.assertFalse(result["allocation_release_authorized"])
                self.assertTrue((out/t.ARCHIVE).is_file())
                if status==t.SUCCESS:
                    self.assertEqual((out/"receipt/inference_capture.bin").read_bytes(),data)
                    self.assertEqual(result["commands"],75)
                    self.assertEqual(result["captures"],25)
                else:self.assertFalse((out/"receipt/inference_capture.bin").exists())
