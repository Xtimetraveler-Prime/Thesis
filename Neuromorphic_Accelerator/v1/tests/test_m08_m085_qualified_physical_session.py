import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host


def tar_bytes(data, extra=None):
    ledger = "".join(q.sha(v)+"  "+k+"\n" for k,v in sorted(data.items())).encode()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w:gz") as ar:
        for name,raw in {**data,"SHA256SUMS":ledger}.items():
            m = tarfile.TarInfo("receipt/"+name)
            m.size = len(raw)
            ar.addfile(m,io.BytesIO(raw))
        if extra is not None:
            ar.addfile(extra)
    return buf.getvalue()


class QualifiedPhysicalTests(unittest.TestCase):
    def test_archive_ledger_and_safe_members(self):
        data = {"one":b"alpha","nested/two":b"beta"}
        self.assertEqual(q.records(tar_bytes(data)),data)
        for name in ("receipt/one","receipt/../outside","/outside"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                q.records(tar_bytes(data,tarfile.TarInfo(name)))
        m = tarfile.TarInfo("receipt/link")
        m.type = tarfile.SYMTYPE
        m.linkname = "one"
        with self.assertRaises(ValueError):
            q.records(tar_bytes(data,m))
        with self.assertRaises(ValueError):
            q.validate_pack(tar_bytes(data))

    def test_shared_host_exact_three_changes(self):
        old = (
            "def run(bundle,session,uart):\n"
            "        result.update(prepare(bundle,session))\n"
            "            env=dict(os.environ,BUNDLE=str(bundle),SESSION=str(session))\n"
        ).encode()
        new = q.expected_shared_host(old)
        self.assertIn(b"prepare_session=prepare",new)
        self.assertIn(b"result.update(prepare_session(bundle,session))",new)
        self.assertIn(b"BUNDLE=str(execution_bundle)",new)
        with self.assertRaises(ValueError):
            q.expected_shared_host(old+old)

    def test_stage_patch_exact_and_actual_tcl_syntax(self):
        if not shutil.which("tclsh"):
            self.skipTest("tclsh unavailable")
        raw = ("proc m085_run {} {\n"+host.OLD_WAIT+
               "\n}\nif {[catch {m085_run} reason options]} {\nexit 1\n}\nexit 0\n").encode()
        stage = b"proc m085_wait_stage {s uart launch budget} {error {must not execute}}\n"
        expected = raw.decode().replace("proc m085_run {} {",stage.decode()+"\nproc m085_run {} {",1).replace(
            host.OLD_WAIT,"    m085_wait_stage $s $uart $launch 60000",1).encode()
        with patch.multiple(q,RUNNER_SHA=q.sha(raw),STAGE_SHA=q.sha(stage),DERIVED_SHA=q.sha(expected)):
            self.assertEqual(q.derive(raw,stage),expected)
            for r,s in ((raw+b"x",stage),(raw,stage+b"x")):
                with self.assertRaises(ValueError):
                    q.derive(r,s)
            with tempfile.TemporaryDirectory() as tmp:
                q.syntax_check(expected,Path(tmp))
                self.assertEqual((Path(tmp)/"tcl_syntax_stdout.txt").read_bytes(),
                                 b"M085_QUALIFIED_TCL_SYNTAX_PASS\n")

    def test_preflight_success_and_failure_never_launch_physical(self):
        for fail in (False,True):
            with self.subTest(fail=fail),tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)
                def smoke():
                    print(host.SMOKE_MARKER)
                    if fail:
                        raise RuntimeError("synthetic smoke failure")
                    return 0
                with patch.object(q,"prepare",return_value={"pack_sha256":q.PACK_SHA}), \
                     patch.object(host,"check_xsdb",side_effect=smoke), \
                     patch.object(host,"run",side_effect=AssertionError("no physical launch")), \
                     patch.object(host,"exclusive_uart",side_effect=AssertionError("no UART")):
                    self.assertEqual(q.preflight(out/"pack",out),int(fail))
                data=q.records((out/"original_qualified_test2_preflight.tar.gz").read_bytes())
                result=json.loads(data["result.json"])
                self.assertEqual(result["status"],"INCOMPLETE" if fail else q.PASS)
                self.assertEqual(result["xsdb_smoke_pass"],not fail)
                self.assertIs(result["board_access"],False)
                self.assertIs(result["arm_enabled"],False)
                self.assertIn(host.SMOKE_MARKER.encode(),data["xsdb_smoke.log"])

    def test_physical_closed_before_review_even_with_approval(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(q,"REVIEWED_PREFLIGHT_SHA",None), \
             patch.object(host,"run",side_effect=AssertionError("no physical launch")):
            out=Path(tmp)
            with self.assertRaisesRegex(ValueError,"not been independently reviewed"):
                q.physical(out/"pack",out,out/"uart",out/"preflight")
            self.assertFalse((out/"receipt").exists())

    def test_explicit_host_preparer_and_execution_bundle(self):
        # Failed preparation must never reach UART. Historical default
        # remains separate, no global hash relaxation.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(host,"prepare",side_effect=AssertionError("old profile used")), \
                 patch.object(host,"exclusive_uart",side_effect=AssertionError("UART opened")), \
                 patch.object(host,"launch_terminal",side_effect=AssertionError("XSDB started")):
                def reject(bundle,session):
                    raise ValueError("qualified preparation rejected")
                self.assertEqual(host.run(root/"archive",root,root/"uart",
                                          prepare_session=reject,execution_bundle=root/"verified_bundle"),1)
            result=json.loads((root/"host_session_result.json").read_text())
            self.assertEqual(result["error"],"qualified preparation rejected")
            self.assertIs(result["xsdb_started"],False)
