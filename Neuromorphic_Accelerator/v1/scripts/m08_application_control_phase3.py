"""Phase 3A: source inventory and hypothetical ordered fault-cut study, NO board.

No current hardware supplies the complete atomic cut assumed by this model.
It is not a provider, runtime token, MMIO path, or authorization to omit checks.
"""
from dataclasses import dataclass
import json
from pathlib import Path

import m08_application_control_phase2c as prior

ROOT = Path(__file__).resolve().parents[1]
PINS = {**prior.PINS,
    "scripts/m08_application_control_phase2c.py": "4fd354de3e8db03443d4a5fc9bbba5424465b405",
    "firmware/tfa2025_2/m08_application_custom_svc.c": "13ea214d9f9bed82d737234bc078cf4f41201d57",
}
PRODUCERS = frozenset(("pmu", "ps", "pl", "owner"))
OPERATIONS = ("owner", "mmio", "dma", "publish", "result")
MAX = 0xffffffff


def inventory():
    """Enumerate the exact 43 PMU predicates and 48 provider actions.

    Visibility means a source observation, not proven physical fault coverage.
    Writer entries are candidates requiring exclusion/ordering proof.
    """
    rows = []
    for field in prior.PMU:
        name = field.name
        domain = "pmu"
        if name.startswith("ams_"):
            writer, reset = "AMS configuration/error-policy writers", "AMS/PS reset"
        elif name.startswith("ggs") or name.startswith("ocm_"):
            domain = "ps"
            writer, reset = "FSBL/PMU/EL3 and other permitted PS writers", "PS/OCM reset or reentry"
        else:
            writer, reset = "vendor PMU policy/config/task writers", "PMU reset/reentry"
        rows.append(dict(kind="pmu_predicate", name=name, source_domain=domain,
                         observation="PMU sampled readiness/final-record read",
                         pl_visibility="not established", candidate_writers=writer,
                         reset_scope_to_prove=reset, missing_proof=field.missing_proof,
                         retain=True))
    for action in prior.ACTIONS:
        name = action.name
        if name == "owner":
            domain, vis = "owner", "not established"
            writer, reset = "static Linux DMA owner and EL3 retained witness", "kernel/EL3 reset or reentry"
        elif name.endswith("_barrier"):
            domain, vis = "ps", "not substitutable"
            writer, reset = "EL3 dsbsy ordering action", "not a cached predicate"
        elif name.startswith(("startup_", "descriptor_")) or name == "status_publication":
            domain, vis = "pl", "local partial"
            writer, reset = "secure authority, generation and publication state; bound image identity", "retention/operational reset and clock continuity"
        else:
            domain, vis = "ps", "not established"
            writer, reset = "PS clock/route/CSU/XMPU/GGS writers and locks", "PS/AFI/clock/reset continuity"
        rows.append(dict(kind="live_action", name=name, source_domain=domain,
                         observation="EL3 owner/read/barrier/status action",
                         pl_visibility=vis, candidate_writers=writer,
                         reset_scope_to_prove=reset, missing_proof=action.missing_proof,
                         retain=True))
    return rows


def audit_sources(root=ROOT):
    prior.audit_sources(root)
    for name, digest in PINS.items():
        if prior.git_blob((root / name).read_bytes()) != digest:
            raise ValueError("Phase 3 source drift: " + name)
    rows = inventory()
    if len(rows) != 91 or len({(r["kind"],r["name"]) for r in rows}) != 91:
        raise ValueError("Phase 3 inventory geometry")
    return rows


@dataclass(frozen=True)
class CutSample:
    """Synthetic source-side retained fault counter + consumer observation.

    A trustworthy producer must increment before a loss can escape a cut.
    Both counters zero cannot prove a loss never occurred at an unobserved source.
    """
    epoch: int
    issued_faults: int
    observed_faults: int
    clock_ok: bool = True
    reset_ok: bool = True
    valid: bool = True


