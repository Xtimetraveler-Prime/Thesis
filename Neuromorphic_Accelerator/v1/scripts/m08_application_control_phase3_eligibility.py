"""Phase 3D.2/E: disposition of lifetime exchange reductions; study only.

No deployed proof of equivalent replacement. A modeled fault at a logical
sample is not a measured physical fault rate or proof of continuous safety.
"""
import json
from pathlib import Path

import m08_application_control_phase3 as study

ROOT=study.ROOT
PINS={
    "firmware/tfa2025_2/m08_application_provider.h":"31ffa1faa8037644cd9ef171ad4727acb573170f",
    "firmware/boot/m085_test3_lifetime.h":"53b981430e56fe0a3f18542b3610770078e867d4",
    "rtl/m08/m08_phase3_local_interlock.v":"cb0ebff51323b976d7a880ab350b59cab355264d",
    "rtl/m08/m08_phase3_fault_bridge.v":"5f28475034a01336c78d4cc6739001bcd4ef45f0",
    "tests/m08_application_provider_test.c":"854e825db0e6f9d85c5042e3e9fde4b4823bf8e4",
    "scripts/m08_application_control_phase3_pmu_audit.py":"6a0208d49d921a06a8fae6bdc6345be4c506833c",
}
GAPS={
    "source_visibility":"No complete PMU/PS/owner producer coverage; unseen transient can recover.",
    "spontaneous_order":"CDC propagation window admits a request before retained fault is visible.",
    "clock_reset":"Source watchdog requires destination progress and common genuine cold reset.",
    "planned_writers":"Returned acknowledgement only gates modeled intent; actual writers not bound.",
    "inflight":"Abstract debt is not global AXI drain, allocation release or retroactive cancellation.",
    "physical_cdc":"Native implementation, clock/reset tree, metastability and placement not qualified.",
}


def slots():
    rows=[]
    for i,action in enumerate(study.prior.ACTIONS):
        for side,slot in (("before",2*i+1),("after",2*i+2)):
            rows.append(dict(slot=slot,action=action.name,side=side,
                retained=True,removed=False,unresolved=list(GAPS),
                counterexample="readiness invalid only at this logical sample, no delivered fault",
                actions_completed_at_failure=slot//2))
    if [r["slot"] for r in rows]!=list(study.prior.BASELINE):
        raise ValueError("lifetime slot mapping")
    return rows


def single_omission_matrix():
    # Test the observable decision difference for each logical predicate and
    # each single omission. The actual C experiment separately exercises the
    # aggregate ready callback, not every native register/predicate.
    baseline=missed=0
    for slot in study.prior.BASELINE:
        for field in study.prior.FIELDS:
            samples={s:True for s in study.prior.BASELINE}
            samples[slot]=False
            baseline+=int(not all(samples.values()))
            omitted=(samples[s] for s in study.prior.BASELINE if s!=slot)
            missed+=int(all(omitted))
    return dict(baseline_denies=baseline,single_omission_admits=missed)


def report(root=ROOT):
    study.audit_sources(root)
    for name,expected in PINS.items():
        if study.prior.git_blob((root/name).read_bytes())!=expected:
            raise ValueError("Phase 3 disposition source drift: "+name)
    return dict(status="M08_PHASE3E_KEEP_96_NO_EQUIVALENT_REDUCTION",
        source_blob_pins=PINS,logical_slots=slots(),logical_predicates=43,
        provider_actions=48,unresolved_proofs=GAPS,
        logical_single_omission=single_omission_matrix(),
        accepted_exchanges_per_live=96,removed_observations_authorized=0,
        actual_provider_modified=False,atomic_cut_proved=False,
        continuous_protection_proved=False,native_or_physical_authorized=False,
        recommended_next="M08.6.1 Option B; retain existing protection contract",
        phase3f_native_measurement_justified=False)


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
