# M08.6.4 — Track B timing-cone repair candidate

2026-12-16 America/Denver | PR #96, inspected parent `dc5393d58fb034908417ef71166ed798ae0352b8`. Source-only implementation; native and physical gates remain closed.

## Source and failure audit

The [original failed Track B route](M08_6_3C6_NATIVE_FAILURES_AND_KERNEL_MACRO_FIX_2026_12_15.md) records 100 MHz WNS -1.208 ns, WHS +0.016 ns, TNS -15602.125 ns, 49349 setup-failing endpoints; worst path PS8 RVALID through source-observer quiet, authority, permit and normal frame-control CSR read-data bit 0 (32 levels, 11.157 ns). Other failing endpoints include accumulator sum CE/R. Original DCP is owner-local, not available here; this is a source audit against the independently reviewed original record, not a fresh timing-path extraction. Track A accepted route/bit/population remain immutable.

Actual [observer](../rtl/m08/m08_option_b_read_observer.v) quiet includes raw presented traffic, stalls, sticky fault/poison and outstanding response count. It must remain immediate for cold zero-cut qualification. [Secure authority](../rtl/m08/m08_option_b_secure_authority.v) previously combined startup-only dirty-initial-cut logic with runtime authority. [HPM](../rtl/m08/m08_option_b_hpm_control.v) then ANDed generation==1 into engine permit; engine/frame/tick/accumulator propagate fault combinationally to admission, result and bank writes. The normal bridge must retain already launched AXI-Lite obligations; [AXI read](../rtl/m08/m08_option_b_axi_read.v) retains presented AR and accepted R debt. Do not register a delayed permission or drop an accepted response.

## Implemented candidate

- Secure authority now exports a separately factored **runtime_live**: retention and operational reset asserted, startup qualified, armed, no sticky authority/source/downstream fault and generation exactly 1. Algebraically identical to the previous authority_live AND generation==1 for binary inputs: dirty_initial_cut requires generation 0, unexpected_generation cannot be true at generation 1 with armed true, reset_loss requires operational reset low. All raw fault/reset inputs still gate runtime immediately; no new register or extra authority. HPM engine/CSR permit uses this signal. Cold qualification, first-fault context, ARM/revoke, secure status and normal-master bridge keep the original raw authority and quiet checks. This removes the explicit cold-cut cone from runtime permit, not from all control logic. Native synthesis may share logic; timing improvement is unmeasured.
- [Accumulator](../rtl/m08/m08_option_b_accumulator.v) retains the same group clear, lane masks, distinct-source checks, per-row handshakes and immediate unsafe gate. Narrow only Track B private sums from signed32 to signed18. At most 784 distinct signed8 external axons or 1000 prior-hidden axons per destination; every partial subset lies within [-100352,99568] or [-128000,127000], both inside [-131072,131071]. Groups/layers are disjoint and cleared each tick. Sign-extend back to the unchanged signed32 result interface; no saturation/truncation at the public interface. 64 groups x 16 lanes x 14 bits = 14336 fewer logical storage bits before synthesis optimizations (not measured FF saving). Track A retains 32-bit banks. No scheduling, bus, ABI, weight, state/reset, or numerical profile change.
- New targeted cases in the existing [accumulator bench](../rtl/m08/tb_m08_option_b_accumulator.sv) drive all-negative/all-positive destinations at maximum source cardinality in synthetic mode, retain independent destination-major oracle and backpressure, and reject a valid returned beat's bank write on the exact fault edge. Eleven fault cases. [Protected HPM bench](../rtl/m08/tb_m08_option_b_hpm_control.sv) compares runtime authority/permit cycle-by-cycle against original expression, tests dirty initial observation, immediate reset denial while AR presented, and a downstream-only bad RID while a genuine source burst is outstanding. Source legal beats must drain with no new AR, downstream poison stays nonquiet, no publication. Five protected cases each geometry; default deny retained. Existing real frame, burst, AXI, trained oracle replay and source regressions remain required. No delayed fault gating introduced.
- No native clock/constraint changes; no reset/enable speculation, no altered external ownership, no changed general signed24 reference or frozen v3. The HPM normal-master bridge retains raw authority path; other long paths may remain. Further staging/localization only if new native report justifies it.

## Verification actually performed / pending

Assistant scratch Python independently enumerated 4096 binary combinations of control predicates and generation representatives 0/1/2/0xffffffff, proving qualified Boolean expression equivalence for those combinations; independently checked every signed18 sign-extension value in both reachable closed intervals. This is mathematical/source reasoning, not actual RTL simulation or X-propagation proof. The sandbox lacks Icarus/vvp, Vivado, checkout and network DNS; GitHub connector reads/writes available. Parent exact PR workflow list returned 9/9 success (push checks separate); actual parent job logs not reopened. New changed-revision GitHub Actions/real RTL, owner-local and trained parity pending at preparation; no route result or bitstream. Both existing M08 workflows install real Icarus and discover these tests automatically. Do not mistake the synthetic HPM bench for a PS/DDR hardware result.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
```

Expected new real markers: accumulator hidden=32/1000 trained=0 sums=168/4040 fault_cases=11; protected frame hidden=32 trace=1 records=1092 cases=5 and hidden=1000 trace=0 records=0 cases=5; default deny; existing real AXI frame markers (fault_cases=8). No focused RTL skips. Check exact new HEAD CI before native route. If tests fail stop, preserve output. Do not overwrite accepted earlier AXI replay; shared functional RTL changed so a fresh ordinal0 comparison against the same frozen input is justified, not a repeated physical run.

```bash
# Use existing admitted NWB1 directory and frozen TRAIN-derived pool; do not regenerate.
: "${OUT:?set OUT to the existing Option B weight-admission evidence directory}"
: "${PIXELS:?set PIXELS to the original frozen 1024-image pixel pool}"
test -d "$OUT/nwb1" && test -f "$PIXELS"
set -o pipefail
BASE="$HOME/Thesis_Evidence/M08"
REPLAY=$(mktemp -d "$BASE/m08_option_b_track_b_timing_replay_XXXXXXXX")
python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$REPLAY/axi_track_b_timing_repair.json"
sha256sum "$REPLAY/axi_track_b_timing_repair.json"
```

Expected status M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96, both geometries exact traces/counts/prediction, traced/untraced traffic equal to earlier accepted replay (A 2625 beats/1413 bursts/42000 bytes, B 77845/6559/1245520), empty frame zero traffic; no cycle improvement assumed. Keep new JSON separately and stop on any mismatch.

```bash
# Only after real RTL, trained replay and exact-head CI pass.
# Existing Vivado 2025.2 environment; do not reroute Track A.
which vivado
vivado -version | head -n 4
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B=$(mktemp -d "$BASE/m08_option_b_native_route_b_XXXXXXXX")
python3 scripts/m08_option_b_native_route.py --hidden 1000 --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
grep -E 'LUTLP-1|Critical Warning' "$ROUTE_B/receipt/route_drc.rpt" || true
sha256sum "$ROUTE_B/original_option_b_native_route.tar.gz"
```

The native runner only observes route (M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY); this marker alone is NOT acceptance. Send original archive even if failure. Independently inspect exact source/ledger, 100MHz setup/hold >=0, TNS/THS zero, no loop/critical DRC, reviewed clock/endpoints and any warnings. Keep the failed original MEOXgge3 and the accepted compact route; no bit/XSA, Linux rebuild, physical launch or release in this increment. All fifteen consumed guards and original accepted evidence retained; all96 exchanges/LIVE; no merge, TEST access, retrain, flash or warm rearm. M08.6.4 remains active, M08.7 pending.
