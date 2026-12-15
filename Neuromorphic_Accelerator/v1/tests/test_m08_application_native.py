"""Actual C Option A runtime, live HPM RTL and independent frozen oracle."""
import ctypes as C
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace

from test_m08_application_host import (RTLBackend, FaultBackend, network, compare,
                                        fmt, host, ROOT, RTL)
from loihi_twin_v2.p06_input_contract import image_event_schedule

U=C.c_uint32; I=C.c_int32; B=C.c_uint8; P=C.c_void_p
Read=C.CFUNCTYPE(C.c_int,P,U,C.POINTER(U))
Write=C.CFUNCTYPE(C.c_int,P,U,U)
Page=C.CFUNCTYPE(C.c_int,P,U,C.POINTER(B))
Action=C.CFUNCTYPE(C.c_int,P)
Notify=C.CFUNCTYPE(None,P)


class IO(C.Structure):
    _fields_=[("read",Read),("write",Write),("stage",Page),("publish",Action),
              ("acquire",Action),("result",Page),("expired",Action),("quarantine",Notify)]


class Model(C.Structure):
    _fields_=[("hidden",U),("lanes",U),("trace",U),("input",C.POINTER(I)),
              ("output",C.POINTER(I)),("input_count",U),("output_count",U),
              ("records",C.POINTER(B)),("record_bytes",U)]


class Row(C.Structure):
    _fields_=[("count",U),("spike",U),("voltage",I)]


class Result(C.Structure):
    _fields_=[("valid",U),("frame",U),("prediction",U),("counts",U*10),
              ("commands",U),("reads",U),("writes",U),("bytes",U)]


class Native:
    def __init__(self,lib,io,net,layout,polls=20000):
        self.lib=lib;self.io=io;self.layout=layout;self.error=None;self.expire=False
        self.staged=[];self.commands=[];self.pending=[]
        w1=[v for row in net.input_weights for v in row]
        w2=[v for row in net.output_weights for v in row]
        raw=b"".join(net.records)
        self.arrays=((I*len(w1))(*w1),(I*len(w2))(*w2),(B*len(raw)).from_buffer_copy(raw))
        self.model=Model(layout.hidden,layout.lanes,int(layout.trace),self.arrays[0],
                         self.arrays[1],len(w1),len(w2),self.arrays[2],len(raw))
        def checked(fn):
            def wrapper(*args):
                try:fn(*args);return 0
                except BaseException as e:self.error=e;return -1
            return wrapper
        def read(_,off,out):out[0]=io.read32(off)
        def write(_,off,val):
            io.write32(off,val)
            if off==host.LAUNCH:
                self.commands.append((val,tuple(self.pending)));self.pending.clear()
        def stage(_,slot,data):
            raw=C.string_at(data,256);io.write_page(slot,raw);self.pending.append((slot,raw))
        def result(_,slot,data):C.memmove(data,io.read_page(slot),256)
        self.callbacks=IO(Read(checked(read)),Write(checked(write)),Page(checked(stage)),
                          Action(checked(lambda _:io.publish_inputs())),
                          Action(checked(lambda _:io.acquire_results())),Page(checked(result)),
                          Action(lambda _:int(self.expire)),Notify(lambda _:io.quarantine()))
        self.s=lib.new_session()
        if not self.s:raise MemoryError
        self.rc=lib.init_session(self.s,C.byref(self.callbacks),None,C.byref(self.model),polls)

    def run(self,pixels,capture=True):
        r=Result();n=(self.layout.hidden+10)*26 if capture else 0
        rows=(Row*n)() if n else None
        raw=(B*len(pixels)).from_buffer_copy(pixels)
        rc=self.lib.run_session(self.s,raw,len(pixels),C.byref(r),rows,n)
        return rc,r,rows

    def close(self):self.lib.delete_session(self.s)


class NativeRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cc=shutil.which("cc")
        if not cc:raise AssertionError("real C compiler required")
        so=Path(cls.tmp.name)/"native.so"
        result=subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic",
             "-O2","-shared","-fPIC","-I",str(ROOT/"kernel"),
             str(ROOT/"tests/m08_application_native_shim.c"),"-o",str(so)],
             capture_output=True,text=True,timeout=30)
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
        cls.lib=C.CDLL(str(so))
        cls.lib.new_session.restype=P
        cls.lib.delete_session.argtypes=[P]
        cls.lib.init_session.argtypes=[P,C.POINTER(IO),P,C.POINTER(Model),U]
        cls.lib.run_session.argtypes=[P,C.POINTER(B),U,C.POINTER(Result),C.POINTER(Row),U]
        cls.lib.failed_session.argtypes=[P]

    def real(self,hidden,lanes,trace,images):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"))
        layout=fmt.Layout(hidden,lanes,trace);net=network(hidden)
        top="tb_m08_application_host_rpc";exe=Path(self.tmp.name)/f"sim{hidden}"
        cmd=["iverilog","-g2012","-s",top,"-o",str(exe)]
        for k,v in (("HIDDEN",hidden),("LANES",lanes),("TRACE",int(trace))):
            cmd+=["-P",f"{top}.{k}={v}"]
        cmd.extend(str(RTL/n) for n in ("m08_m085_normal_control_bridge.v","m08_application_secure_authority.v",
            "m08_m085_axi_retained_observer.v","m08_m085_axi128_retained_page_engine.v",
            "m08_application_resident_scheduler.v","m08_application_bulk_transport.v",
            "m08_application_control.v","m08_application_hpm_control.v","tb_m08_application_host_rpc.sv"))
        c=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        self.assertEqual(c.returncode,0,c.stdout+c.stderr)
        io=RTLBackend(exe);native=None
        try:
            native=Native(self.lib,io,net,layout)
            self.assertEqual(native.rc,0,native.error)
            routed=0;traffic=0;n=hidden+10
            for frame,pixels in enumerate(images,1):
                rc,r,rows=native.run(pixels)
                self.assertEqual(rc,0,native.error);self.assertEqual(r.valid,1)
                self.assertEqual(r.frame,frame)
                commands=native.commands[(frame-1)*27:frame*27]
                expected=[]
                for g in range(layout.groups):
                    rec=net.records[g*lanes:g*lanes+layout.rows(g)]
                    for f in range((len(rec)+6)//7):
                        expected.append((layout.config_slot(g,f),layout.config_page(1,frame,g,f,rec[f*7:f*7+7])))
                self.assertEqual(commands[0],(0,tuple(expected)))
                observations=[];previous=()
                for t,active in enumerate(image_event_schedule(pixels)):
                    decoded=tuple((x.count,bool(x.spike),x.voltage if trace else None)
                                  for x in rows[t*n:(t+1)*n])
                    currents=tuple(sum(row[i] for i in active) for row in net.input_weights)+tuple(
                                   sum(row[i] for i in previous) for row in net.output_weights)
                    expected=tuple((layout.current_slot(g),layout.current_page(
                        1,frame,t,g,currents[g*lanes:g*lanes+layout.rows(g)])) for g in range(layout.groups))
                    self.assertEqual(commands[t+1],(256|t,expected))
                    observations.append(host.Observation(t,active,previous,currents,decoded))
                    routed+=len(previous)
                    previous=tuple(i for i,x in enumerate(decoded[:hidden]) if x[1])
                compare(SimpleNamespace(counts=tuple(r.counts),prediction=r.prediction,trace=tuple(observations)),net,pixels,trace)
                g=layout.groups;cfg=sum((layout.rows(i)+6)//7 for i in range(g))
                reads=cfg+53*g;writes=27*g
                self.assertEqual((r.commands,r.reads,r.writes,r.bytes),(27,reads,writes,256*(reads+writes)))
                traffic+=r.bytes
            self.assertGreater(routed,0)
            self.assertEqual(io.barriers,[27*len(images)]*2)
            io.finish()
            print(f"M08_APPLICATION_NATIVE_RTL_PASS hidden={hidden} lanes={lanes} trace={int(trace)} frames={len(images)} "
                  f"ticks={26*len(images)} updates={n*26*len(images)} axi_bytes={traffic} routed_hidden={routed}")
        finally:
            if native:native.close()
            io.close()

    def test_track_a(self):
        self.real(32,8,True,(bytes((i*29)%256 for i in range(784)),bytes(784)))

    def test_track_b(self):
        self.real(1000,16,False,(bytes([255])*784,))

    def test_terminal(self):
        layout=fmt.Layout(32,8,True);net=network(32,zero=True)
        cases=("identity","geometry","window","initial_counter","stage_io","publish_io","stage_ack",
               "launch_io","timeout","fault","token","counter","acquire_io","padding",
               "readback_revoke","continuity","fresh")
        for mode in cases:
            with self.subTest(mode=mode):
                io=FaultBackend(layout,mode);n=Native(self.lib,io,net,layout,3)
                try:
                    if n.rc==0:
                        rc,r,rows=n.run(bytes(784));self.assertEqual(rc,-1);self.assertEqual(r.valid,0)
                        self.assertTrue(all(not (x.count or x.spike or x.voltage) for x in rows))
                    else:self.assertEqual(n.rc,-1)
                    self.assertTrue(io.terminal);self.assertEqual(io.calls[-1],("quarantine",))
                    before=list(io.calls);self.assertEqual(n.run(bytes(784))[0],-1)
                    self.assertEqual(io.calls,before);self.assertEqual(self.lib.failed_session(n.s),1)
                    if mode in ("token","timeout","fault","launch_io","acquire_io"):
                        self.assertFalse(any(x[0]=="read_page" for x in io.calls))
                finally:n.close()
        io=FaultBackend(layout,"ok");n=Native(self.lib,io,net,layout)
        try:
            self.assertEqual(n.rc,0);n.expire=True
            self.assertEqual(n.run(bytes(784))[0],-1);self.assertEqual(io.launches,0)
            self.assertTrue(io.terminal)
        finally:n.close()
        print(f"M08_APPLICATION_NATIVE_TERMINAL_PASS cases={len(cases)+1}")

    def test_model_and_local_validation(self):
        layout=fmt.Layout(32,3,False);net=network(32,zero=True);io=FaultBackend(layout,"ok")
        n=Native(self.lib,io,net,layout)
        try:
            before=list(io.calls);self.assertEqual(n.run(bytes(783))[0],-1);self.assertEqual(io.calls,before)
            rc,r,_=n.run(bytes(784),False);self.assertEqual((rc,r.valid,r.prediction),(0,1,0))
            self.assertEqual(tuple(r.counts),(0,)*10)
        finally:n.close()
        for field,value in (("input_count",1),("record_bytes",1),("trace",2),("hidden",31)):
            io=FaultBackend(layout,"ok");n=Native(self.lib,io,net,layout)
            try:
                setattr(n.model,field,value)
                fresh=self.lib.new_session()
                try:
                    before=list(io.calls)
                    self.assertEqual(self.lib.init_session(fresh,C.byref(n.callbacks),None,C.byref(n.model),3),-1)
                    self.assertEqual(io.calls,before)
                finally:self.lib.delete_session(fresh)
            finally:n.close()
        print("M08_APPLICATION_NATIVE_VALIDATION_PASS")
