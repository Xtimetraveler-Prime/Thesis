"""No-board tests for exact package gate, transport, attempt and readbacks."""
import hashlib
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
