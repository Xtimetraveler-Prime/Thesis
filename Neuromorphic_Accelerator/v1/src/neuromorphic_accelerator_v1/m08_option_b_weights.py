"""NWB1 offline axon-major dense weight format, not a deployable ABI.

Destination-major input matrices are transposed losslessly. A row represents
one source axon, with consecutive destinations and zero 16-byte padding.
One event per distinct source per tick; signed integer sums, no early clamp.
"""
from dataclasses import dataclass
import hashlib
import struct

MAGIC=b"NWB1"
VERSION=1
HEADER=struct.Struct("<4sHH6I32s")
MIN24,MAX24=-(1<<23),(1<<23)-1
WIDTH_CODES={1:"b",2:"h",4:"i"}


def align(n,a=16):
    return (n+a-1)//a*a


def signed_bits(lo,hi):
    if not lo<=0<=hi:
        raise ValueError("signed interval")
    return max(1,(-lo-1).bit_length()+1 if lo<0 else 1,hi.bit_length()+1)


def width_for(lo,hi):
    bits=signed_bits(min(0,lo),max(0,hi))
    return next(w for w in WIDTH_CODES if 8*w>=bits)


def dimensions(src,dst):
    if type(src) is not int or type(dst) is not int or not 1<=src<=1000 or not 1<=dst<=1000:
        raise ValueError("layer geometry")


def matrix(weights):
    if not isinstance(weights,(tuple,list)) or not weights:
        raise ValueError("matrix")
    dst=len(weights)
    src=len(weights[0])
    dimensions(src,dst)
    if any(len(r)!=src or any(type(w) is not int or not MIN24<=w<=MAX24 for w in r) for r in weights):
        raise ValueError("weight geometry or signed24 range")
    return src,dst


@dataclass(frozen=True)
class Layer:
    sources:int
    destinations:int
    width:int
    stride:int
    payload:bytes

    def row(self,axon):
        if type(axon) is not int or not 0<=axon<self.sources:
            raise ValueError("axon index")
        return struct.unpack_from("<"+WIDTH_CODES[self.width]*self.destinations,
                                  self.payload,axon*self.stride)

    def gather(self,active):
        active=tuple(active)
        if any(type(i) is not int or not 0<=i<self.sources for i in active) or len(set(active))!=len(active):
            raise ValueError("distinct active axons required")
        sums=[0]*self.destinations
        for i in active:
            for d,w in enumerate(self.row(i)):
                sums[d]+=w
        return tuple(sums)

    def dense(self):
        return tuple(zip(*(self.row(i) for i in range(self.sources))))

    def statistics(self):
        lo=[0]*self.destinations; hi=lo.copy()
        minimum=MAX24;maximum=MIN24;nonzero=0
        for i in range(self.sources):
            for d,w in enumerate(self.row(i)):
                minimum=min(minimum,w);maximum=max(maximum,w)
                nonzero+=int(w!=0)
                lo[d]+=min(0,w);hi[d]+=max(0,w)
        lower,upper=min(lo),max(hi)
        return dict(sources=self.sources,destinations=self.destinations,
            weights=self.sources*self.destinations,nonzero=nonzero,
            minimum=minimum,maximum=maximum,weight_bits=signed_bits(min(0,minimum),max(0,maximum)),
            stored_weight_bytes=self.width,subset_min=lower,subset_max=upper,
            accumulator_bits=signed_bits(lower,upper),row_stride=self.stride,
            payload_bytes=len(self.payload),image_bytes=HEADER.size+len(self.payload),
            original_signed32_bytes=4*self.sources*self.destinations,
            csr_unpadded_bytes_lower_bound=4*(self.sources+1)+nonzero*(2+self.width))


def encode(weights):
    src,dst=matrix(weights)
    minimum=min(map(min,weights));maximum=max(map(max,weights))
    width=width_for(minimum,maximum)
    stride=align(dst*width)
    pack=struct.Struct("<"+WIDTH_CODES[width]*dst)
    payload=bytearray(src*stride)
    for i in range(src):
        pack.pack_into(payload,i*stride,*(r[i] for r in weights))
    raw=bytes(payload)
    return HEADER.pack(MAGIC,VERSION,width,src,dst,stride,len(raw),0,0,hashlib.sha256(raw).digest())+raw


def decode(raw):
    """Validate geometry, exact length, canonical precision/padding and digest.
    A self digest is integrity only, not authenticated package binding.
    """
    if type(raw) is not bytes or len(raw)<HEADER.size:
        raise ValueError("weight image header")
    magic,version,width,src,dst,stride,size,flags,reserved,digest=HEADER.unpack_from(raw)
    dimensions(src,dst)
    if (magic,version)!=(MAGIC,VERSION) or width not in WIDTH_CODES or flags or reserved:
        raise ValueError("weight image identity")
    if stride!=align(dst*width) or size!=src*stride or len(raw)!=HEADER.size+size:
        raise ValueError("weight image extent")
    payload=raw[HEADER.size:]
    if hashlib.sha256(payload).digest()!=digest:
        raise ValueError("weight image digest")
    layer=Layer(src,dst,width,stride,payload)
    minimum=MAX24;maximum=MIN24
    for i in range(src):
        row=layer.row(i)
        minimum=min(minimum,min(row));maximum=max(maximum,max(row))
        if any(payload[i*stride+dst*width:(i+1)*stride]):
            raise ValueError("nonzero row padding")
    if minimum<MIN24 or maximum>MAX24 or width!=width_for(minimum,maximum):
        raise ValueError("noncanonical weight precision")
    return layer


def layout(images):
    """Relative 256-byte-aligned candidate extents, NOT a physical map."""
    offset=0;rows=[]
    for name,raw in images:
        layer=decode(raw)
        offset=align(offset,256)
        rows.append(dict(name=name,offset=offset,bytes=len(raw),**layer.statistics()))
        offset+=len(raw)
    return dict(layers=rows,aligned_weight_bytes=align(offset,256),
                existing_reservation_bytes=1048576,
                weights_only_fit_1mib=align(offset,256)<=1048576,
                physical_mapping_authorized=False)
