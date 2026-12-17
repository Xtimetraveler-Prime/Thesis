# M08.6.3C.3 — portable NBC1 host and NBO1 provider source

2026-12-15 | parent `8f17dd88e3e03e172d26612dfc2a7882fd01609e`. Parallel source preparation; C.2 real HPM CI and owner test pending. New [runtime](../kernel/m08_option_b_runtime.h) uses exact quota/phase encoder, explicit staged frame, 25 padded rows, trace optional, final count/argmax and dropped bitmap validation, cumulative read transaction/byte deltas, deadline/local guard before and after every MMIO, full LIVE at frame/row/launch/result boundaries and each traced tick. The trace capture is private and cleared on failure; no retry or publication authority. No golden outputs or hidden events as inputs. Validates trace record arithmetic/invariants but not a replacement for frozen independent oracle. Results not authenticated until owner lifecycle and package checks. Distinguish all96 exchanges **per existing LIVE sequence** from number of LIVE invocations; this runtime deliberately keeps full health checks at defined boundaries, not per each 700 data word. Local MMIO and lifetime race review remains necessary. Full service must count encoding, MMIO, provider checks and capture; no actual timing claim. No live driver registration.

[Provider](../firmware/tfa2025_2/m08_option_b_provider.h) derives from unchanged NPS1 provider with distinct candidate FID0xc2002002, NBO1 magic/profile/ARM, fixed lanes16 and whole-reservation window. All existing health reads, lifetime/owner checks, barriers, one-shot claim/ARM, terminal failure and publication monotonicity preserved. No registration, actual secure MMIO callback, PMU platform, boot attestation or allocation authority. Existing NPS1 provider and firmware unchanged; new FID still requires explicit native registration review. [C tests](../tests/m08_option_b_provider_test.c) preserve former positive/negative provider cases and add old ABI magic/profile rejection; [host fixture](../tests/m08_option_b_runtime_test.c) checks both geometries, exact padded event words, trace checks, faults and terminal refusal. [Python harness](../tests/test_m08_option_b_host_provider.py) compiles actual C and checks exact health-function identity after symbol renaming. Synthetic callbacks are not proof of actual PMU exchanges. Existing literature provenance and application contract; no new external algorithm.

## Combined verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_protected_frame.py' -v &&
python3 -m unittest discover -s tests -p 'test_m08_option_b_host_provider.py' -v
```

Expected one HPM method / three actual RTL configurations, two host/provider methods, C markers M08_OPTION_B_PROVIDER_PASS layouts=3 negatives=... and M08_OPTION_B_HOST_RUNTIME_PASS geometries=2 negatives=4. All pending; no skip of real RTL. No earlier replay, native, board, TEST or physical authorization. Next source-only exact weight/pool package and static owner/TF-A/PMU binding (preserve 96 checks), native route and independent acceptance. Retain thirteen consumed guards.

## Owner verification

Owner C.2/C.3 local PASS: A1092 records, B trace-off, provider58 negatives, host4 negatives. CI pending at inspection. See [C.4](M08_6_3C4_NATIVE_INPUTS_2026_12_15.md).
