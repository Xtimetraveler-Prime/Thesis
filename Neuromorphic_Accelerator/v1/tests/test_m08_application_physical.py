"""No-board tests for exact package gate, transport, attempt and readbacks."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_physical as p


def fixture():
    dt=struct.pack(">II",0xd00dfeed,46310)+bytes(46302)
    digest=p.q.sha(dt);pad=p.q.sha(dt+b"\0\0")
    runner=("linux.dtb 46310 "+digest).encode()
    d={p.q.RUNNER:runner}
    rows=[]
    for n,a in p.pack.ADDR.items():
        v=dt if n=="linux.dtb" else bytes({"bl31_load0.bin":57344,
            "bl31_load1.bin":126976,"bl33_load0.bin":152,"linux_Image.bin":5242880,
            "initramfs.cpio":3356}.get(n,4))
        d["payloads/"+n]=v
        r={"name":n,"bytes":len(v),"sha256":p.q.sha(v)}
        if a is not None:r["address"]=a
        rows.append(r)
    fixed=runner.replace(("46310 "+digest).encode(),("46312 "+pad).encode())
    pins={"DT_SHA":digest,"PADDED_SHA":pad,"RUNNER_SHA":p.q.sha(runner),
          "TRANSPORT_RUNNER_SHA":p.q.sha(fixed)}
    return d,{"payloads":rows},pins


class PhysicalTests(unittest.TestCase):
    def test_wrong_archive_refused_before_io(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"run") as run:
            with self.assertRaisesRegex(ValueError,"independently accepted NPS1"):
                p.validate(b"bad","rev")
            records.assert_not_called();run.assert_not_called()

    def test_exact_padding_only_and_range(self):
        d,m,pins=fixture()
        with patch.multiple(p,**pins):
            runner,values,tm=p.transport(d,m)
            self.assertEqual(values["linux.dtb"],d["payloads/linux.dtb"]+b"\0\0")
            self.assertEqual(tm["debugger_staging_bytes"],5477020)
            self.assertEqual(tm["dt_bound_bytes"],46310)
            self.assertEqual(p.q.sha(runner),pins["TRANSPORT_RUNNER_SHA"])
            for n in p.pack.NAMES:
                if n!="linux.dtb":self.assertEqual(values[n],d["payloads/"+n])
            for n in ("linux.dtb",p.q.RUNNER):
                bad=dict(d)
                key="payloads/"+n if n=="linux.dtb" else n
                bad[key]+=b"x"
                with self.assertRaises(ValueError):p.transport(bad,m)
            bad=dict(d);bad["payloads/initramfs.cpio"]+=b"x"
            with self.assertRaises(ValueError):p.transport(bad,m)

    def test_atomic_one_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);out=base/"run"
            first=p.reserve(base,out,"rev")
            with self.assertRaises(FileExistsError):p.reserve(base,out,"rev")
            self.assertEqual((base/p.ATTEMPT).read_bytes(),first)

    def test_uart_preflight_before_reservation(self):
        self.assertEqual(p.UART_DEVICE,Path("/dev/ttyUSB1"))
        with patch.object(p,"UART_BY_ID",Path("/dev/null")),patch.object(p.host,"require_users") as users:
            self.assertEqual(p.uart_preflight(Path("/dev/null")),Path("/dev/null"))
            users.assert_called_once_with(Path("/dev/null"),set())
            with self.assertRaises(ValueError):p.uart_preflight(Path("/dev/zero"))
            with self.assertRaises(FileNotFoundError):p.uart_preflight(Path("/missing-kv260-uart"))
            self.assertEqual(users.call_count,1)

    def test_recovery_guard_is_distinct_and_single_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);out=base/"first"
            first=p.reserve(base,out,"rev")
            recovery={"prior_archive_sha256":"example"}
            second=p.reserve(base,base/"next","rev",recovery=recovery)
            self.assertEqual((base/p.ATTEMPT).read_bytes(),first)
            self.assertEqual(json.loads(second)["prelaunch_recovery"],recovery)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"third","rev",recovery=recovery)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"third","rev")

    def test_recovery_accepts_only_exact_no_launch_receipt(self):
        d,m,pins=fixture()
        raw=b"original pack fixture";d["manifest.json"]=b"manifest";d[p.q.BIT]=b"bit"
        pins.update(PACK_SHA=p.q.sha(raw),PACK_BYTES=len(raw))
        enc=lambda v:(json.dumps(v,indent=2)+"\n").encode()
        with patch.multiple(p,**pins),patch.object(p.q,"git_bytes",side_effect=lambda rev,n:n.encode()):
            prior=Path("/evidence")/p.PRIOR_SESSION
            rev="fixture-revision"
            guard=enc({"pack_sha256":p.PACK_SHA,"runner_sha256":p.TRANSPORT_RUNNER_SHA,
                "owner_revision":rev,"session":str(prior),"operator_approved_cold_nps1":True})
            host={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,"xsdb_exit_code":None,
                "arm_enabled":False,"physical_release":False,"pack_sha256":p.PACK_SHA,
                "runner_sha256":p.TRANSPORT_RUNNER_SHA,"manifest_sha256":p.MANIFEST_SHA,
                "debugger_staging_bytes":5477020,"cold_nps1_operator_approved":True,
                "allocation_release_authorized":False,
                "error":"[Errno 2] No such file or directory: '/ttyUSB1'"}
            result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,
                "physical_ddr_verified":False,"arm_observed":None,"attempt_reserved":True,
                "physical_acceptance":False,"allocation_release_authorized":False,
                "error":"host incomplete or failed; preserve original evidence"}
            runner,values,tm=p.transport(d,m)
            records={"owner_revision.txt":(rev+"\n").encode(),"attempt.json":guard,
                "host_session_result.json":enc(host),"application_session_result.json":enc(result),
                "manifest.json":d["manifest.json"],"transport_manifest.json":enc(tm),
                "original_"+p.q.RUNNER:d[p.q.RUNNER],p.q.RUNNER:runner,
                "definitions_only.tcl":runner+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n',
                "tcl_syntax_stdout.txt":b"M085_QUALIFIED_TCL_SYNTAX_PASS\n","tcl_syntax_stderr.txt":b"",
                "bound_linux.dtb":d["payloads/linux.dtb"],"verified_bundle/"+p.q.BIT:d[p.q.BIT],
                "accepted_original_application_native_pack.tar.gz":raw}
            records.update({"verified_bundle/payloads/"+n:v for n,v in values.items()})
            records.update({"inputs/"+n:n.encode() for n in (*p.pack.INPUTS,p.SELF,p.TEST)})
            self.assertEqual(p.no_launch_receipt(records,guard,prior,d,m),rev)
            for n,v in (("xsdb_started",True),("xsdb_exit_code",0),("error","different failure"),
                        ("exclusive_uart",True),("arm_enabled",True)):
                bad=dict(records);bad["host_session_result.json"]=enc(dict(host,**{n:v}))
                with self.subTest(field=n),self.assertRaises(ValueError):
                    p.no_launch_receipt(bad,guard,prior,d,m)
            for n in ("uart.log","xsdb.log","stage_before.bin","ddr_readbacks/linux.dtb"):
                with self.subTest(extra=n),self.assertRaises(ValueError):
                    p.no_launch_receipt(dict(records,**{n:b""}),guard,prior,d,m)
            for n in ("inputs/"+p.SELF,"verified_bundle/"+p.q.BIT,"transport_manifest.json"):
                bad=dict(records);bad[n]+=b"x"
                with self.assertRaises(ValueError):p.no_launch_receipt(bad,guard,prior,d,m)
            with self.assertRaises(ValueError):p.no_launch_receipt(records,guard+b" ",prior,d,m)

    def test_exact_readbacks_and_stage(self):
        d,m,pins=fixture()
        with patch.multiple(p,**pins),tempfile.TemporaryDirectory() as tmp:
            _,values,tm=p.transport(d,m)
            s=Path(tmp);directory=s/"ddr_readbacks";directory.mkdir()
            for n in ("before","observed","after"):(s/("stage_"+n+".bin")).write_bytes(p.STAGE)
            for r in tm["payloads"]:
                if "address" in r:(directory/r["name"]).write_bytes(values[r["name"]])
            self.assertTrue(p.check_staged(s,values,tm))
            path=directory/"linux.dtb"
            path.write_bytes(values["linux.dtb"][:-1]+b"x")
            with self.assertRaises(ValueError):p.check_staged(s,values,tm)
            path.write_bytes(values["linux.dtb"])
            (s/"stage_after.bin").write_bytes(bytes(136))
            with self.assertRaises(ValueError):p.check_staged(s,values,tm)


if __name__=="__main__":unittest.main()
