"""Actual packed-live C/RTL closed loop; no native route or hardware authority."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import test_m08_application_native_route as original
from test_m08_application_native import Native,IO,Model,Row,Result,P,U,B
from test_m08_application_host import RTLBackend,network,compare,fmt,host
from loihi_twin_v2.p06_input_contract import image_event_schedule

sys.path.insert(0,str(original.ROOT/"scripts"))
import m08_application_track_a_packed_live as opt


class PackedBackend(RTLBackend):
    def __init__(self,exe,corrupt=None):
        super().__init__(exe)
        self.result_slots=[]
        self.corrupt=corrupt
    def read_page(self,slot):
        raw=super().read_page(slot)
        self.result_slots.append(slot)
        if slot!=opt.RESULT_SLOT:
            raise AssertionError("nonpacked result slot")
        if self.corrupt:
            raw=bytearray(raw)
            raw[self.corrupt[0]]^=self.corrupt[1]
            raw=bytes(raw)
        return raw


class PackedLiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name)
        self.staged=self.work/"source";self.staged.mkdir()
        opt.stage(self.staged)

    def lib(self,packed):
        so=self.work/("packed.so" if packed else "old.so")
        inc=self.staged/"kernel" if packed else opt.ROOT/"kernel"
        p=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic",
            "-O2","-shared","-fPIC","-I",str(inc),str(opt.ROOT/"tests/m08_application_native_shim.c"),
            "-o",str(so)],capture_output=True,text=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        lib=C.CDLL(str(so))
        lib.new_session.restype=P
        lib.delete_session.argtypes=[P]
        lib.init_session.argtypes=[P,C.POINTER(IO),P,C.POINTER(Model),U]
        lib.run_session.argtypes=[P,C.POINTER(B),U,C.POINTER(Result),C.POINTER(Row),U]
        lib.failed_session.argtypes=[P]
        return lib

    def compile(self,packed=True,enable=1,frames=2):
        s=original.fixture()
        if packed:
            s=opt.replace(s,"normal_read(4,32'h00010000)","normal_read(4,32'h00010001)")
            s=opt.replace(s,"read_slot==SLOTS-1","read_slot==IN_SLOTS")
            s=opt.replace(s,'                "Q":begin',
                '                "V":begin corrupt_verify=1;$display("RPC OK");$fflush();end\n'
                '                "Q":begin\n'
                f'                    if(actual_ar!={194*frames} || actual_aw!={27*frames})$fatal(1,"packed actual transaction count");')
            # Independent bus check even if DUT's own counters lie.
            s=opt.replace(s,"m_axi_awaddr>=BASE+SIZE","m_axi_awaddr!=BASE+256*IN_SLOTS")
        tb=self.work/"tb.sv";tb.write_text(s)
        exe=self.work/"sim"
        paths=[str(self.staged/n if packed and n in opt.PINS else opt.ROOT/n)
               for n in original.route.SOURCES]
        if not packed:
            top=self.work/Path(opt.TOP).name
            top.write_bytes(opt.derive(opt.TOP,(opt.ROOT/opt.TOP).read_bytes()))
            paths=[str(top) if n==str(opt.ROOT/opt.TOP) else n for n in paths]
        p=subprocess.run(["iverilog","-g2012","-s","tb_nps1_native_route","-P",
            "tb_nps1_native_route.TRACE=0","-P",f"tb_nps1_native_route.ENABLE={enable}",
            "-o",str(exe),*paths,str(tb)],capture_output=True,text=True,timeout=60)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        return exe

    def test_traffic_and_source_refusal(self):
        t=opt.traffic()
        self.assertEqual((t["reads"],t["writes"],t["axi_bytes"]),(194,27,56576))
        self.assertEqual(t["baseline_axi_bytes"],125696)
        self.assertEqual(t["window_bytes"],4608)
        for name in opt.PINS:
            with self.assertRaises(ValueError):opt.derive(name,(opt.ROOT/name).read_bytes()+b"\n")

    def test_native_c_real_rtl_two_frames(self):
        io=PackedBackend(self.compile());native=None
        try:
            net=network(32);native=Native(self.lib(True),io,net,fmt.Layout(32,8,False))
            self.assertEqual(native.rc,0,native.error)
            for frame,pixels in enumerate((bytes((i*29)%256 for i in range(784)),bytes(784)),1):
                rc,r,rows=native.run(pixels)
                self.assertEqual(rc,0,native.error)
                self.assertEqual((r.valid,r.frame,r.commands,r.reads,r.writes,r.bytes),(1,frame,27,194,27,56576))
                previous=();observations=[]
                for t,active in enumerate(image_event_schedule(pixels)):
                    decoded=tuple((v.count,bool(v.spike),None) for v in rows[t*42:(t+1)*42])
                    currents=tuple(sum(row[i] for i in active) for row in net.input_weights)+tuple(
                        sum(row[i] for i in previous) for row in net.output_weights)
                    observations.append(host.Observation(t,active,previous,currents,decoded))
                    previous=tuple(i for i,v in enumerate(decoded[:32]) if v[1])
                compare(SimpleNamespace(counts=tuple(r.counts),prediction=r.prediction,trace=tuple(observations)),net,pixels,False)
            self.assertEqual(io.result_slots,[12]*54)
            self.assertEqual(io.barriers,[54,54])
            io.finish()
            print("M08_TRACK_A_PACKED_LIVE_C_RTL_PASS frames=2 bytes_per_frame=56576")
        finally:
            if native:native.close()
            io.close()

    def test_wrong_normal_abi_both_directions(self):
        for packed in (True,False):
            with self.subTest(packed=packed):
                io=PackedBackend(self.compile(packed=packed));native=None
                try:
                    native=Native(self.lib(not packed),io,network(32),fmt.Layout(32,8,False))
                    self.assertNotEqual(native.rc,0)
                    self.assertTrue(io.terminal)
                    self.assertEqual(io.launches,0)
                finally:
                    if native:native.close()
                    io.close()

    def test_corrupt_packed_result_rejected(self):
        # Wrong epoch, group marker, payload length, final partial group row,
        # and nonzero padding, all after actual transport readback.
        exe=self.compile()
        lib=self.lib(True)
        for corrupt in ((12,1),(20,1),(28,1),(73,0x80),(74,1)):
            with self.subTest(corrupt=corrupt):
                io=PackedBackend(exe,corrupt);native=None
                try:
                    native=Native(lib,io,network(32),fmt.Layout(32,8,False))
                    self.assertEqual(native.rc,0)
                    rc,r,rows=native.run(bytes(784))
                    self.assertNotEqual(rc,0);self.assertEqual(r.valid,0)
                    self.assertTrue(io.terminal);self.assertEqual(io.launches,1)
                    self.assertEqual(io.result_slots,[12])
                    self.assertTrue(all(v.count==0 and v.spike==0 for v in rows))
                finally:
                    if native:native.close()
                    io.close()

    def test_actual_readback_mismatch_and_default_deny(self):
        io=PackedBackend(self.compile());native=None
        try:
            native=Native(self.lib(True),io,network(32),fmt.Layout(32,8,False))
            self.assertEqual(native.rc,0)
            io.ok("V")
            rc,r,_=native.run(bytes(784))
            self.assertNotEqual(rc,0);self.assertEqual(r.valid,0)
            self.assertTrue(io.terminal);self.assertEqual(io.result_slots,[])
        finally:
            if native:native.close()
            io.close()
        p=subprocess.run(["vvp",str(self.compile(enable=0))],capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertIn("M08_APPLICATION_NATIVE_ROUTE_DENY_PASS",p.stdout)


if __name__=="__main__":unittest.main()
