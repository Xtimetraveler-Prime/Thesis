"""Exclusive accounting and actual generated C/RTL differential, no board."""
import ctypes as C
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_m08_application_native as base
sys.path.insert(0,str(base.ROOT/"scripts"))
import m08_application_track_a_profile as p


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        path=Path(cls.tmp.name)
        (path/"m08_application_native.h").write_bytes(p.runtime((p.ROOT/p.RUNTIME).read_bytes()))
        shutil.copyfile(p.ROOT/p.ACCOUNT,path/"m08_application_profile.h")
        cc=shutil.which("cc")
        if not cc:raise AssertionError("real C compiler required")
        so=path/"profile.so"
        result=subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic",
             "-O2","-shared","-fPIC","-I",str(path),
             str(p.ROOT/"tests/m08_application_profile_shim.c"),"-o",str(so)],
             capture_output=True,text=True,timeout=30)
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
        cls.lib=C.CDLL(str(so))
        cls.lib.new_session.restype=base.P
        cls.lib.delete_session.argtypes=[base.P]
        cls.lib.init_session.argtypes=[base.P,C.POINTER(base.IO),base.P,C.POINTER(base.Model),base.U]
        cls.lib.run_session.argtypes=[base.P,C.POINTER(base.B),base.U,C.POINTER(base.Result),C.POINTER(base.Row),base.U]
        cls.lib.failed_session.argtypes=[base.P]

    def test_exclusive_accounting(self):
        self.assertEqual(self.lib.accounting(),0)
        print("M08_PROFILE_EXCLUSIVE_ACCOUNTING_PASS")

    def test_trace_off_real_rtl(self):
        base.NativeRuntimeTests.real(self,32,8,False,(bytes((i*29)%256 for i in range(784)),bytes(784)))
        print("M08_PROFILE_TRACE_OFF_RTL_PARITY_PASS")

    def test_terminal(self):
        base.NativeRuntimeTests.test_terminal(self)

    def test_owner_source_and_identity(self):
        raw=(p.ROOT/p.OWNER).read_bytes()
        actual=p.owner(raw)
        old=p.trace.live_owner(raw)
        for anchor in (b"arm_smccc_smc(APP_FID,op,a,b,0,0,0,0,&r);",b"app_smc(APP_LIVE,0,0)==1UL",
                       b"writel(v,(u8 __iomem *)csr+off);",b"readl((u8 __iomem *)csr+off);",
                       b"cond_resched();",b"if(rc){app_quarantine(NULL);memset(capture,0,sizeof(capture));}"):
            self.assertEqual(actual.count(anchor),old.count(anchor))
            self.assertGreater(actual.count(anchor),0)
        self.assertLess(actual.index(b"app_capture(i,&r);"),actual.index(b"end_ns=ktime_get_raw_ns();"))
        self.assertLess(actual.index(b"np_finish(end_ns)"),actual.index(b"app_profile_capture(timing+16);"))
        self.assertLess(actual.index(b"app_profile_capture(timing+16);"),actual.index(b"cond_resched();"))
        for fn,path in ((p.owner,p.OWNER),(p.runtime,p.RUNTIME)):
            with self.assertRaises(ValueError):fn((p.ROOT/path).read_bytes()+b"\n")

    def test_capture_coverage_and_faults(self):
        counts=(0,25,0,0,0,0,0,0,0,0)
        calls=(0,26,26,109,383,400,27,162)
        ns=(10,10,10,10,10,10,10,10)
        raw=b"".join(struct.pack("<17IQQ8Q8I4Q",i+1,1,*counts,27,329,162,125696,0,
                        100+100*i,180+100*i,*ns,*calls,2+2*sum(calls),1,3,256)
                      for i in range(1024))
        model=([],[],bytes(1024*784))
        with patch.object(p.population.batch.pilot,"reference",return_value=(counts,1,())) as oracle:
            report=p.review_capture(raw,model)
            self.assertEqual(oracle.call_count,1024)
            self.assertEqual(report["median_service_ns"],80)
            self.assertEqual(report["component_rows"][0]["duration_ns"]["smc"],10)
            self.assertFalse(report["physical_acceptance"])
            self.assertFalse(report["hardware_trace"])
            for offset in (0,60,84,148+3*4,180,188,212+196):
                bad=bytearray(raw);bad[offset]^=1
                with self.assertRaises(ValueError):p.review_capture(bad,model)
            with self.assertRaises(ValueError):p.review_capture(raw[:-1],model)


if __name__=="__main__":
    unittest.main()
