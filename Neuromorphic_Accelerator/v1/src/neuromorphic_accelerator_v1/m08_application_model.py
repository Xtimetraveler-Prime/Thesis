"""Shared application-path PC candidate. No physical DMA or hardware timing."""
from dataclasses import dataclass
import struct

PIXELS,HIDDEN,OUTPUTS,TICKS=784,32,10,26
PAGE_BYTES,PAGE_ROWS=256,7
MAGIC=0x3141504e # NPA1; distinct from accepted M6NF
MIN24,MAX24=-(1<<23),(1<<23)-1

def checked(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError("integer range")

def sat(v):
    return min(MAX24,max(MIN24,v))

def removed(v,decay):
    magnitude=(abs(v)*decay+4095)//4096
    return -magnitude if v<0 else magnitude

@dataclass(frozen=True)
class Params:
    current_decay:int=4096
    voltage_decay:int=4096
    threshold:int=32
    bias:int=0
    reset:int=0
    refractory:int=0
    def __post_init__(self):
        for v,lo,hi in ((self.current_decay,0,4096),(self.voltage_decay,0,4096),
                         (self.threshold,MIN24,MAX24),(self.bias,MIN24,MAX24),
                         (self.reset,MIN24,MAX24),(self.refractory,0,65535)):
            checked(v,lo,hi)
        if self.threshold<=self.reset:raise ValueError("threshold/reset")

@dataclass(frozen=True)
class State:
    current:int=0
    voltage:int=0
    refractory:int=0
    spikes:int=0
    def __post_init__(self):
        for v,lo,hi in ((self.current,MIN24,MAX24),(self.voltage,MIN24,MAX24),
                        (self.refractory,0,65535),(self.spikes,0,TICKS)):
            checked(v,lo,hi)

def step(s,p,received):
    checked(received,-(1<<63),(1<<63)-1)
    work=sat(s.current+received)
    current=sat(work-removed(work,p.current_decay))
    if s.refractory:
        return State(current,p.reset,s.refractory-1,s.spikes),False
    voltage=sat(sat(s.voltage-removed(s.voltage,p.voltage_decay))+work+p.bias)
    fired=voltage>p.threshold
    return State(current,p.reset if fired else voltage,
                 max(0,p.refractory-1) if fired else 0,s.spikes+int(fired)),fired

def schedule(pixels):
    if type(pixels) is not bytes or len(pixels)!=PIXELS:raise ValueError("784 uint8 pixels")
    return tuple(tuple(i for i,v in enumerate(pixels)
        if (((t+17*i)%25+1)*v)//255>(((t+17*i)%25)*v)//255)
        for t in range(25))+((),)

def matrix(rows,n,m):
    if len(rows)!=n or any(len(row)!=m or any(type(w) is not int or not MIN24<=w<=MAX24
            for w in row) for row in rows):raise ValueError("weight geometry or precision")
    return tuple(tuple(row) for row in rows)

def csr(weights):
    """Axon-major PC candidate: offsets and nonzero destination/weight records."""
    offsets=[0];edges=[]
    for src in range(len(weights[0])):
        edges.extend((dst,row[src]) for dst,row in enumerate(weights) if row[src])
        offsets.append(len(edges))
    return tuple(offsets),tuple(edges)

def gather_dense(weights,active):
    return tuple(sum(row[i] for i in active) for row in weights)

def gather_csr(table,active,dests):
    offsets,edges=table
    out=[0]*dests
    for src in active:
        for dest,weight in edges[offsets[src]:offsets[src+1]]:
            out[dest]+=weight
    return tuple(out)

def pack_page(page,tick,rows):
    checked(page,0,5);checked(tick,0,TICKS)
    if len(rows)!=PAGE_ROWS:raise ValueError("Track A page rows")
    data=struct.pack("<8I",MAGIC,1,page,tick,PAGE_ROWS,0,0,0)
    for s,p in rows:
        data+=struct.pack("<iiIIiiiI",s.current,s.voltage,
            s.refractory|(p.refractory<<16),s.spikes,p.threshold,p.bias,p.reset,
            p.current_decay|(p.voltage_decay<<16))
    return data

def unpack_page(data,page,tick):
    checked(page,0,5);checked(tick,0,TICKS)
    if len(data)!=PAGE_BYTES or struct.unpack_from("<8I",data)!=(MAGIC,1,page,tick,PAGE_ROWS,0,0,0):
        raise ValueError("stale or malformed application page")
    rows=[]
    for i in range(PAGE_ROWS):
        cur,v,r,count,th,bias,reset,dec=struct.unpack_from("<iiIIiiiI",data,32+i*32)
        rows.append((State(cur,v,r&65535,count),Params(dec&65535,dec>>16,th,bias,reset,r>>16)))
    return tuple(rows)

def run(input_weights,output_weights,pixels,*,mode,hidden_params=None,output_params=None,reverse=False):
    """Both modes share state and tick barriers; event CSR is simulated, not PL."""
    w1=matrix(input_weights,HIDDEN,PIXELS);w2=matrix(output_weights,OUTPUTS,HIDDEN)
    if mode not in ("host_current","event_csr"):raise ValueError("input mode")
    hp=tuple(hidden_params if hidden_params is not None else [Params()]*HIDDEN)
    op=tuple(output_params if output_params is not None else [Params(threshold=8)]*OUTPUTS)
    params=hp+op
    if len(hp)!=32 or len(op)!=10 or any(not isinstance(p,Params) for p in params):
        raise ValueError("params")
    pages=[pack_page(i,0,[(State(),p) for p in params[i*7:(i+1)*7]]) for i in range(6)]
    tables=(csr(w1),csr(w2)) if mode=="event_csr" else None
    previous=();trace=[]
    for tick,events in enumerate(schedule(pixels)):
        if tables is None:
            currents=gather_dense(w1,events)+gather_dense(w2,previous)
        else:
            currents=gather_csr(tables[0],events,HIDDEN)+gather_csr(tables[1],previous,OUTPUTS)
        after=[None]*42;fired=[]
        # One page at a time; route source is previous tick, independent of traversal.
        for page in (range(5,-1,-1) if reverse else range(6)):
            rows=unpack_page(pages[page],page,tick)
            updated=[]
            for i,(state,param) in enumerate(rows):
                n=page*7+i
                state,spike=step(state,param,currents[n])
                after[n]=state;updated.append((state,param))
                if spike:fired.append(n)
            pages[page]=pack_page(page,tick+1,updated)
        fired=tuple(sorted(fired))
        trace.append({"tick":tick,"external":events,"received_hidden":previous,
            "currents":currents,"after":tuple(after),"spikes":fired})
        previous=tuple(n for n in fired if n<HIDDEN)
    counts=tuple(s.spikes for s in trace[-1]["after"][HIDDEN:])
    return {"trace":tuple(trace),"counts":counts,"prediction":max(range(OUTPUTS),key=counts.__getitem__),
            "final_pages":tuple(pages),"dropped_boundary_hidden_spikes":previous}

def compare_reference(candidate,reference):
    """Compare only against separately computed frozen twin oracle result."""
    if (len(candidate["trace"])!=26 or len(reference.traces)!=26 or
        candidate["counts"]!=reference.output_counts or candidate["prediction"]!=reference.predicted_class or
        candidate["dropped_boundary_hidden_spikes"]!=reference.dropped_boundary_hidden_spikes):
        raise ValueError("classification divergence")
    for x,y in zip(candidate["trace"],reference.traces):
        if (x["tick"]!=y.tick or x["external"]!=y.external_pixel_indices or
            x["received_hidden"]!=y.received_hidden_spikes or
            x["currents"]!=y.hidden_synaptic_inputs+y.output_synaptic_inputs or
            x["spikes"]!=y.hidden_spikes+tuple(32+k for k in y.output_spikes) or
            tuple((s.current,s.voltage,s.refractory) for s in x["after"])!=
            tuple((s.current,s.voltage,s.refractory_remaining) for s in y.hidden_after+y.output_after) or
            tuple(s.spikes for s in x["after"][HIDDEN:])!=y.output_spike_counts):
            raise ValueError("tick divergence "+str(x["tick"]))
