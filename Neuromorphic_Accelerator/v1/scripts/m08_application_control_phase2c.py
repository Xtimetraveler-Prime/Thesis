"""Phase 2C offline proof-obligation model. No firmware generation or target I/O."""
import hashlib
import json
from pathlib import Path
from dataclasses import dataclass
import re

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "firmware/boot/m085_test3_lifetime.h": "53b981430e56fe0a3f18542b3610770078e867d4",
    "firmware/tfa2025_2/m08_application_provider.h": "31ffa1faa8037644cd9ef171ad4727acb573170f",
    "firmware/tfa2025_2/m085_ps_route_readback.h": "ab353faccd1abac1a38e330fe9d8e28aba604651",
    "scripts/m08_m085_test3_pmu_patch.py": "f187d73579872e7210b71d795af06dd17cbca209",
    "scripts/m08_m085_test3_pmu_repair.py": "b293b49975f5a6fc20cd8e261f90b5e940f041c1",
    "rtl/m08/m08_application_secure_authority.v": "f55655d71b9ea1266b2c750d33d1889b4ec9d0e9",
    "kernel/m08_application_static_owner.c": "ee32b5339fef6f18b3b292f148fa29e871639d99",
    "kernel/m08_application_native.h": "236e5c1d0bd40e57321c65600d62eacb705e7ef8",
}
BASELINE = tuple(range(1, 97))
STUDY = tuple(range(1, 96, 2)) + (96,)
OMITTED = tuple(x for x in BASELINE if x not in STUDY)


@dataclass(frozen=True)
class Observation:
    name: str
    classification: str
    missing_proof: str


def obs(name, kind, proof):
    return Observation(name, kind, proof)


# Individual logical predicates, not a count of bus reads or instructions.
# M085OvertempReady has one registration flag and three live AMS comparisons.
PMU = (
    obs("config_loaded", "initialization_candidate", "pm_config.c and all config writers/reset"),
    obs("em_ready", "initialization_candidate", "EM policy writers/reset; flag is not register lock"),
    obs("overtemp_registered", "initialization_candidate", "registration and reset lifetime"),
    obs("ams_disable", "dynamic", "AMS writers/reset and ordered fault coverage"),
    obs("ams_upper", "dynamic", "AMS writers/reset and ordered fault coverage"),
    obs("ams_lower", "dynamic", "AMS writers/reset and ordered fault coverage"),
    obs("common_ready", "initialization_candidate", "scheduler/error-action writers/reset"),
    obs("ggs5_completion", "conditional_static", "GGS5 writers/reset"),
    obs("ggs6_consumed", "conditional_static", "GGS6 writers/reset"),
) + tuple(obs("ocm_word_%02d" % i, "conditional_static",
              "OCM write exclusion and reset lifetime") for i in range(34))

# Exact ARMED LIVE action order in the pinned provider (48 actions).
# Two lifetime exchanges bracket each; this is not a proposed deletion of
# any register, owner, barrier, or status observation.
ROUTE = ("pmu_present", "uart1", "lpd_bus", "uart_tx", "uart_rx",
         "pl0", "afi_reset", "hpm0_width", "hp0_read_width", "hp0_write_width")
ACTIONS = (
    obs("owner", "dynamic", "local and secure owner/mapping/deadline continuity"),
) + tuple(obs("route_" + n, "dynamic" if n in ("pmu_present", "uart1", "lpd_bus", "pl0", "afi_reset")
              else "conditional_static",
              "actual PS writer/reset exclusion; clock/reset status remains live") for n in ROUTE) + (
    obs("ggs6", "conditional_static", "GGS6 writers/reset"),
    obs("csu_status", "dynamic", "CSU state and reset"),
    obs("xmpu_ctrl", "conditional_static", "lock retention/reset and writer exclusion"),
    obs("xmpu_poison", "conditional_static", "lock retention/reset and writer exclusion"),
    obs("xmpu_lock", "dynamic", "lock retention/reset"),
    obs("xmpu_isr", "dynamic", "fault latch/clear writers and ordering"),
) + tuple(obs("xmpu_region0_" + n, "conditional_static",
              "lock retention/reset and writer exclusion") for n in ("start", "end", "mid", "cfg")) + tuple(
    obs("xmpu_region%d_enable" % i, "conditional_static",
        "lock retention/reset and writer exclusion") for i in range(1, 16)) + (
    obs("pre_pl_barrier", "ordering", "retain actual barrier"),
    obs("startup_diag", "dynamic", "retention and operational reset/first-cause lifetime"),
    obs("startup_gate", "dynamic", "startup and reset continuity"),
) + tuple(obs("descriptor_" + n, "conditional_static",
              "unchanged PL image, reset and authority continuity") for n in
          ("magic", "version", "geometry", "window", "base_lo", "base_hi", "profile")) + (
    obs("post_pl_barrier", "ordering", "retain actual barrier"),
    obs("status_publication", "dynamic", "generation, fault, authority, publication monotonicity"),
)
FIELDS = frozenset(x.name for x in PMU)
BOUNDARIES = ("owner", "mmio", "dma", "publish", "result")


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def audit_sources(root=ROOT):
    """Exact source identity guard; not a vendor or native workspace audit."""
    for path, expected in PINS.items():
        if git_blob((root / path).read_bytes()) != expected:
            raise ValueError("Phase 2C source drift: " + path)
    route = (root / "firmware/tfa2025_2/m085_ps_route_readback.h").read_text()
    if len(re.findall(r"\{0x[0-9a-f]+U,0x[0-9a-f]+U,0x[0-9a-f]+U\}", route)) != len(ROUTE):
        raise ValueError("PS route observation count")
    if len(ACTIONS) != 48 or len(FIELDS) != 43 or len(OMITTED) != 47:
        raise ValueError("observation inventory geometry")


