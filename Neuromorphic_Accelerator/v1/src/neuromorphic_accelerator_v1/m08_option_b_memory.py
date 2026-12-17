"""NWB1 signed8 candidate relative memory layout and fetch geometry.

No physical addresses, cache/DMA ownership, authentication, or native gate.
The 1 MiB figure is an arithmetic constraint, not an admitted new mapping.
"""
from . import m08_option_b_weights as w

RESERVATION=1<<20
BEAT=16
PINS={
    32:("2f145e025f5301640a05d114f0eefe0138528b503a6f39e1660c6bcf94ef1c9f",
        "444aa12f94a02f67cccbae3b6d5db8ce03d9e6fe1dc79e5ef1e7376b92428538"),
    1000:("493adce11cdc6e4ce20482ab11be670a7c500d7452b594e97550401a066f44f8",
          "84dfa16d63524c9e01116a3f49be0511f2245ac43afb7721f886f09353a23655"),
}


def plan(hidden,trace=False):
    if type(hidden) is not int or hidden not in PINS or type(trace) is not bool:
        raise ValueError("admitted signed8 geometry")
    regions=[];layers=[];pos=0

    def region(name,size):
        nonlocal pos
        start=pos
        pos=w.align(start+size,256)
        regions.append(dict(name=name,offset=start,bytes=size,aligned_end=pos))
        return start

    for name,src,dst in (("input_hidden",784,hidden),("hidden_readout",hidden,10)):
        stride=w.align(dst,BEAT)
        start=region(name,w.HEADER.size+src*stride)
        layers.append(dict(name=name,sources=src,destinations=dst,stride=stride,
                           image_offset=start,payload_offset=start+w.HEADER.size,
                           payload_end=start+w.HEADER.size+src*stride))
    region("control",256)
    region("neuron_records",(hidden+10)*32)
    # 25 bitmaps, 784 bits each; 98 actual bytes, aligned row112.
    # Drain tick has no external events. No precomputed hidden spikes.
    region("external_event_bitmaps",25*w.align((784+7)//8,BEAT))
    region("result",256)
    if trace:
        # Candidate 12 bytes per neuron/tick, 256-byte trace metadata.
        region("trace",256+26*(hidden+10)*12)
    return dict(hidden=hidden,trace=trace,layers=layers,regions=regions,
                required_bytes=pos,remaining_bytes=RESERVATION-pos,
                fits=pos<=RESERVATION,physical_authorized=False,
                max_uncached_weight_bytes_per_frame=25*sum(x["sources"]*x["stride"] for x in layers),
                local_state_bytes=(hidden+10)*32,
                local_signed32_accumulator_bytes=(hidden+10)*4,
                local_signed64_accumulator_bytes=(hidden+10)*8)


def beats(hidden,layer,axon):
    p=plan(hidden)
    if type(layer) is not int or layer not in (0,1):
        raise ValueError("layer")
    l=p["layers"][layer]
    if type(axon) is not int or not 0<=axon<l["sources"]:
        raise ValueError("axon")
    start=l["payload_offset"]+axon*l["stride"]
    rows=[]
    for index in range(l["stride"]//BEAT):
        address=start+index*BEAT
        valid=min(BEAT,l["destinations"]-index*BEAT)
        if not l["payload_offset"]<=address<address+BEAT<=l["payload_end"] or valid<=0:
            raise ValueError("fetch outside payload")
        rows.append((address,index*BEAT,(1<<valid)-1,index+1==l["stride"]//BEAT))
    return tuple(rows)