class OrderedCutStudy:
    """One-shot conditional model; no physical authority.

    The caller's atomic_cut assertion is an explicit unproved assumption.
    Missing producer, stale epoch, unobserved event, invalid cut, clock/reset
    loss, invalid operation, ordering or publication errors are terminal.
    """
    def __init__(self):
        self.attempted = False
        self.epoch = None
        self.sequence = 0
        self.published = False
        self.first_fault = None

    def fail(self, reason):
        if self.first_fault is None:
            self.first_fault = reason
        return False

    def _check_cut(self, samples, atomic_cut):
        if atomic_cut is not True:
            return self.fail("unproved atomic cut")
        if set(samples) != PRODUCERS:
            return self.fail("missing/unknown producer")
        for source in sorted(PRODUCERS):
            s = samples[source]
            if (not isinstance(s, CutSample) or type(s.epoch) is not int or s.epoch != self.epoch
                or type(s.issued_faults) is not int or type(s.observed_faults) is not int
                or not 0 <= s.observed_faults <= s.issued_faults <= MAX
                or s.valid is not True or s.clock_ok is not True or s.reset_ok is not True):
                return self.fail(source + ": invalid/reset/clock/epoch")
            if s.issued_faults != s.observed_faults:
                return self.fail(source + ": pending or lost fault event")
            if s.issued_faults:
                return self.fail(source + ": retained fault event")
        return True

    def qualify(self, epoch, readiness, samples, *, atomic_cut, owner, binding, cold):
        if self.attempted or self.first_fault is not None:
            return self.fail("requalification")
        self.attempted = True
        if (type(epoch) is not int or not 0 < epoch <= MAX
            or set(readiness) != prior.FIELDS or not all(v is True for v in readiness.values())
            or not all(v is True for v in (owner, binding, cold))):
            return self.fail("initial qualification")
        self.epoch = epoch
        return self._check_cut(samples, atomic_cut)

    def boundary(self, operation, epoch, sequence, samples, *, atomic_cut,
                 owner, bounds, token, deadline, protocol, publication):
        if self.first_fault is not None:
            return False
        if (self.epoch is None or type(epoch) is not int or epoch != self.epoch
            or type(sequence) is not int or not 0 < sequence <= MAX
            or sequence != self.sequence + 1 or operation not in OPERATIONS
            or not all(v is True for v in (owner, bounds, token, deadline, protocol, publication))):
            return self.fail("boundary")
        if not self._check_cut(samples, atomic_cut):
            return False
        if operation == "result" and not self.published:
            return self.fail("unpublished result")
        self.sequence = sequence
        if operation == "publish":
            self.published = True
        return True


def clean_samples(epoch=1):
    return {name: CutSample(epoch,0,0) for name in PRODUCERS}


def qualified():
    w = OrderedCutStudy()
    if not w.qualify(1,dict.fromkeys(prior.FIELDS,True),clean_samples(),
                     atomic_cut=True,owner=True,binding=True,cold=True):
        raise AssertionError("synthetic qualification")
    return w


def next_boundary(w, samples, operation="publish", **overrides):
    args = dict(atomic_cut=True,owner=True,bounds=True,token=True,deadline=True,
                protocol=True,publication=True)
    args.update(overrides)
    return w.boundary(operation,1,w.sequence+1,samples,**args)


def differential():
    """Each omitted logical slot x predicate, three conditional histories.

    Delayed/lost delivery is denied only if a trustworthy source counter
    actually advances. A never-observed transient is indistinguishable from
    the healthy history; this is the counterexample, not a passing protection.
    """
    result = dict(baseline_detects=0, ordered_delivered_denies=0,
                  ordered_pending_denies=0, invisible_transient_admits=0)
    fields = [r for r in inventory() if r["kind"] == "pmu_predicate"]
    for row in fields:
        source = row["source_domain"]
        for slot in prior.OMITTED:
            result["baseline_detects"] += int(slot in prior.BASELINE)
            for observed,key in ((1,"ordered_delivered_denies"),(0,"ordered_pending_denies")):
                samples = clean_samples()
                samples[source] = CutSample(1,1,observed)
                result[key] += int(not next_boundary(qualified(),samples))
            # No physical observer saw the transient. Neither endpoint can
            # distinguish this from the healthy cut. This must remain visible.
            result["invisible_transient_admits"] += int(next_boundary(qualified(),clean_samples()))
    return result


def report(root=ROOT):
    rows = audit_sources(root)
    return dict(status="M08_PHASE3A_STUDY_ONLY_KEEP_96",
                source_blob_pins=PINS, inventory=rows, pmu_predicates=43, live_actions=48,
                conditional_differential=differential(),
                accepted_exchanges_per_live=96, removed_observations_authorized=0,
                complete_producer_coverage_proved=False, atomic_cut_proved=False,
                native_or_physical_authorized=False)


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
