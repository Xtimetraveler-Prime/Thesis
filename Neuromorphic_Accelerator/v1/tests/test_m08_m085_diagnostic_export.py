import pathlib
import struct
import sys
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_diagnostic_export as export
import m08_m085_deny_uart_review as uart

def make_bit(part=b"xck26sfvc784"):
    b=struct.pack(">H",9)+bytes.fromhex("0ff00ff00ff00ff000")+struct.pack(">H",1)
    for k,v in zip(b"abcd",(b"m085_native_route_wrapper",part,b"2026/11/30",b"12:00:00")):
        b+=bytes([k])+struct.pack(">H",len(v)+1)+v+b"\0"
    p=bytes.fromhex("ffffffffaa995566")+bytes(1016)
    return b+b"e"+struct.pack(">I",len(p))+p

def transcript():
    lines=[uart.STAGE,uart.FINAL]
    lines += ["NOTICE:  M085_PS %08x %08x mask=%08x expected=%08x"%(a,e,m,e)
              for a,m,e in uart.ps_expected()]
    lines += ["NOTICE:  "+uart.HANDOFF,"NOTICE:  M085 HP0 XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000",
              "NOTICE:  "+uart.LOCKED,"NOTICE:  "+uart.NS,"NOTICE:  "+uart.RUNTIME,
              uart.INIT,uart.UNAVAILABLE,uart.IDLE]
    return ("\r\n".join(lines)+"\r\n").encode()

class DiagnosticExportTests(unittest.TestCase):
    def test_bit_header_and_boundaries(self):
        b=make_bit()
        r=export.parse_bit(b)
        self.assertEqual(r["payload_bytes"],1024)
        self.assertEqual(r["device"],"xck26sfvc784")
        for malformed in (b[:-1],b+b"\0",make_bit(b"xc7z020clg400"),b.replace(bytes.fromhex("aa995566"),b"abcd")):
            with self.assertRaises(ValueError):export.parse_bit(malformed)

    def test_exact_transcript(self):
        r=uart.review_uart(transcript())
        self.assertEqual(r["status"],"DENY_UART_TRANSCRIPT_MATCHES")
        self.assertFalse(r["arm_enabled"])
        self.assertFalse(r["physical_release"])
        self.assertEqual(len(r["ps_registers"]),10)

    def test_reject_fault_missing_reordered_or_capture(self):
        b=transcript()
        for bad in (b+b"Kernel panic",b+b"M085_CAPTURE_BEGIN bytes=66048",b+b"M085_SYSFS_MOUNT_FAILED",
                    b.replace(b"lock=00000001",b"lock=00000000"),
                    b.replace(b"ffd80000 00000010",b"ffd80000 00000000"),
                    b.replace(uart.IDLE.encode(),b""),b+uart.STAGE.encode(),
                    b.replace(uart.STAGE.encode(),b"tmp").replace(uart.FINAL.encode(),uart.STAGE.encode()).replace(b"tmp",uart.FINAL.encode()),
                    b+b"\x00"):
            with self.assertRaises(ValueError):uart.review_uart(bad)

    def test_export_native_scope(self):
        t=(ROOT/"scripts/m08_m085_export_diagnostic_bitstream.tcl").read_text()
        for token in ("open_checkpoint $dcp","write_bitstream $bit","report_drc","report_timing_summary",
                      "fan=GND_OBUF_A12","general.maxThreads 2"):
            self.assertIn(token,t)
        for token in ("open_hw_manager","connect_hw_server","program_hw_devices","synth_design","route_design","set_false_path","write_hw_platform"):
            self.assertNotIn(token,t)
