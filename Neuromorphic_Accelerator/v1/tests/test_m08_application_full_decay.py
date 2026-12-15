"""Specialization differential: frozen scalar, full network, and actual general RTL."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "rtl/m08"
sys.path[:0] = [str(ROOT/"src"), str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from neuromorphic_accelerator_v1 import m08_application_model as a
from neuromorphic_accelerator_v1 import m08_application_full_decay as fast
from loihi_twin_v2.p06_integer_oracle import LIFState, LIFParameters, lif_step
from loihi_twin_v2.p06_compact_inference import CompactNetwork, infer_image

W1 = tuple(tuple((i*3+j*5)%17-8 if (i+j)%5 else 0 for j in range(784)) for i in range(32))
W2 = tuple(tuple((i+j*2)%11-5 for j in range(32)) for i in range(10))
IMAGES = (bytes(784), bytes((i*29)%256 for i in range(784)), bytes([255])*784)
EXTREMES = (-(1<<63), -(1<<63)+1, a.MIN24-1, a.MIN24, -33, -1, 0, 7, 8, 9,
            31, 32, 33, a.MAX24, a.MAX24+1, (1<<63)-1)


def network():
    return CompactNetwork.from_uniform_parameters(W1, W2, LIFParameters(4096,4096,32),
                                                  LIFParameters(4096,4096,8))


def packed(values, width):
    return sum((v & ((1<<width)-1)) << (i*width) for i,v in enumerate(values))


def vector(hidden, states, counts, spikes):
    value = packed(hidden,64)
    for field,width in ((packed([s.voltage for s in states],24),1008),
                        (packed(counts,5),210), (packed(spikes,1),42)):
        value = (value<<width)|field
    return f"{value:0827x}"


def vectors():
    for image in IMAGES:
        ref = infer_image(network(),image)
        counts = [0]*42
        for t in ref.traces:
            spikes = [int(i in t.hidden_spikes) for i in range(32)] + [
                int(i in t.output_spikes) for i in range(10)]
            counts = [x+y for x,y in zip(counts,spikes)]
            assert tuple(counts[32:]) == t.output_spike_counts
            yield vector(t.hidden_synaptic_inputs, t.hidden_after+t.output_after, counts, spikes)
    # Fourth frame deliberately injects wide hidden current boundaries, not MNIST.
    states = [LIFState()]*42
    counts = [0]*42
    previous = []
    for t in range(26):
        hidden = tuple(EXTREMES[(i+t)%len(EXTREMES)] for i in range(32))
        inputs = hidden + tuple(sum(row[i] for i in previous) for row in W2)
        results = [lif_step(s,LIFParameters(4096,4096,32 if i<32 else 8),c)
                   for i,(s,c) in enumerate(zip(states,inputs))]
        states = [r.state for r in results]
        spikes = [int(r.spiked) for r in results]
        counts = [x+y for x,y in zip(counts,spikes)]
        previous = [i for i in range(32) if spikes[i]]
        yield vector(hidden,states,counts,spikes)


class FullDecayTests(unittest.TestCase):
    def test_scalar_and_admission(self):
        for threshold in (8,32):
            p = a.Params(threshold=threshold)
            for v in (a.MIN24,-1,0,threshold,a.MAX24):
                for c in EXTREMES:
                    for count in (0,25):
                        s = a.State(voltage=v,spikes=count)
                        actual, spike = fast.step(s,p,c,threshold=threshold)
                        ref = lif_step(LIFState(0,v,0),LIFParameters(4096,4096,threshold),c)
                        self.assertEqual((actual.current,actual.voltage,actual.refractory,
                                          actual.spikes,spike),
                                         (ref.state.current,ref.state.voltage,
                                          ref.state.refractory_remaining,count+int(ref.spiked),ref.spiked))
                        self.assertEqual((actual,spike),a.step(s,p,c))
            for bad in (a.Params(current_decay=4095,threshold=threshold),
                        a.Params(voltage_decay=4095,threshold=threshold),
                        a.Params(threshold=threshold+1),a.Params(threshold=threshold,bias=1),
                        a.Params(threshold=threshold,reset=-1),a.Params(threshold=threshold,refractory=1)):
                with self.assertRaises(ValueError): fast.step(a.State(),bad,0,threshold=threshold)
            for bad in (a.State(current=1),a.State(current=-1),a.State(refractory=1)):
                with self.assertRaises(ValueError): fast.step(bad,p,0,threshold=threshold)
            for bad in (1<<63,-(1<<63)-1,True):
                with self.assertRaises(ValueError): fast.step(a.State(),p,bad,threshold=threshold)

    def test_complete_frames(self):
        for image in IMAGES:
            expected = a.run(W1,W2,image,mode="host_current")
            for mode in ("host_current","event_csr"):
                actual = fast.run(W1,W2,image,mode=mode)
                self.assertEqual(actual,expected)
                a.compare_reference(actual,infer_image(network(),image))
        with self.assertRaises(ValueError):
            fast.run(W1,W2,IMAGES[0],mode="host_current",output_params=[a.Params()]*10)
        self.assertEqual(len(list(vectors())),104)

    def test_real_parallel_tile(self):
        # This new functional gate must not silently skip without a simulator.
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            path=d/"vectors.hex"
            path.write_text("\n".join(vectors())+"\n")
            exe=d/"sim"
            cmd=["iverilog","-g2012","-s","tb_m08_application_full_decay_tile","-o",str(exe)]
            cmd.extend(str(RTL/n) for n in ("m08_application_lif24.v",
                "m08_application_full_decay_tile.v","tb_m08_application_full_decay_tile.sv"))
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=subprocess.run(["vvp",str(exe),f"+vectors={path}"],
                                  capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("M08_APPLICATION_FULL_DECAY_TILE_PASS frames=4 ticks=104 lane_updates=4368 negatives=17",result.stdout)
            print(result.stdout)
