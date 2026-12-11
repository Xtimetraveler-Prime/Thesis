"""New candidate vs unchanged v3 P06 independent oracle; no trained or physical claim."""
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from neuromorphic_accelerator_v1 import m08_application_model as a
from loihi_twin_v2.p06_compact_inference import CompactNetwork,infer_image
from loihi_twin_v2.p06_integer_oracle import LIFState,LIFParameters,lif_step
from loihi_twin_v2.p06_input_contract import image_event_schedule

class ApplicationTests(unittest.TestCase):
    def test_integer_semantics(self):
        for decay in (0,1,3072,4096):
            for v in (a.MIN24,-9,0,32,a.MAX24):
                for c in (-a.MAX24,0,33,1<<35):
                    for refractory in (0,2):
                        p=a.Params(decay,decay,32,-3,0,4)
                        s=a.State(v,v,refractory)
                        actual,fired=a.step(s,p,c)
                        ref=lif_step(LIFState(v,v,refractory),LIFParameters(decay,decay,32,-3,0,4),c)
                        self.assertEqual((actual.current,actual.voltage,actual.refractory,fired),
                                         (ref.state.current,ref.state.voltage,ref.state.refractory_remaining,ref.spiked))
    def test_track_a_modes_and_page_order(self):
        w1=tuple(tuple((i*3+j*5)%17-8 if (i+j)%5 else 0 for j in range(784)) for i in range(32))
        w2=tuple(tuple((i+j*2)%11-5 for j in range(32)) for i in range(10))
        network=CompactNetwork.from_uniform_parameters(w1,w2,LIFParameters(4096,4096,32),LIFParameters(4096,4096,8))
        for pixels in (bytes(784),bytes((i*29)%256 for i in range(784)),bytes([255])*784):
            self.assertEqual(a.schedule(pixels),image_event_schedule(pixels))
            host=a.run(w1,w2,pixels,mode="host_current")
            self.assertEqual(host,a.run(w1,w2,pixels,mode="event_csr",reverse=True))
            a.compare_reference(host,infer_image(network,pixels))
    def test_page_and_rejection(self):
        rows=tuple((a.State(-i,i,i,i),a.Params(threshold=32+i)) for i in range(7))
        page=a.pack_page(3,7,rows)
        self.assertEqual(len(page),256)
        self.assertEqual(a.unpack_page(page,3,7),rows)
        for p,t in ((2,7),(3,8)):
            with self.assertRaises(ValueError):a.unpack_page(page,p,t)
        with self.assertRaises(ValueError):a.schedule(bytes(783))
        with self.assertRaises(ValueError):a.Params(threshold=0)
        with self.assertRaises(ValueError):a.step(a.State(),a.Params(),1<<63)
