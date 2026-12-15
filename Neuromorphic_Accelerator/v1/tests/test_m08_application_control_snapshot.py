"""Post-service source, diagnostic arithmetic and UART shape; no board."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_snapshot as p


def fixture():
    lines=["arch_timer: cp15 timer(s) running at 99.99MHz (phys).",
           "NOTICE:  NPS1 op=3 rc=0 state=3 seq=297",
           "NOTICE:  NPS1_CONTROL_PROFILE v=1 freq=99990000 lives=111618 seq=10715625"]
    for name,count in (("first",1),("service",111616),("tail",1)):
        ticks=[100000*count,90000*count,80000*count]
        words=[v for t in ticks for v in (t>>32,t&0xffffffff)]
        lines.append("NOTICE:  NPS1_CONTROL_TICKS "+name+" "+" ".join("%x"%v for v in words))
    lines+=["npc1-static-owner a4000000.npc1: M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
            "M08_APPLICATION_CAPTURE_BEGIN","M08_APPLICATION_CAPTURE_END"]
    return ("\n".join(lines)+"\n").encode()


class ControlSnapshotTests(unittest.TestCase):
    def test_actual_c_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"snapshot"
            c=subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
                "-I",str(ROOT/"firmware/tfa2025_2"),str(ROOT/"tests/m08_application_control_snapshot_test.c"),
                "-o",str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            c=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            self.assertEqual(c.stdout,"M08_CONTROL_SNAPSHOT_PASS windows=3 negative=7 extra=1\n")
            print(c.stdout,end="")

    def test_source_overlay_and_no_authorization_change(self):
        raw=(ROOT/"firmware/tfa2025_2/m08_application_custom_svc.c").read_bytes()
        old=p.source.service(raw)
        new=p.service(old)
        self.assertEqual(new.count(b"rc=nps_call("),1)
        self.assertEqual(new.count(b"SMC_RET1(handle,(uint64_t)(int64_t)rc);"),1)
        self.assertIn(b"if(x1==NPS_LIVE)ncp_enter",new)
        self.assertIn(b"if(x1==NPS_LIVE)ncp_leave",new)
        self.assertIn(b"x1<NPS_CLAIM || x1>NPS_ARM",new)
        self.assertIn(b"else if(diagnostic<0)NOTICE",new)
        self.assertIn(b"spin_unlock(&app_lock);",new)
        with self.assertRaises(ValueError):p.service(old.replace(b"static struct m085_t3_client lifetime;",b""))

    def test_uart_summary(self):
        result=p.review_uart(fixture(),120000000000)
        self.assertEqual(result["windows"]["service"]["exchanges"],10715136)
        self.assertEqual(result["windows"]["service"]["inclusive_ticks"]["live"],11161600000)
        self.assertAlmostEqual(sum(result["service_exclusive_fraction"].values()),1.0)
        self.assertFalse(result["physical_acceptance"])

    def test_uart_refusals(self):
        raw=fixture()
        for bad in (raw.replace(b"lives=111618",b"lives=111617"),
                    raw.replace(b"seq=10715625",b"seq=10715624"),
                    raw.replace(b"freq=99990000",b"freq=100000000"),
                    raw.replace(b"TICKS service",b"TICKS tail"),
                    raw.replace(b"0000",b"g0000"),
                    raw+ b"NOTICE:  NPS1_CONTROL_PROFILE_INVALID\n",
                    raw.replace(b"NOTICE:  NPS1_CONTROL_TICKS tail",b"noise\nNOTICE:  NPS1_CONTROL_TICKS tail"),
                    raw.replace(b"frames=1024",b"frames=1023")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):p.review_uart(bad,120000000000)
        with self.assertRaises(ValueError):p.review_uart(raw,1)

    def test_wrong_archive_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"bad.tar.gz";f.write_bytes(b"bad")
            with self.assertRaises(ValueError):p.candidate(f)


if __name__=="__main__":unittest.main()
