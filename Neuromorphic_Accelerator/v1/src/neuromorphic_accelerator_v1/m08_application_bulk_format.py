"""NAP1 application page codec, source-only; not a DMA allocation authority."""
from dataclasses import dataclass
import struct

MAGIC = 0x3150414E
CONFIG, CURRENT, LIVE, TRACE = (0x00010101, 0x00010102, 0x00010103, 0x00010104)
PAGE = 256
HEADER = struct.Struct("<8I")


def uint(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("integer range")


@dataclass(frozen=True)
class Layout:
    hidden: int
    lanes: int
    trace: bool = False

    def __post_init__(self):
        uint(self.hidden, 1, 1000)
        uint(self.lanes, 1, 16)
        if type(self.trace) is not bool:
            raise ValueError("trace mode")

    @property
    def groups(self):
        return (self.hidden + 10 + self.lanes - 1) // self.lanes

    @property
    def fragments(self):
        return (self.lanes + 6) // 7

    @property
    def input_slots(self):
        return self.groups * self.fragments

    @property
    def window_bytes(self):
        return PAGE * (self.input_slots + self.groups)

    def rows(self, group):
        uint(group, 0, self.groups - 1)
        return min(self.lanes, self.hidden + 10 - group*self.lanes)

    def validate_lease(self, base, size, generation):
        uint(base, 0, (1 << 49)-1)
        uint(size, self.window_bytes, self.window_bytes)
        uint(generation, 1, (1 << 32)-1)
        if base % PAGE or base + size > 1 << 49:
            raise ValueError("lease aperture/alignment")
        return base

    def config_slot(self, group, fragment):
        rows = self.rows(group)
        uint(fragment, 0, (rows-1)//7)
        return group*self.fragments + fragment

    def current_slot(self, group):
        self.rows(group)
        return group

    def result_slot(self, group):
        self.rows(group)
        return self.input_slots+group

    def config_page(self, generation, frame, group, fragment, records):
        self.config_slot(group,fragment)
        if len(records) != min(7,self.rows(group)-7*fragment):
            raise ValueError("fragment rows")
        if any(type(r) is not bytes or len(r)!=32 for r in records):
            raise ValueError("record size")
        return page(CONFIG,generation,frame,0,group,fragment,b"".join(records))

    def current_page(self,generation,frame,tick,group,sums):
        uint(tick,0,25)
        if len(sums)!=self.rows(group):
            raise ValueError("current rows")
        for i,c in enumerate(sums):
            uint(c,-(1<<63),(1<<63)-1)
            neuron=group*self.lanes+i
            if c and ((tick==0 and neuron>=self.hidden) or (tick==25 and neuron<self.hidden)):
                raise ValueError("boundary current")
        return page(CURRENT,generation,frame,tick,group,0,struct.pack("<"+"q"*len(sums),*sums))

    def decode_result(self,raw,generation,frame,tick,group):
        # Caller must independently observe the adapter's published generation/frame/tick
        # and honor exclusive staging/read ownership. Bytes alone cannot prove publication.
        uint(tick,0,26)
        n=self.rows(group)
        stride=4 if self.trace else 1
        payload=unpage(raw,TRACE if self.trace else LIVE,generation,frame,tick,group,0,n*stride)
        rows=[]
        for i in range(n):
            live=payload[i*stride]
            if live & 0xC0 or (live & 31)>tick or (live & 32 and not live & 31):
                raise ValueError("invalid live state")
            voltage=int.from_bytes(payload[i*stride+1:i*stride+4],"little",signed=True) if self.trace else None
            if self.trace and ((live & 32 and voltage != 0) or (tick==0 and voltage!=0)):
                raise ValueError("invalid voltage")
            rows.append((live&31,bool(live&32),voltage))
        return tuple(rows)


def page(kind,generation,frame,tick,group,fragment,payload):
    uint(kind,CONFIG,TRACE)
    uint(generation,1,(1<<32)-1)
    uint(frame,1,(1<<32)-1)
    uint(tick,0,26)
    uint(group,0,65535)
    uint(fragment,0,2)
    if type(payload) is not bytes or len(payload)>224:
        raise ValueError("payload length")
    return HEADER.pack(MAGIC,kind,generation,frame,tick,group,fragment,len(payload))+payload+bytes(224-len(payload))


def unpage(raw,kind,generation,frame,tick,group,fragment,length):
    uint(length,0,224)
    if type(raw) is not bytes or len(raw)!=PAGE:
        raise ValueError("page size")
    if raw[:32]!=HEADER.pack(MAGIC,kind,generation,frame,tick,group,fragment,length) or any(raw[32+length:]):
        raise ValueError("header/padding mismatch")
    return raw[32:32+length]
