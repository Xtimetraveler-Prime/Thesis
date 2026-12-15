"""Real RTL resident scheduler; frozen scalar oracle and synthetic Track A/B geometry."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "rtl/m08"
sys.path[:0] = [str(ROOT/"src"), str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from loihi_twin_v2.p06_integer_oracle import LIFState, LIFParameters, lif_step
from loihi_twin_v2.p06_input_contract import image_event_schedule
from loihi_twin_v2.p06_compact_inference import CompactNetwork, infer_image
from neuromorphic_accelerator_v1 import m08_application_full_decay as fast

IMAGES = (bytes(784), bytes((i*29)%256 for i in range(784)), bytes([255])*784)
BOUNDARIES = (-(1<<63), -(1<<63)+1, -8388609, -8388608, -33, -1, 0, 7, 8, 9,
              31, 32, 33, 8388607, 8388608, (1<<63)-1)


def packed(values, width):
    return sum((v & ((1<<width)-1)) << (i*width) for i,v in enumerate(values))


def weights(hidden):
    w1 = tuple(tuple((i*3+j*5)%17-8 if (i+j)%5 else 0 for j in range(784))
               for i in range(hidden))
    w2 = tuple(tuple((i+j*2)%11-5 for j in range(hidden)) for i in range(10))
    return w1,w2


def vectors(hidden, frames):
    """Reference states are independent; only hidden currents enter the RTL."""
    n = hidden+10
    w1,w2 = weights(hidden)
    params = [LIFParameters(4096,4096,32)]*hidden+[LIFParameters(4096,4096,8)]*10
    for frame in range(frames):
        image = IMAGES[frame] if frame<3 else None
        events = image_event_schedule(image) if image is not None else [()]*26
        ref = (infer_image(CompactNetwork.from_uniform_parameters(w1,w2,params[0],params[-1]),image)
               if hidden==32 and image is not None else None)
        states = [LIFState()]*n
        counts = [0]*n
        previous = []
        for t in range(26):
            if image is None and t<25:
                h = tuple(BOUNDARIES[(i+t)%len(BOUNDARIES)] for i in range(hidden))
            else:
                h = tuple(sum(row[j] for j in events[t]) for row in w1)
            currents = h+tuple(sum(row[j] for j in previous) for row in w2)
            result = [lif_step(s,p,c) for s,p,c in zip(states,params,currents)]
            states = [r.state for r in result]
            spikes = [int(r.spiked) for r in result]
            counts = [a+b for a,b in zip(counts,spikes)]
            previous = [i for i in range(hidden) if spikes[i]]
            if ref:
                trace = ref.traces[t]
                assert tuple(states)==trace.hidden_after+trace.output_after
                assert tuple(counts[hidden:])==trace.output_spike_counts
                assert tuple(previous)==trace.hidden_spikes
            value = packed(h,64)
            for field,width in ((packed([s.voltage for s in states],24),24*n),
                                (packed(counts,5),5*n),(packed(spikes,1),n)):
                value = (value<<width)|field
            yield f"{value:0{(64*hidden+30*n+3)//4}x}"
        if ref:
            candidate = fast.run(w1,w2,image,mode="host_current")
            assert candidate["counts"]==tuple(counts[hidden:])
            assert candidate["prediction"]==max(range(10),key=lambda i:counts[hidden+i])


class ResidentSchedulerTests(unittest.TestCase):
    def run_geometry(self, hidden, lanes, trace, frames=4):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            path=d/"vectors.hex"
            path.write_text("\n".join(vectors(hidden,frames))+"\n")
            exe=d/"sim"
            top="tb_m08_application_resident_scheduler"
            cmd=["iverilog","-g2012","-s",top,"-o",str(exe)]
            for name,value in (("HIDDEN",hidden),("LANES",lanes),("TRACE",trace),("FRAMES",frames)):
                cmd+=["-P",f"{top}.{name}={value}"]
            cmd.extend(str(RTL/name) for name in ("m08_application_resident_scheduler.v",
                                                  "tb_m08_application_resident_scheduler.sv"))
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=subprocess.run(["vvp",str(exe),f"+vectors={path}"],
                                  capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            n=hidden+10
            groups=(n+lanes-1)//lanes
            negatives=18+2*int(n%lanes!=0)
            self.assertIn(f"M08_APPLICATION_RESIDENT_SCHEDULER_PASS hidden={hidden} lanes={lanes} "
                          f"trace={trace} frames={frames} ticks={frames*26} updates={frames*26*n} "
                          f"groups={frames*26*groups} negatives={negatives}",result.stdout)
            print(result.stdout)

    def test_track_a_eight_lanes_trace(self):
        self.run_geometry(32,8,1)

    def test_track_a_three_lanes_fast(self):
        self.run_geometry(32,3,0)

    def test_track_b_geometry_sixteen_lanes(self):
        self.run_geometry(1000,16,1)
