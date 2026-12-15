#!/usr/bin/env python3
"""Offline original v3 Track A first-image comparison, no board or training."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
TWIN=ROOT.parents[1]/"Loihi_Digital_Twin/v3"
sys.path[:0]=[str(ROOT/"src"),str(TWIN/"src")]
from neuromorphic_accelerator_v1 import m08_application_model as a
from loihi_twin_v2.p06_compact_inference import infer_image

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--pixels",type=Path,required=True)
    p.add_argument("--ordinal",type=int,default=0)
    args=p.parse_args()
    raw=args.pixels.read_bytes()
    if len(raw)!=1024*784 or hashlib.sha256(raw).hexdigest()!="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e":
        raise ValueError("require exact original matched TRAIN-derived 1024 image pool")
    if not 0<=args.ordinal<1024:raise ValueError("ordinal")
    from loihi_twin_v2.p06_a3_training import load_candidate,integer_weights_sha256
    from loihi_twin_v2.p06_a4_snapshot import require_pinned_training_candidate,PINNED_CHECKPOINT_SHA256
    if hashlib.sha256((args.checkpoint/"weights_state_dict.pt").read_bytes()).hexdigest()!=PINNED_CHECKPOINT_SHA256:
        raise ValueError("checkpoint identity")
    m,manifest=load_candidate(args.checkpoint)
    require_pinned_training_candidate(manifest,integer_weights_sha256(m))
    n=m.to_integer_network()
    pixels=raw[args.ordinal*784:(args.ordinal+1)*784]
    def convert(p):return a.Params(p.current_decay,p.voltage_decay,p.threshold,p.bias,p.reset_voltage,p.refractory_ticks)
    kw={"hidden_params":tuple(map(convert,n.hidden_params)),"output_params":tuple(map(convert,n.output_params))}
    host=a.run(n.input_to_hidden,n.hidden_to_output,pixels,mode="host_current",**kw)
    event=a.run(n.input_to_hidden,n.hidden_to_output,pixels,mode="event_csr",reverse=True,**kw)
    if host!=event:raise ValueError("mode divergence")
    a.compare_reference(host,infer_image(n,pixels))
    print(json.dumps({"status":"TRACK_A_TWO_MODES_PC_PARITY_ONLY","ordinal":args.ordinal,
        "prediction":host["prediction"],"counts":host["counts"],"neurons":42,"ticks":26,
        "neuron_tick_checks":1092,"physical":False},indent=2))
if __name__=="__main__":main()
