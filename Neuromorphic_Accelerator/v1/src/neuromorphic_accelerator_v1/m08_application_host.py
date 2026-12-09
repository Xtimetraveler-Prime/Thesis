"""Option A NPC1/NAP1 host runtime. No physical MMIO/DMA backend or ARM authority.

A backend must be a freshly authorized, exclusive, bounded session, with no
other command issuer or buffer writer for its lifetime. Its calls must have
bounded completion; publish_inputs/acquire_results are real platform cache
maintenance and ordering obligations, not Python memory fences. quarantine
is a local terminal notification only: retain allocation, no bus access,
reset, release, retry or rearm. A failure is never evidence of bus drain.
"""
from dataclasses import dataclass
import struct
from threading import Lock
from typing import Protocol

from . import m08_application_model as a
from . import m08_application_full_decay as full
from . import m08_application_bulk_format as fmt

IDENTITY, VERSION = 0x3143504e, 0x00010000
ID, ABI, GEOMETRY, WINDOW, STATUS = 0, 4, 8, 12, 16
GEN, FRAME, TICK, STAGE, LAUNCH = 20, 24, 28, 32, 36
READS, WRITES, BYTES = 48, 52, 56
READY, RESULT, FAULT, STOP, STAGED = 1, 2, 4, 8, 16
GENERATION = 1  # NPC1 one-shot authority, never selected by the caller
MASK = (1 << 32) - 1


class Backend(Protocol):
    """Offsets relative to the reviewed CSR and page slots to the fixed lease."""
    def read32(self, offset: int) -> int: ...
    def write32(self, offset: int, value: int) -> None: ...
    def write_page(self, slot: int, data: bytes) -> None: ...
    def publish_inputs(self) -> None: ...
    def acquire_results(self) -> None: ...
    def read_page(self, slot: int) -> bytes: ...
    def quarantine(self) -> None: ...


@dataclass(frozen=True)
class Network:
    """Actual effective integer weights and deployment parameters; no defaults."""
    input_weights: tuple
    output_weights: tuple
    hidden_params: tuple
    output_params: tuple

    def __post_init__(self):
        h = len(self.input_weights)
        fmt.uint(h, 1, 1000)
        object.__setattr__(self, "input_weights", a.matrix(self.input_weights,h,784))
        object.__setattr__(self, "output_weights", a.matrix(self.output_weights,10,h))
        hp,op=tuple(self.hidden_params),tuple(self.output_params)
        if len(hp)!=h or len(op)!=10:
            raise ValueError("parameter geometry")
        for param,threshold in zip(hp+op,(32,)*h+(8,)*10):
            full.admit(a.State(),param,threshold)
        object.__setattr__(self,"hidden_params",hp)
        object.__setattr__(self,"output_params",op)

    @property
    def hidden(self):
        return len(self.input_weights)

    @property
    def records(self):
        # Fresh state is explicit, actual admitted deployment params serialized.
        return tuple(struct.pack("<iiIIiiiI",0,0,p.refractory<<16,0,
                    p.threshold,p.bias,p.reset,p.current_decay|(p.voltage_decay<<16))
                    for p in self.hidden_params+self.output_params)


@dataclass(frozen=True)
class Observation:
    tick: int
    external: tuple
    prior_hidden: tuple
    currents: tuple
    rows: tuple  # (count, spike, voltage or None), only decoded device bytes


@dataclass(frozen=True)
class FrameResult:
    frame: int
    counts: tuple
    prediction: int
    trace: tuple
    completed_commands: int
    read_bursts: int
    write_bursts: int
    axi_bytes: int


class SessionError(RuntimeError):
    pass


