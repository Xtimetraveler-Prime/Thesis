import pathlib
import sys
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_startup_probe_pack as pack
import m08_m085_startup_uart_review as uart
from m08_m085_boot_integration_review import sha

class StartupPackTests(unittest.TestCase):
    def test_export_exact_anchor(self):
        source=(ROOT/pack.TCL).read_text()
        self.assertIn("{# of fully routed nets} 19625",pack.export_tcl(source))
        with self.assertRaises(ValueError):pack.export_tcl("wrong")

    def test_runner_only_changed_identities_and_markers(self):
        old={"bl31_load0.bin":b"old0","bl31_load1.bin":b"old1"}
        new={"bl31_load0.bin":b"new0","bl31_load1.bin":b"new1"}
        addr={"bl31_load0.bin":4096,"bl31_load1.bin":53248}
        source=f"m085_check_file $bit 7797837 {pack.PRIOR_BIT}\n"
        for name,data in old.items():
            source+=f"{name} {len(data)} {sha(data)}\n{name} 0x{addr[name]:08x}\n"
        source+="M085_CSR_PROBE [A-Z_]+ FAILED\n"
        source+="            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS\n"
        with self.assertRaises(ValueError):pack.update_runner(source,old,new,addr,addr,b"new")
        with patch.object(pack,"PRIOR_RUNNER",sha(source.encode())):
            updated=pack.update_runner(source,old,new,addr,addr,b"new")
            self.assertIn("PANIC in EL3",updated)
            self.assertIn("4d08c000",updated)
            self.assertNotIn(pack.PRIOR_BIT,updated)
            for data in new.values():self.assertIn(sha(data),updated)

    def test_first_cause_survives_failed_uart(self):
        raw=b"NOTICE: M085_CSR_READ_VALUE a4001010 00000046\r\nNOTICE: M085_CSR_READ_VALUE a40010f0 4d086408\r\nPANIC in EL3.\r\n"
        r=uart.review(raw)
        self.assertEqual(r["status"],"INCOMPLETE_OR_FAILED")
        self.assertEqual(r["observations"][1]["diagnostic"]["first_edge_context"],["reset_loss","operational_seen"])
        self.assertFalse(r["arm_enabled"])
        for value in (0,0x4d080001,0x4d082000):
            with self.assertRaises(ValueError):uart.decode(value)

    def test_two_phase_strict_values(self):
        def phase(name):
            return (f"M085_CSR_PROBE {name} BEGIN; ARM disabled\n"
                    "M085_CSR_READ_BEGIN a4001010\nM085_CSR_READ_VALUE a4001010 00000040\n"
                    "M085_CSR_READ_BEGIN a40010f0\nM085_CSR_READ_VALUE a40010f0 4d08c000\n"
                    f"M085_CSR_PROBE {name} PASS status=00000040; ARM disabled\n")
        log=uart.RUNTIME+"\n"+phase("EL3_BOOT")+phase("LINUX_CLAIM")+uart.IDLE
        # Isolate the phase parser; the original base reviewer has its own
        # real ordered full boot/PS/XMPU regression suite.
        with patch.object(uart,"review_uart",return_value={"status":"DENY_UART_TRANSCRIPT_MATCHES"}):
            self.assertEqual(uart.review(log.encode())["status"],"STARTUP_PROBE_UART_MATCHES")
            for bad in (log.replace("4d08c000","4d080000",1),
                        log.replace("LINUX_CLAIM","EL3_BOOT"),
                        log.replace("M085_CSR_READ_BEGIN a40010f0","",1)):
                self.assertEqual(uart.review(bad.encode())["status"],"INCOMPLETE_OR_FAILED")
