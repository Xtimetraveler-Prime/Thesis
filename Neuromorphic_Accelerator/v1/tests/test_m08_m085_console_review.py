"""Console build review tests: no target execution or physical evidence."""
import stat
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_console_review as review

class ConsoleReviewTests(unittest.TestCase):
    def test_exact_newc_contents(self):
        init=b"example ELF fixture"
        data=review.cpio(init);offset=0;entries={}
        while offset<len(data):
            self.assertEqual(data[offset:offset+6],b"070701")
            fields=[int(data[offset+6+8*i:offset+14+8*i],16) for i in range(13)]
            offset+=110
            name=data[offset:offset+fields[11]-1].decode()
            self.assertEqual(data[offset+fields[11]-1],0)
            offset=(offset+fields[11]+3)&~3
            entries[name]=(fields[1],fields[9],fields[10],data[offset:offset+fields[6]])
            offset=(offset+fields[6]+3)&~3
        self.assertEqual(entries,{"dev":(stat.S_IFDIR|0o755,0,0,b""),
            "dev/console":(stat.S_IFCHR|0o600,5,1,b""),"sys":(stat.S_IFDIR|0o755,0,0,b""),
            "init":(stat.S_IFREG|0o755,0,0,init),"TRAILER!!!":(0,0,0,b"")})
    def test_serial_frame_exact_length(self):
        data=bytes(range(256))*258
        self.assertEqual(len(data),66048)
        lines=["M085_CAPTURE_BEGIN bytes=66048"]+[data[i:i+64].hex() for i in range(0,len(data),64)]+["M085_CAPTURE_END"]
        self.assertEqual(review.decode_capture("\r\n".join(lines)),data)
        for invalid in (lines[:-1],lines[:2]+lines[3:],lines+lines,lines[:1]+["ff"]+lines[2:]):
            with self.assertRaises(ValueError):review.decode_capture("\n".join(invalid))
    def test_native_clock_overlay_and_scope(self):
        s=review.console_overlay(99999001,99999002)
        self.assertIn("clock-frequency = <99999001>",s)
        self.assertIn("clock-frequency = <99999002>",s)
        self.assertIn("console=ttyPS1,115200n8",s)
        self.assertNotIn("m085@a4000000",s)
        for u,p in ((0,99999001),(99999001,0),(500000001,99999001)):
            with self.assertRaises(ValueError):review.console_overlay(u,p)
        t=(ROOT/"scripts/m08_m085_native_console.tcl").read_text()
        for token in ("MIO 36 .. 37","CONFIG.PSU__PMU__GPO","m08_m085_native_pspl_review_top",
                      "UART1_REF_CTRL__ACT_FREQMHZ","LPD_LSBUS_CTRL__ACT_FREQMHZ"):
            self.assertIn(token,t)
        for token in ("write_bitstream","program_hw_devices","launch_runs"):
            self.assertNotIn(token,t)
    def test_pid1_no_command_surface(self):
        s=(ROOT/"kernel/m085_console_init.c").read_text()
        for token in ("M085_INIT_IDLE_NO_COMMANDS","M085_CAPTURE_BEGIN bytes=66048",
                      "M085_CAPTURE_END","/sys/bus/platform/devices/a4000000.m085/commission_capture",
                      'call5(56,-100,','(long)"sysfs",15,0)','call5(101,'):
            self.assertIn(token,s)
        for token in ("/dev/mem","/bin/sh","execve","mmap(","smc #","call5(221,"):
            self.assertNotIn(token,s)
