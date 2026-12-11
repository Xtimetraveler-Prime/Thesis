"""Offline, two-cut AXI4 drain/lifetime reference model, NOT a release API.

One fixed 16-beat, ID-zero burst per direction per observed cut. No AXI
conversion, CDC, PS queues or actual isolation are implemented. A sample
represents a clock edge; None means VALID=0, ready names mean READY=1.
Payload tuples must be stable through backpressure. Never use this model
or its hypothetical release result to free actual DMA memory.
"""
from dataclasses import dataclass, field

CHANNELS = ("aw", "w", "b", "ar", "r")
BEATS = 16


@dataclass(frozen=True)
class Frame:
    aw: tuple | None = None  # (id, address, beats)
    w: tuple | None = None   # (data, strb, last)
    b: tuple | None = None   # (id, resp)
    ar: tuple | None = None  # (id, address, beats)
    r: tuple | None = None   # (id, data, resp, last)
    ready: frozenset = frozenset()

    def valid(self, ch):
        return getattr(self, ch) is not None

    def fire(self, ch):
        return self.valid(ch) and ch in self.ready

    @property
    def active(self):
        return any(self.valid(ch) for ch in CHANNELS)


@dataclass
class Cut:
    aw_open: bool = False
    w_beats: int = 0
    r_remaining: int = 0
    stalled: dict = field(default_factory=dict)
    accepted: dict = field(default_factory=lambda: {ch: 0 for ch in CHANNELS})
    faults: set = field(default_factory=set)

    @property
    def empty(self):
        return not (self.aw_open or self.w_beats or self.r_remaining
                    or self.stalled)

    def sample(self, f, *, stop_source=False):
        # A response must follow its prerequisites, not arrive on the
        # same edge that accepts the final prerequisite.
        write_complete = self.aw_open and self.w_beats == BEATS
        read_open = self.r_remaining > 0
        old_stalls = self.stalled.copy()
        for ch, payload in old_stalls.items():
            if getattr(f, ch) != payload:
                self.faults.add("withdrawn_or_changed_" + ch)
        for ch in CHANNELS:
            if f.fire(ch):
                self.accepted[ch] += 1
        if stop_source:
            if f.valid("aw") and "aw" not in old_stalls and not self.w_beats:
                self.faults.add("new_aw_after_stop")
            if f.valid("ar") and "ar" not in old_stalls:
                self.faults.add("new_ar_after_stop")
            if (f.valid("w") and "w" not in old_stalls and
                    not self.aw_open and not self.w_beats and
                    "aw" not in old_stalls):
                self.faults.add("new_w_after_stop")
        for ch in ("aw", "ar"):
            if f.valid(ch):
                ident, addr, beats = getattr(f, ch)
                if ident != 0 or beats != BEATS or not 0 <= addr < (1 << 49) or addr % 256:
                    self.faults.add("bad_" + ch)
        if f.valid("b") and not write_complete:
            self.faults.add("early_or_orphan_b")
        if f.valid("r") and not read_open:
            self.faults.add("early_or_orphan_r")
        if f.fire("aw"):
            if self.aw_open:
                self.faults.add("second_aw")
            self.aw_open = True
        if f.fire("w"):
            _, strobe, last = f.w
            if self.w_beats >= BEATS or strobe != 0xffff or bool(last) != (self.w_beats == BEATS-1):
                self.faults.add("bad_w")
            self.w_beats += 1
        if f.fire("b"):
            ident, resp = f.b
            if ident != 0 or resp != 0:
                self.faults.add("bad_b")
            if write_complete and ident == 0:
                self.aw_open = False
                self.w_beats = 0
        if f.fire("ar"):
            if read_open:
                self.faults.add("second_ar")
            else:
                self.r_remaining = BEATS
        if f.fire("r"):
            ident, _, resp, last = f.r
            if ident != 0 or resp != 0 or bool(last) != (self.r_remaining == 1):
                self.faults.add("bad_r")
            if read_open and ident == 0:
                self.r_remaining -= 1
        self.stalled = {ch: getattr(f, ch) for ch in CHANNELS
                        if f.valid(ch) and not f.fire(ch)}


class DrainSession:
    """Single allocation lifecycle; no rearm, reset-clear or recovery bypass.

    The hypothetical ACK carries the unique allocation generation. The
    actual v1.1 CSR has only a Boolean ACK, so this is a proposed stronger
    external contract, not an implementation of the current hardware ABI.
    """
    def __init__(self, generation):
        if type(generation) is not int or not 0 < generation < (1 << 32):
            raise ValueError("invalid generation")
        self.generation = generation
        self.source = Cut()
        self.downstream = Cut()
        self.ever_shared = False
        self.stopped = False
        self.low_seen = False
        self.proven = False
        self.faults = set()

    def publish(self):
        # Before the first descriptor can be visible, NOT after GRANT succeeds.
        if self.ever_shared or self.stopped or self.faults:
            raise ValueError("not a fresh allocation")
        self.ever_shared = True

    @property
    def hypothetical_release_eligible(self):
        return not self.faults and not self.source.faults and not self.downstream.faults and (
            not self.ever_shared or self.proven)

    def step(self, source=Frame(), downstream=Frame(), *, stop=False,
             revoke=False, reset=False, timeout=False, admission_closed=False,
             source_idle=False, isolated=False, hidden_empty=False, ack=None):
        was_stopped = self.stopped
        self.stopped |= stop or revoke or reset or timeout
        if revoke or timeout or (reset and self.ever_shared):
            self.faults.add("uncertain_lifetime")
        if not self.ever_shared and (source.active or downstream.active):
            self.faults.add("unpublished_traffic")
        # Never reset the obligation ledger on accelerator reset.
        self.source.sample(source, stop_source=self.stopped)
        self.downstream.sample(downstream)
        if isolated and (source.active or downstream.active):
            self.faults.add("traffic_during_isolation")
        if self.source.faults or self.downstream.faults:
            self.faults.add("protocol_fault")
        # Equal counts are only a necessary fixed-shape cross-cut check.
        # hidden_empty and isolated are EXTERNAL assumptions, not inferred.
        ready = (self.stopped and admission_closed and source_idle and isolated
                 and hidden_empty and self.source.empty and self.downstream.empty
                 and self.source.accepted == self.downstream.accepted
                 and not source.active and not downstream.active)
        if self.proven and (not ready or ack != self.generation):
            self.faults.add("proof_lost")
        if was_stopped and self.ever_shared:
            if ack is None:
                self.low_seen = True
            elif self.low_seen:
                if ack != self.generation or not ready or self.faults:
                    self.faults.add("invalid_drain_ack")
                else:
                    self.proven = True
