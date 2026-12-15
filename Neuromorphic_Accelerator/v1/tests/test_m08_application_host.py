"""Host runtime exercised over real full-HPM RTL RPC and fault-injected backend."""
import os
from pathlib import Path
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path[:0]=[str(ROOT/"src"),str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from neuromorphic_accelerator_v1 import m08_application_host as host
from neuromorphic_accelerator_v1 import m08_application_bulk_format as fmt
from neuromorphic_accelerator_v1 import m08_application_model as a
from loihi_twin_v2.p06_integer_oracle import LIFState,LIFParameters,lif_step
from loihi_twin_v2.p06_input_contract import image_event_schedule
from loihi_twin_v2.p06_compact_inference import CompactNetwork,infer_image


class RTLBackend:
    """Test-only RPC, not a physical driver; real RTL performs neural updates."""
    def __init__(self,exe):
        self.p=subprocess.Popen(["vvp",str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,bufsize=0)
        self.buf=b""
        self.terminal=False
        self.barriers=[0,0]
        self.staged=0
        self.published=False
        self.acquired=False
        self.launches=0
        self.rpcs=0
        try:
            if self.line()!="READY":raise AssertionError("RPC boot")
        except BaseException:
            self.close()
            raise

    def line(self):
        deadline=time.monotonic()+10
        while b"\n" not in self.buf:
            remaining=deadline-time.monotonic()
            if remaining<=0 or not select.select([self.p.stdout],[],[],remaining)[0]:
                raise TimeoutError("RTL RPC timeout")
            chunk=os.read(self.p.stdout.fileno(),8192)
            if not chunk:raise RuntimeError("RTL RPC EOF: "+repr(self.buf))
            self.buf+=chunk
        line,self.buf=self.buf.split(b"\n",1)
        if not line.startswith(b"RPC "):raise RuntimeError(line.decode(errors="replace"))
        return line[4:].decode()

    def rpc(self,cmd):
        if self.terminal:raise AssertionError("terminal backend accessed")
        self.rpcs+=1
        self.p.stdin.write((cmd+"\n").encode())
        return self.line()

    def ok(self,cmd):
        if self.rpc(cmd)!="OK":raise AssertionError("RPC acknowledgement")

    def read32(self,offset):
        return int(self.rpc(f"R {offset:x}"),16)

    def write32(self,offset,value):
        if offset==host.STAGE and not self.published:
            raise AssertionError("stage before publish")
        if offset==host.LAUNCH:
            if not self.published:raise AssertionError("launch before publish")
            self.published=False
            self.acquired=False
            self.launches+=1
        self.ok(f"W {offset:x} {value:x}")

    def write_page(self,slot,data):
        if self.published:raise AssertionError("write after publish")
        self.ok(f"P {slot} {int.from_bytes(data,'little'):0512x}")
        self.staged+=1

    def publish_inputs(self):
        if not self.staged or self.published:raise AssertionError("publish sequence")
        self.ok("F");self.barriers[0]+=1;self.staged=0;self.published=True

    def acquire_results(self):
        if self.published or self.acquired:raise AssertionError("acquire sequence")
        self.ok("A");self.barriers[1]+=1;self.acquired=True

    def read_page(self,slot):
        if not self.acquired:raise AssertionError("read before acquire")
        return int(self.rpc(f"G {slot}"),16).to_bytes(256,"little")

    def quarantine(self):
        self.terminal=True # no MMIO

    def finish(self):
        if self.rpc("Q")!="END" or self.p.wait(timeout=10)!=0:
            raise AssertionError("RTL termination")

    def close(self):
        if self.p.poll() is None:
            self.p.kill();self.p.wait(timeout=10)
        self.p.stdin.close();self.p.stdout.close()


def network(hidden,zero=False):
    # Strong, mixed signed rows ensure real hidden->readout spikes in nonzero images.
    w1=tuple(tuple(0 if zero else (i*3+j*5)%17-6 for j in range(784)) for i in range(hidden))
    w2=tuple(tuple(0 if zero else (i+2*j)%11-3 for j in range(hidden)) for i in range(10))
    return host.Network(w1,w2,(a.Params(),)*hidden,(a.Params(threshold=8),)*10)


def compare(result,net,pixels,trace):
    """Independent frozen scalar oracle for both geometries, compact oracle for A."""
    h=net.hidden
    params=(LIFParameters(4096,4096,32),)*h+(LIFParameters(4096,4096,8),)*10
    states=[LIFState()]*(h+10);counts=[0]*(h+10);previous=()
    events=image_event_schedule(pixels)
    if h==32:
        ref=infer_image(CompactNetwork.from_uniform_parameters(net.input_weights,net.output_weights,
                        params[0],params[-1]),pixels)
        assert result.counts==ref.output_counts and result.prediction==ref.predicted_class
    assert len(result.trace)==26
    for t,(active,obs) in enumerate(zip(events,result.trace)):
        currents=tuple(sum(row[i] for i in active) for row in net.input_weights)+tuple(
                        sum(row[i] for i in previous) for row in net.output_weights)
        steps=[lif_step(s,p,c) for s,p,c in zip(states,params,currents)]
        states=[x.state for x in steps]
        counts=[n+int(x.spiked) for n,x in zip(counts,steps)]
        assert (obs.tick,obs.external,obs.prior_hidden,obs.currents)==(t,active,previous,currents)
        assert obs.rows==tuple((n,x.spiked,x.state.voltage if trace else None) for n,x in zip(counts,steps))
        previous=tuple(i for i,x in enumerate(steps[:h]) if x.spiked)
    assert result.counts==tuple(counts[h:])
    assert result.prediction==max(range(10),key=lambda i:counts[h+i])


class FaultBackend:
    """Minimal scripted zero-result fixture, not an RTL substitute."""
    def __init__(self,layout,mode):
        self.layout,self.mode=layout,mode
        self.status=host.READY
        self.token=(0,0,0)
        self.counters=(0,0,0)
        self.stage=0;self.pages={};self.result={}
        self.calls=[];self.launches=0;self.terminal=False
        self.acquired=False;self.published=False

    def call(self,*args):
        if self.terminal:raise AssertionError("terminal IO")
        self.calls.append(args)

    def read32(self,off):
        self.call("read",off)
        if off==host.STATUS:
            if self.mode=="readback_revoke" and self.acquired:return host.FAULT
            return self.status
        values={host.ID:host.IDENTITY,host.ABI:host.VERSION,
                host.GEOMETRY:(self.layout.hidden<<16)|(self.layout.lanes<<8)|int(self.layout.trace),
                host.WINDOW:self.layout.window_bytes,host.GEN:self.token[0],host.FRAME:self.token[1],
                host.TICK:self.token[2],host.READS:self.counters[0],host.WRITES:self.counters[1],
                host.BYTES:self.counters[2]}
        if self.mode=="identity" and off==host.ID:return 0
        if self.mode=="geometry" and off==host.GEOMETRY:return 0
        if self.mode=="window" and off==host.WINDOW:return 1
        if self.mode=="initial_counter" and off==host.READS:return 1
        return values[off]

    def write_page(self,slot,data):
        self.call("stage_page",slot)
        self.pages[slot]=data
        if self.mode=="stage_io":raise OSError("uncertain staging")

    def publish_inputs(self):
        self.call("publish")
        if self.mode=="publish_io":raise OSError("sync failed")
        self.published=True

    def write32(self,off,val):
        self.call("write",off,val)
        if not self.published:raise AssertionError("no publish")
        if off==host.STAGE:
            self.stage=val;self.status|=host.STAGED
            if self.mode=="stage_ack":self.status&=~host.STAGED
            return
        assert off==host.LAUNCH
        self.launches+=1;self.published=False;self.acquired=False
        tick=(val&31)+1 if val&256 else 0
        self.status=0;self.token=(0,0,0)
        if self.mode=="launch_io":raise OSError("uncertain launch")
        if self.mode=="timeout":return
        if self.mode=="fault":self.status=host.FAULT;return
        self.status=host.READY|host.RESULT
        self.token=(1,self.stage,tick)
        if self.mode=="token":self.token=(2,self.stage,tick)
        g=self.layout.groups
        r=len(self.pages)+g
        self.counters=tuple(x+y for x,y in zip(self.counters,(r,g,256*(r+g))))
        if self.mode=="counter":self.counters=(0,0,0)
        self.pages.clear()
        for group in range(g):
            n=self.layout.rows(group);stride=4 if self.layout.trace else 1
            payload=bytearray(n*stride)
            if self.mode=="continuity" and tick==2 and group==0:payload[0]=1
            if self.mode=="fresh" and tick==0 and group==0 and stride==4:payload[1]=1
            raw=fmt.page(fmt.TRACE if self.layout.trace else fmt.LIVE,1,self.stage,tick,group,0,bytes(payload))
            if self.mode=="padding" and group==g-1:raw=raw[:-1]+b"\x01"
            self.result[self.layout.result_slot(group)]=raw

    def acquire_results(self):
        self.call("acquire")
        if self.mode=="acquire_io":raise OSError("sync failed")
        self.acquired=True

    def read_page(self,slot):
        self.call("read_page",slot)
        if not self.acquired:raise AssertionError("read without acquire")
        return self.result[slot]

    def quarantine(self):
        self.calls.append(("quarantine",));self.terminal=True


class HostRuntimeTests(unittest.TestCase):
    def run_real(self,hidden,lanes,trace,images):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
        layout=fmt.Layout(hidden,lanes,trace);net=network(hidden)
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"rpc"
            top="tb_m08_application_host_rpc"
            cmd=["iverilog","-g2012","-s",top,"-o",str(exe)]
            for k,v in (("HIDDEN",hidden),("LANES",lanes),("TRACE",int(trace))):
                cmd+=["-P",f"{top}.{k}={v}"]
            cmd.extend(str(RTL/n) for n in ("m08_m085_normal_control_bridge.v","m08_application_secure_authority.v",
                "m08_m085_axi_retained_observer.v","m08_m085_axi128_retained_page_engine.v",
                "m08_application_resident_scheduler.v","m08_application_bulk_transport.v",
                "m08_application_control.v","m08_application_hpm_control.v","tb_m08_application_host_rpc.sv"))
            c=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            io=RTLBackend(exe)
            try:
                runtime=host.Runtime(io,net,layout)
                routed=0;bytes_total=0
                for frame,pixels in enumerate(images,1):
                    result=runtime.run(pixels,capture=True)
                    compare(result,net,pixels,trace)
                    routed+=sum(len(x.prior_hidden) for x in result.trace)
                    self.assertEqual(result.frame,frame)
                    g=layout.groups;cfg=sum((layout.rows(i)+6)//7 for i in range(g))
                    r=cfg+g+26*2*g;w=27*g
                    self.assertEqual((result.completed_commands,result.read_bursts,result.write_bursts,result.axi_bytes),
                                     (27,r,w,256*(r+w)))
                    bytes_total+=result.axi_bytes
                self.assertGreater(routed,0,"nontrivial live prior-spike routing")
                self.assertEqual(io.barriers,[27*len(images)]*2)
                self.assertEqual(io.launches,27*len(images))
                io.finish()
                print(f"M08_APPLICATION_HOST_REAL_RTL_PASS hidden={hidden} lanes={lanes} trace={int(trace)} "
                      f"frames={len(images)} ticks={26*len(images)} updates={(hidden+10)*26*len(images)} "
                      f"commands={io.launches} axi_bytes={bytes_total} routed_hidden={routed}")
            finally:io.close()

    def test_track_a_live_hpm(self):
        self.run_real(32,8,True,(bytes((i*29)%256 for i in range(784)),bytes(784)))

    def test_track_b_live_hpm(self):
        self.run_real(1000,16,False,(bytes([255])*784,))

    def test_faults_terminal(self):
        layout=fmt.Layout(32,8,True);net=network(32,zero=True)
        cases=("identity","geometry","window","initial_counter","stage_io","publish_io","stage_ack",
               "launch_io","timeout","fault","token","counter","acquire_io","padding",
               "readback_revoke","continuity","fresh")
        for mode in cases:
            with self.subTest(mode=mode):
                io=FaultBackend(layout,mode);runtime=None
                with self.assertRaises((host.SessionError,ValueError,OSError)):
                    runtime=host.Runtime(io,net,layout,max_polls=3)
                    runtime.run(bytes(784))
                self.assertTrue(io.terminal)
                self.assertEqual(io.calls[-1],("quarantine",))
                self.assertEqual(io.calls.count(("quarantine",)),1)
                if runtime is not None:
                    self.assertTrue(runtime.failed)
                    before=list(io.calls)
                    with self.assertRaises(host.SessionError):runtime.run(bytes(784))
                    self.assertEqual(io.calls,before)
                if mode in ("identity","geometry","window","initial_counter","stage_io","publish_io","stage_ack"):
                    self.assertEqual(io.launches,0)
                elif mode=="continuity":self.assertEqual(io.launches,3)
                else:self.assertEqual(io.launches,1)
                if mode in ("token","timeout","fault","launch_io","acquire_io"):
                    self.assertFalse(any(x[0]=="read_page" for x in io.calls))
        print(f"M08_APPLICATION_HOST_TERMINAL_PASS cases={len(cases)}")

    def test_local_validation_and_no_capture(self):
        layout=fmt.Layout(32,3,False);net=network(32,zero=True)
        hp=list(net.hidden_params);hp[0]=a.Params(current_decay=4095)
        with self.assertRaises(ValueError):
            host.Network(net.input_weights,net.output_weights,hp,net.output_params)
        hp[0]=a.Params(threshold=8)
        with self.assertRaises(ValueError):
            host.Network(net.input_weights,net.output_weights,hp,net.output_params)
        bad=[list(x) for x in net.input_weights];bad[0][0]=1<<23
        with self.assertRaises(ValueError):
            host.Network(bad,net.output_weights,net.hidden_params,net.output_params)
        io=FaultBackend(layout,"ok")
        with self.assertRaises(ValueError):host.Runtime(io,net,fmt.Layout(31,3))
        self.assertEqual(io.calls,[])
        runtime=host.Runtime(io,net,layout)
        before=list(io.calls)
        with self.assertRaises(ValueError):runtime.run(bytes(783))
        self.assertEqual(io.calls,before);self.assertFalse(runtime.failed)
        result=runtime.run(bytes(784))
        self.assertEqual((result.counts,result.prediction,result.trace),((0,)*10,0,()))
        self.assertEqual(io.launches,27)
        print("M08_APPLICATION_HOST_VALIDATION_PASS")
