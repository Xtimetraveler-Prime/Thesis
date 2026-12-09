"""NAP1 host format and actual AXI retained mover + resident scheduler differential."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "rtl/m08"
sys.path[:0] = [str(ROOT/"src"), str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from neuromorphic_accelerator_v1 import m08_application_bulk_format as fmt
from test_m08_application_resident_scheduler import vectors


def config_fixture(layout):
    pages = [bytes([0xa5])*256 for _ in range(layout.input_slots)]
    for group in range(layout.groups):
        records = [struct.pack("<8I",0,0,0,0,32 if group*layout.lanes+i<layout.hidden else 8,
                               0,0,0x10001000) for i in range(layout.rows(group))]
        for frag in range((len(records)+6)//7):
            pages[layout.config_slot(group,frag)] = layout.config_page(
                17,1,group,frag,records[7*frag:7*(frag+1)])
    return pages


class BulkTransportTests(unittest.TestCase):
    def test_codec_and_layout(self):
        for hidden,lanes,trace,window in ((32,8,True,4608),(32,3,False,7168),(1000,16,True,65536)):
            layout=fmt.Layout(hidden,lanes,trace)
            self.assertEqual(layout.window_bytes,window)
            self.assertEqual(layout.validate_lease((1<<49)-window,window,17),(1<<49)-window)
            for bad in ((1,window,17),(0,window-256,17),(0,window,0),
                        ((1<<49)-window+256,window,17)):
                with self.assertRaises(ValueError):layout.validate_lease(*bad)
            config=config_fixture(layout)
            slots=set()
            for g in range(layout.groups):
                n=layout.rows(g)
                for f in range((n+6)//7):
                    slot=layout.config_slot(g,f);slots.add(slot)
                    raw=config[slot]
                    payload=fmt.unpage(raw,fmt.CONFIG,17,1,0,g,f,min(7,n-7*f)*32)
                    self.assertEqual(len(payload)%32,0)
                self.assertLess(layout.current_slot(g),layout.input_slots)
                self.assertGreaterEqual(layout.result_slot(g),layout.input_slots)
                self.assertLess(layout.result_slot(g)*256+255,window)
                raw=layout.current_page(17,1,1,g,[-(1<<63)]+[(1<<63)-1]*(n-1))
                self.assertEqual(struct.unpack_from("<q",raw,32)[0],-(1<<63))
                live=bytes([0x21,0,0,0] if trace else [0x21])*n
                result=fmt.page(fmt.TRACE if trace else fmt.LIVE,17,1,1,g,0,live)
                self.assertEqual(layout.decode_result(result,17,1,1,g),
                                 ((1,True,0 if trace else None),)*n)
                for offset in (0,4,8,12,16,20,24,28,255):
                    bad=bytearray(result);bad[offset]^=1
                    with self.assertRaises(ValueError):layout.decode_result(bytes(bad),17,1,1,g)
                bad=bytearray(result);bad[32]=0x40
                with self.assertRaises(ValueError):layout.decode_result(bytes(bad),17,1,1,g)
            self.assertTrue(slots.isdisjoint(range(layout.input_slots,layout.input_slots+layout.groups)))
            with self.assertRaises(ValueError):layout.current_page(17,1,25,0,[1]*layout.rows(0))
            with self.assertRaises(ValueError):layout.current_page(17,1,0,layout.groups-1,[1]*layout.rows(layout.groups-1))
            with self.assertRaises(ValueError):layout.current_page(17,1,1,0,[1<<63]*layout.rows(0))
            with self.assertRaises(ValueError):layout.config_slot(layout.groups,0)

    def run_rtl(self, hidden, lanes, trace, frames, negative=False, enable=True):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
        layout=fmt.Layout(hidden,lanes,trace)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);vf=d/"vectors.hex";cf=d/"config.hex"
            vf.write_text("\n".join(vectors(hidden,frames))+"\n")
            cf.write_text("\n".join(f"{int.from_bytes(p,'little'):0512x}" for p in config_fixture(layout))+"\n")
            top="tb_m08_application_bulk_transport";exe=d/"sim"
            cmd=["iverilog","-g2012","-s",top,"-o",str(exe)]
            for key,val in (("HIDDEN",hidden),("LANES",lanes),("TRACE",int(trace)),("FRAMES",frames),
                            ("NEGATIVE",int(negative)),("ENABLE",int(enable))):
                cmd+=["-P",f"{top}.{key}={val}"]
            cmd.extend(str(RTL/n) for n in ("m08_m085_axi128_retained_page_engine.v",
                        "m08_application_resident_scheduler.v","m08_application_bulk_transport.v",
                        "tb_m08_application_bulk_transport.sv"))
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=subprocess.run(["vvp",str(exe),f"+vectors={vf}",f"+config={cf}"],
                                  capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            if not enable:
                self.assertIn("M08_APPLICATION_BULK_DISABLED_PASS",result.stdout)
            else:
                g=layout.groups
                config_reads=sum((layout.rows(i)+6)//7 for i in range(g))
                reads=frames*(config_reads+g+26*2*g)
                writes=frames*27*g
                self.assertIn(f"M08_APPLICATION_BULK_PARITY_PASS hidden={hidden} lanes={lanes} trace={int(trace)} "
                    f"frames={frames} ticks={frames*26} updates={frames*26*(hidden+10)} commands={frames*27} "
                    f"reads={reads} writes={writes} bytes={256*(reads+writes)}",result.stdout)
                if negative:
                    self.assertIn("M08_APPLICATION_BULK_NEGATIVE_PASS cases=27",result.stdout)
            print(result.stdout)

    def test_track_a_actual_axi_and_faults(self):
        self.run_rtl(32,8,True,2,negative=True)

    def test_track_a_compact_live_only(self):
        self.run_rtl(32,3,False,1)

    def test_track_b_actual_axi_fragmented_admission(self):
        self.run_rtl(1000,16,True,1)

    def test_default_deny(self):
        self.run_rtl(32,8,True,1,enable=False)
