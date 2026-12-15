"""Real Icarus page RTL vs unchanged v3 scalar and complete Track A trace."""
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path[:0]=[str(ROOT/"src"),str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src")]
from neuromorphic_accelerator_v1 import m08_application_model as a
from loihi_twin_v2.p06_integer_oracle import LIFState,LIFParameters,lif_step
from loihi_twin_v2.p06_compact_inference import CompactNetwork,infer_image

def vector(page,tick,rows,currents):
    # Construct expected page with independent frozen scalar oracle, not a.step.
    updated=[];mask=0
    for i,((s,p),c) in enumerate(zip(rows,currents)):
        ref=lif_step(LIFState(s.current,s.voltage,s.refractory),
            LIFParameters(p.current_decay,p.voltage_decay,p.threshold,p.bias,p.reset,p.refractory),c)
        updated.append((a.State(ref.state.current,ref.state.voltage,
            ref.state.refractory_remaining,s.spikes+int(ref.spiked)),p))
        mask|=int(ref.spiked)<<i
    before=a.pack_page(page,tick,rows)
    after=a.pack_page(page,tick+1,updated)
    values=((page,3),(tick,5),(int.from_bytes(before,"little"),2048),
        (int.from_bytes(struct.pack("<7q",*currents),"little"),448),
        (int.from_bytes(after,"little"),2048),(mask,7))
    word=0
    for v,n in values:word=(word<<n)|v
    return f"{word:01140x}",tuple(updated)

def cases():
    rng=random.Random(20261202)
    boundary=[a.MIN24,-33,-1,0,1,32,33,a.MAX24]
    inputs=[-(1<<63),-(1<<63)+1,-(1<<35),a.MIN24,-1,0,32,33,a.MAX24,1<<35,(1<<63)-1]
    for index in range(96):
        tick=index%26
        rows=[];currents=[]
        for i in range(7):
            s=a.State(rng.choice(boundary),rng.choice(boundary),rng.choice((0,0,1,65535)),rng.randrange(tick+1))
            p=a.Params(rng.choice((0,1,2048,3072,4095,4096)),rng.choice((0,1,3072,4096)),
                       rng.choice((1,8,32,a.MAX24)),rng.choice(boundary),rng.choice((-8,-1,0)),rng.choice((0,1,4,65535)))
            rows.append((s,p));currents.append(inputs[(index*7+i)%len(inputs)])
        yield vector(index%6,tick,rows,currents)[0]
    w1=tuple(tuple((i*3+j*5)%17-8 if (i+j)%5 else 0 for j in range(784)) for i in range(32))
    w2=tuple(tuple((i+j*2)%11-5 for j in range(32)) for i in range(10))
    model=CompactNetwork.from_uniform_parameters(w1,w2,LIFParameters(4096,4096,32),LIFParameters(4096,4096,8))
    ref=infer_image(model,bytes((i*29)%256 for i in range(784)))
    params=[a.Params()]*32+[a.Params(threshold=8)]*10
    state=[a.State() for _ in range(42)]
    for t in ref.traces:
        currents=t.hidden_synaptic_inputs+t.output_synaptic_inputs
        for page in range(6):
            lo=page*7;hi=lo+7
            line,updated=vector(page,t.tick,list(zip(state[lo:hi],params[lo:hi])),currents[lo:hi])
            state[lo:hi]=[s for s,p in updated]
            yield line
        assert tuple((s.current,s.voltage,s.refractory) for s in state)==tuple(
            (s.current,s.voltage,s.refractory_remaining) for s in t.hidden_after+t.output_after)
        assert tuple(s.spikes for s in state[32:])==t.output_spike_counts

class ApplicationRTLTests(unittest.TestCase):
    def test_vector_count(self):
        rows=list(cases())
        self.assertEqual(len(rows),252)
        self.assertTrue(all(len(s)==1140 and int(s,16).bit_length()<=4559 for s in rows))

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_actual_page24_rtl(self):
        rows=list(cases())
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);path=d/"vectors.hex";path.write_text("\n".join(rows)+"\n")
            exe=d/"sim"
            cmd=["iverilog","-g2012","-s","tb_m08_application_page24","-o",str(exe)]
            cmd.extend(str(RTL/n) for n in ("m08_application_lif24.v","m08_application_page24.v","tb_m08_application_page24.sv"))
            c=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            run=subprocess.run(["vvp",str(exe),f"+vectors={path}",f"+n={len(rows)}"],
                capture_output=True,text=True,timeout=60)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn("M08_APPLICATION_PAGE24_ORACLE_PASS vectors=252",run.stdout)
