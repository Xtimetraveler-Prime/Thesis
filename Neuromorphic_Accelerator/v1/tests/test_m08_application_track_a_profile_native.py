"""Native profile source/admission tests; no vendor builds, board or timing claims."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_profile_native as n


class ProfileNativeTests(unittest.TestCase):
    def test_envelope_and_gate(self):
        e=n.envelope()
        self.assertEqual((e["capture_bytes"],e["hex_lines"],e["hex_digits"],e["hex_body_crlf_bytes"]),
                         (217088,3392,434176,440960))
        self.assertGreater(e["uart_other_bytes_budget"],65536)
        self.assertFalse(e["physical_authorized"])
        original=n.recovery.recovery_gate()
        s=n.uart_gate(original)
        for x in ("$end-$begin!=3393","434176-$count","$count!=434176",">524288","+600000"):
            self.assertIn(x,s)
        for a,b in (("3393","1345"),("434176","172032"),("524288","262144"),("600000","480000")):
            s=s.replace(a,b)
        self.assertEqual(s,original)
        with self.assertRaises(ValueError):n.uart_gate(original+"\n")

    def test_uart_exact_shape_and_faults(self):
        markers=("M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
            "M085_STARTUP_QUALIFY PASS; ARM disabled","NPS1 boot payload hashes verified; ARM not yet attempted",
            "NPS1 op=1 rc=0 state=1 seq=95","NPS1 op=3 rc=0 state=3 seq=297",
            "M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
            "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN")
        raw=bytes(range(256))*(n.CAPTURE_BYTES//256)
        log=("\n".join(markers)+"\n"+"\n".join(raw[i:i+64].hex() for i in range(0,len(raw),64))+
             "\nM08_APPLICATION_CAPTURE_END\nM08_APPLICATION_IDLE_NO_COMMANDS\n").encode()
        self.assertEqual(n.capture(log),raw)
        for a,b in ((b"CAPTURE_END",b"CAPTURE_BAD"),(b"seq=297",b"seq=95"),
                    (raw[:64].hex().encode(),b"00"),(b"CAPTURE_BEGIN\n",b"CAPTURE_BEGIN\nPANIC\n"),
                    (b"frames=1024",b"frames=1023")):
            with self.assertRaises(ValueError):n.capture(log.replace(a,b,1))
        with self.assertRaises(ValueError):n.capture(log+b"x"*n.UART_LIMIT)

    def test_exact_overlay(self):
        p=n.profile
        owner=(n.ROOT/p.OWNER).read_bytes()
        runtime=(n.ROOT/p.RUNTIME).read_bytes()
        account=(n.ROOT/p.ACCOUNT).read_bytes()
        console=(n.ROOT/"kernel/m08_application_console_init.c").read_bytes()
        d={"effective/"+n.OWNER:p.trace.live_owner(owner),
           "effective/"+n.RUNTIME_PATH:runtime,"effective/"+n.HEADER_PATH:b"header",
           "effective/"+n.CONSOLE:console,"effective/review/other":b"unchanged"}
        files={p.OWNER:p.owner(owner),p.RUNTIME:p.runtime(runtime),p.ACCOUNT:account,n.old.HEADER:b"header"}
        with patch.object(n.ex,"HEADER_SHA",n.q.sha(b"header")):
            actual=n.linux_overlay(d,files)
            self.assertEqual({k for k,v in actual.items() if d.get("effective/"+k)!=v},
                             {n.OWNER,n.RUNTIME_PATH,n.ACCOUNT_PATH})
            with self.assertRaises(ValueError):n.linux_overlay(d,dict(files,**{p.RUNTIME:b"wrong"}))
            with self.assertRaises(ValueError):n.linux_overlay(dict(d,**{"effective/"+n.OWNER:b"wrong"}),files)

    def test_symbol_extents_and_calls(self):
        rows=(("capture",n.CAPTURE_BYTES),("app_pixels",802816),("app_input_weights",100352),
              ("app_output_weights",1280),("app_records",1344))
        sym="\n".join(f"  {i}: 00000000 {size} OBJECT LOCAL DEFAULT 4 {name}"
                      for i,(name,size) in enumerate(rows))
        calls="  10: R_AARCH64_CALL26 ktime_get_raw\n  20: R_AARCH64_CALL26 ktime_get_raw\n  30: R_AARCH64_CALL26 __cond_resched\n"
        n.check_owner(calls,sym,sym)
        hexsym=sym.replace("802816","0xc4000").replace(str(n.CAPTURE_BYTES),hex(n.CAPTURE_BYTES))
        n.check_owner(calls,hexsym,hexsym)
        n.check_pid1(b"/application_capture\0","AArch64\n"+sym)
        for changed in (sym.replace(str(n.CAPTURE_BYTES),"86016"),sym+"\n"+sym):
            with self.assertRaises(ValueError):n.check_owner(calls,changed,sym)
        with self.assertRaises(ValueError):n.check_owner(calls.replace("__cond_resched","other"),sym,sym)
        with self.assertRaises(ValueError):n.check_pid1(b"/application_capture\0","AArch64 INTERP\n"+sym)

    def test_bound_dt_refusal(self):
        with patch.object(n,"parse") as parse:
            with self.assertRaises(ValueError):n.bound_dt(b"wrong",3332,3332)
            parse.assert_not_called()


if __name__=="__main__":unittest.main()
