"""Offline actual C provider + lifetime protocol and diagnostic overlay tests."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_profile_source as p


class ControlProfileTests(unittest.TestCase):
    def test_actual_provider_protocol_count_and_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"audit"
            c=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware/tfa2025_2"),"-I",str(ROOT/"firmware/boot"),
                str(ROOT/"tests/m08_application_control_audit_test.c"),"-o",str(exe)],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            c=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            self.assertEqual(c.stdout,"M08_CONTROL_PATH_AUDIT_PASS lives=111616 exchanges=10715136 injected=384\n")
            print(c.stdout,end="")

    def test_service_overlay(self):
        raw=(ROOT/"firmware/tfa2025_2/m08_application_custom_svc.c").read_bytes()
        self.assertEqual(p.sha(raw),p.PINS[p.SERVICE])
        out=p.service(raw)
        self.assertIn(b"ncp_enter(&nps_control_stats,NCP_LIVE,read_cntpct_el0())",out)
        self.assertEqual(out.count(b"rc=nps_call("),1)
        self.assertEqual(out.count(b"m085_test3_exchange_fixed(req,res)"),1)
        self.assertIn(b"spin_lock(&app_lock);",out)
        self.assertIn(b"spin_unlock(&app_lock);",out)
        with self.assertRaises(ValueError):p.service(raw.replace(b"rc=nps_call(",b"rc=changed("))

    def test_transport_overlay(self):
        raw=b'''#include "pm_ipi.h"
    start=read_cntpct_el0();
    while(ipi_mb_enquire_status(IPI_ID_APU,IPI_ID_PMU0)&IPI_MB_STATUS_SEND_PENDING){
        if(read_cntpct_el0()-start>=freq/10U)panic();
    }
    dsbsy();
    res[0]=(uint32_t)pm_ipi_buff_read(proc,res+1,6U);
'''
        out=p.transport(raw)
        self.assertIn(b"if(read_cntpct_el0()-start>=freq/10U)panic();",out)
        self.assertIn(b"ncp_enter(&nps_control_stats,NCP_PENDING,start);",out)
        self.assertIn(b"ncp_leave(&nps_control_stats,NCP_PENDING,read_cntpct_el0(),0);",out)
        self.assertEqual(out.count(b"pm_ipi_buff_read(proc,res+1,6U)"),1)
        with self.assertRaises(ValueError):p.transport(raw.replace(b"start=read_cntpct_el0()",b"start=0"))

    def test_unaccepted_archive_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"fake.tar.gz";f.write_bytes(b"not accepted")
            with self.assertRaisesRegex(ValueError,"not accepted"):p.candidate(f)


if __name__=="__main__":unittest.main()