class Runtime:
    """Serial Option A service; one backend/session, consecutive fresh frames.

    The caller/provider establishes exclusive ownership BEFORE construction.
    No release/STOP/ARM, arbitrary address, or recovery interface is provided.
    A poisoned instance never calls the backend again. Invalid local inputs
    before a frame starts may be corrected without touching device state.
    """
    def __init__(self, backend: Backend, network: Network, layout: fmt.Layout,
                 *, max_polls: int=20000):
        fmt.uint(max_polls,1,1000000)
        if not isinstance(network,Network) or not isinstance(layout,fmt.Layout) or network.hidden!=layout.hidden:
            raise ValueError("network/layout mismatch")
        self._io,self._net,self._layout=backend,network,layout
        self._polls=max_polls
        self._lock=Lock()
        self._failed=False
        self._frame=0
        self._token=None
        self._totals=(0,0,0)
        try:
            actual=tuple(self._read(r) for r in (ID,ABI,GEOMETRY,WINDOW))
            expected=(IDENTITY,VERSION,(layout.hidden<<16)|(layout.lanes<<8)|int(layout.trace),
                      layout.window_bytes)
            if actual!=expected or self._status()!=READY or self._read_token()!=(0,0,0) or self._counters()!=(0,0,0):
                raise SessionError("not a fresh matching NPC1 session")
        except BaseException:
            self._poison()
            raise

    @property
    def failed(self):
        return self._failed

    def _poison(self):
        self._failed=True
        try:
            self._io.quarantine()
        except BaseException:
            # Preserve the original failure; notification cannot authorize recovery.
            pass

    def _read(self,offset):
        value=self._io.read32(offset)
        fmt.uint(value,0,MASK)
        return value

    def _status(self):
        status=self._read(STATUS)
        if status & ~(READY|RESULT|FAULT|STOP|STAGED) or status & (FAULT|STOP):
            raise SessionError("fault/stopped/invalid status")
        return status

    def _read_token(self):
        return tuple(self._read(r) for r in (GEN,FRAME,TICK))

    def _counters(self):
        return tuple(self._read(r) for r in (READS,WRITES,BYTES))

    def _expect_idle(self):
        expected=READY if self._token is None else READY|RESULT
        if self._status()!=expected or self._read_token()!=(self._token or (0,0,0)) or self._status()!=expected:
            raise SessionError("unexpected pre-command state")

    def _exchange(self,frame,tick,pages,prior_counts,*,config):
        self._expect_idle()
        for slot,raw in pages:
            self._io.write_page(slot,raw)
        # Backend must finish all input cache sync + ordering before CSR launch.
        self._io.publish_inputs()
        self._expect_idle()
        self._io.write32(STAGE,frame)
        if self._status()!=((READY if self._token is None else READY|RESULT)|STAGED):
            raise SessionError("frame staging not acknowledged")
        self._io.write32(LAUNCH,0 if config else 0x100|tick)
        token=(GENERATION,frame,0 if config else tick+1)
        for _ in range(self._polls):
            status=self._status()
            if status==READY|RESULT:
                if self._read_token()!=token or self._status()!=READY|RESULT:
                    raise SessionError("unexpected result token")
                break
            if status!=0:
                raise SessionError("invalid in-flight status")
        else:
            raise SessionError("bounded result polling exhausted")
        # No result buffer reads before exact committed token. Backend must
        # invalidate/synchronize result pages before CPU reads.
        self._io.acquire_results()
        rows=tuple(row for g in range(self._layout.groups)
                   for row in self._layout.decode_result(
                       self._io.read_page(self._layout.result_slot(g)),*token,g))
        if self._status()!=READY|RESULT or self._read_token()!=token or self._status()!=READY|RESULT:
            raise SessionError("result changed during readback")
        if config:
            if any(count or spike or voltage not in (None,0) for count,spike,voltage in rows):
                raise SessionError("nonfresh admission result")
        else:
            if any(count!=old+int(spike) for (count,spike,_),old in zip(rows,prior_counts)):
                raise SessionError("count/spike continuity")
            # Boundary roles cannot spike without any input in this profile.
            boundary=rows[self._net.hidden:] if tick==0 else rows[:self._net.hidden] if tick==25 else ()
            if any(spike or voltage not in (None,0) for _,spike,voltage in boundary):
                raise SessionError("boundary result")
        g=self._layout.groups
        reads=len(pages)+g
        delta=(reads,g,fmt.PAGE*(reads+g))
        expected=tuple((x+y)&MASK for x,y in zip(self._totals,delta))
        if self._counters()!=expected:
            raise SessionError("transfer counter mismatch")
        self._totals=expected
        self._token=token
        return rows,delta

    def run(self,pixels: bytes,*,capture: bool=False) -> FrameResult:
        if not self._lock.acquire(blocking=False):
            raise SessionError("concurrent runtime invocation")
        try:
            if self._failed:
                raise SessionError("terminal session")
            if type(capture) is not bool:
                raise ValueError("capture mode")
            events=a.schedule(pixels)  # exact quota/phase encoder, 25 + drain
            frame=self._frame+1
            fmt.uint(frame,1,MASK)
            records=self._net.records
            pages=[]
            for g in range(self._layout.groups):
                group=records[g*self._layout.lanes:g*self._layout.lanes+self._layout.rows(g)]
                for f in range((len(group)+6)//7):
                    pages.append((self._layout.config_slot(g,f),
                        self._layout.config_page(GENERATION,frame,g,f,group[7*f:7*f+7])))
            try:
                rows,delta=self._exchange(frame,0,pages,(),config=True)
                traffic=list(delta)
                previous=()
                trace=[]
                for t,active in enumerate(events):
                    currents=a.gather_dense(self._net.input_weights,active)+a.gather_dense(self._net.output_weights,previous)
                    pages=[(self._layout.current_slot(g),self._layout.current_page(
                        GENERATION,frame,t,g,currents[g*self._layout.lanes:g*self._layout.lanes+self._layout.rows(g)]))
                        for g in range(self._layout.groups)]
                    rows,delta=self._exchange(frame,t,pages,tuple(r[0] for r in rows),config=False)
                    traffic=[x+y for x,y in zip(traffic,delta)]
                    if capture:
                        trace.append(Observation(t,active,previous,currents,rows))
                    # Device-produced result is the ONLY source of routed spikes.
                    previous=tuple(i for i,r in enumerate(rows[:self._net.hidden]) if r[1])
                counts=tuple(r[0] for r in rows[self._net.hidden:])
                self._frame=frame
                return FrameResult(frame,counts,max(range(10),key=counts.__getitem__),
                                   tuple(trace),27,*traffic)
            except BaseException:
                self._poison()
                raise
        finally:
            self._lock.release()
