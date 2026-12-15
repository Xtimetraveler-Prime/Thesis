# M08.5.4 — trace-off component timing source candidate (2026-12-11)

## Motivation and scope

The accepted [packed-live physical ablation](M08_5_4_TRACK_A_PACKED_LIVE_PHYSICAL_ACCEPTANCE_2026_12_11.md) reduced device-reported traffic by 54.99% but not appreciably whole-image latency. Use the resource-efficient accepted [trace-off reference](M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md). No change to accepted source, neural semantics, PL, secure firmware, model, input population or physical receipt. New source-only overlay, not native or board authority.

The actual scheduled owner calls na_run once per frame, then app_live and app_capture. na_run runs one config and 26 tick exchanges. Each exchange checks idle, stages pages, publishes, writes stage and launch, polls, acquires, decodes, and verifies token and counters. app_live uses a secure APP_LIVE SMC at publish, two writes and acquire, plus final frame check: 109 per frame. Local owner/deadline checks surround operations. TF-A's APP_LIVE implementation is unchanged: its entire call/return is measured from Linux, not internal firmware time. No fewer checks, extra hardware reads or inferred PL cycles.

## Implementation and wire contract

[scripts/m08_application_track_a_profile.py](../scripts/m08_application_track_a_profile.py) derives only a distinct runtime and scheduled owner from exact pinned base blobs and the original trace-off generator. [Portable accountant](../kernel/m08_application_profile.h) uses bounded exclusive nested scopes, one static serialized instance, a sticky invalid-clock/stack flag and no allocation. Outside a frame scopes are inert. The original outer raw monotonic service interval still brackets deadline setup through compact result commit. Clock regressions, unclosed scopes, incomplete coverage and unexpected fixed operation counts cause terminal capture refusal; original failure/quarantine path remains. No timing record published on partial population. Inter-frame yield remains outside service.

Exclusive categories in wire order: residual (local checks, page construction, orchestration, final readout/commit and otherwise unclassified time), pixel encoding, host weighted accumulation/prior-spike routing, secure SMC round trip, page copies and DMA barriers (no new cache sync), actual readl/writel spans, host polling/wait excluding nested MMIO, result decode. Polling includes status checks and host work, not PL-only latency. MMIO includes all command/control/status reads/writes; do not interpret it as DDR or PL cycles. No additive parent/child double counting. Clock sampling and bookkeeping perturb the measurement and can appear in any bucket.

Record 212 bytes/frame, first 84 unchanged (17 u32 compact values, two u64 start/end ns), then 8 u64 exclusive ns, 8 u32 entry counts, u64 clock sample count, u64 min/max/sum of 128 adjacent raw-clock pairs calibrated before frames. All little-endian. Timestamp/profile serialization outside timed interval; calibration is an adjacent-clock gap estimate only, not total overhead and never subtracted. Compare whole observed instrumented service against accepted uninstrumented control descriptively; no paired repeatability claim. Capture grows to 217088 B, so later native/serial/observation envelope needs explicit review; existing accepted launchers must not consume it.

Expected per frame counts: residual 0, encoding 26, accumulation 26, SMC 109, transfer 383 (167 stage copies +162 result copies +54 barriers), MMIO at least 54 writes/reads, polling 27, decode 162. Samples = 2 + 2*sum(entries); exclusive ns sum to end-start; equal inner timestamps legal, positive outer duration required. Independent reviewer checks frame order, calibration consistency, all population count/prediction and device-counter parity via existing frozen oracle; no golden output staged. Physical component timings and total profiler overhead NOT MEASURED.

## Verification

New focused tests compile the generated C runtime with strict warnings and a deterministic fake clock, exercise nested exclusivity, bad order/depth/clock and abort, reuse actual trace-off HPM RTL and independent oracle for two synthetic frames, test original terminal faults, source anchors and mutated capture accounting. Fake clock and synthetic capture are not measurements; Linux owner overlay is source-audited, not native compiled or executed yet. Existing mandatory no-board M08 workflow discovers test_m08*.py including the new test.

From v1, with Python 3, C compiler, Icarus/vvp and existing test dependencies:

    python3 -m unittest discover -s tests -p 'test_m08_application_track_a_profile.py' -v

Expected markers M08_PROFILE_EXCLUSIVE_ACCOUNTING_PASS and M08_PROFILE_TRACE_OFF_RTL_PARITY_PASS, unittest OK. Actual CI/owner results pending at publication; no vendor tools or board needed. Optional distinct source-only generation from the existing extracted accepted full1024 trace-on workload:

    python3 scripts/m08_application_track_a_profile.py --workload "$WORKLOAD" --out "$HOME/Thesis_Evidence/M08/m08_application_track_a_profile_source_$(date -u +%Y%m%dT%H%M%SZ)"

WORKLOAD must identify the original validated directory containing m08_application_workload.h and workload.json; expected M08_TRACK_A_PROFILE_SOURCE_PREPARED_ONLY. No new inputs or hardware run needed. Stop on refusal or failing source test; preserve original files.

Next: verify source and actual CI, review exact kernel overlay, larger capture/serial envelope and independently bound native package. Reuse accepted trace-off PL only under its exact identity, not a reroute just to resume. No automatic physical release, repeat accepted run or warm retry.

### Actual initial verification

Functional commit `780b8bf701ecf23e018ad781e6484d62ba2db8ec`. Exact portable header Git blob `04672763f73e38c3056ca26be6014796570c4cab` was independently copied to the assistant sandbox, blob hash verified, compiled with `cc -std=c11 -Wall -Wextra -Werror -pedantic -O2` and the extracted deterministic accounting routine returned `standalone_accounting_rc=0`. This is a limited real C accounting check, not a full repository or RTL run. Sandbox has no checkout/network resolution or Icarus; exact revision GitHub source syntax step passed and [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48807459928/job/150061579934) / [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48807471681/job/150061624410) full suite pending at handoff. No actual owner/native/physical result.

### Exact-functional CI result (same day)

Both exact revision `780b8bf701ecf23e018ad781e6484d62ba2db8ec` real RTL workflows completed SUCCESS. Actual [push job log](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48807459928/job/150061579934) and [PR job log](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48807471681/job/150061624410) independently inspected: each ran 1066 tests, 1065 passed and one inherited skip; all five new ProfileTests passed, both new markers observed; real generated C trace-off HPM RTL parity for two synthetic frames (52 ticks, 2184 updates, 251392 simulated AXI bytes, 800 routed hidden spikes), 18 terminal cases. Capture coverage and fault test uses synthetic records; no trained physical timing or native Linux claim. At inspection 16/18 workflow runs succeeded, remaining push/PR M08 read-only workflows in progress. Owner-local verification not supplied. Later checkpoint-only changes do not change the tested implementation; check actual current-head CI separately.