class StudyWitness:
    """One-shot *abstract* qualification, assuming a trusted ordered cut.

    No hardware source supplies that cut today. A queued/lost notification
    cannot retroactively prevent a previously completed access/publication.
    This object is not a deployable authorization token.
    """
    def __init__(self):
        self.attempted = False
        self.epoch = None
        self.first_fault = None
        self.pending = []
        self.sequence = 0
        self.published = False

    def invalidate(self, reason):
        if self.first_fault is None:
            self.first_fault = reason
        return False

    def qualify(self, epoch, readiness, *, owner, binding, cold):
        if self.attempted or self.first_fault is not None:
            return self.invalidate("requalification")
        self.attempted = True
        if (type(epoch) is not int or not 0 < epoch <= 0xffffffff or
                set(readiness) != FIELDS or not all(v is True for v in readiness.values()) or
                owner is not True or binding is not True or cold is not True):
            return self.invalidate("initial qualification")
        self.epoch = epoch
        return True

    def observe_loss(self, field, *, delivered):
        # Delivered loss is sticky even after physical recovery.
        # Pending is visible only under the hypothetical ordered-cut contract.
        if field not in FIELDS and field not in ("reset", "owner", "protocol", "route", "xmpu", "pl"):
            return self.invalidate("unknown event")
        if delivered is True:
            return self.invalidate(field)
        self.pending.append(field)
        return False

    def boundary(self, kind, epoch, sequence, *, ordered, owner, bounds,
                 token, deadline, protocol, publication):
        if self.first_fault is not None:
            return False
        if self.pending:
            return self.invalidate(self.pending[0])
        if (self.epoch is None or type(epoch) is not int or epoch != self.epoch or
                type(sequence) is not int or not 0 < sequence <= 0xffffffff or
                sequence != self.sequence + 1 or kind not in BOUNDARIES or
                not all(v is True for v in (ordered, owner, bounds, token, deadline,
                                             protocol, publication))):
            return self.invalidate("boundary")
        if kind == "result" and not self.published:
            return self.invalidate("unpublished result")
        self.sequence = sequence
        if kind == "publish":
            self.published = True
        return True


def transient_matrix():
    """Same logical slots as Phase 2A; no physical timing inference.

    At each omitted slot, a single bad predicate recovers before next sample.
    Exact baseline detects; unlatched study misses; ideal ordered witness
    rejects the next action. This only tests the conditional model.
    """
    good = dict.fromkeys(FIELDS, True)
    exact = missed = latched = 0
    for field in sorted(FIELDS):
        for slot in OMITTED:
            exact += int(slot in BASELINE)
            missed += int(slot not in STUDY)
            witness = StudyWitness()
            if not witness.qualify(1, good, owner=True, binding=True, cold=True):
                raise AssertionError("model initialization")
            witness.observe_loss(field, delivered=True)
            latched += int(not witness.boundary(
                "publish", 1, 1, ordered=True, owner=True, bounds=True,
                token=True, deadline=True, protocol=True, publication=True))
    return {"baseline_detects": exact, "unlatched_study_misses": missed,
            "ideal_sticky_denies": latched}


def report(root=ROOT):
    audit_sources(root)
    return {
        "status": "M08_PHASE2C_STUDY_ONLY_KEEP_96",
        "source_blob_pins": PINS,
        "pmu_predicates": [vars(x) for x in PMU],
        "live_actions": [vars(x) for x in ACTIONS],
        "omitted_logical_slots": list(OMITTED),
        "transient_matrix": transient_matrix(),
        "missing_native_evidence": [
            "exact accepted optimized PMU full source tree including pm_config.c",
            "actual GGS5/GGS6/OCM and AMS writers, reset domains and exclusion",
            "interrupt pending/read-failure/dispatch ordering and all external writer paths",
            "ordered invalidation before authorization, AXI access and result publication",
        ],
        "accepted_exchanges_per_live": 96,
        "study_exchanges_per_live": 49,
        "removed_observations_authorized": 0,
        "continuous_protection_proved": False,
        "native_or_physical_authorized": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
