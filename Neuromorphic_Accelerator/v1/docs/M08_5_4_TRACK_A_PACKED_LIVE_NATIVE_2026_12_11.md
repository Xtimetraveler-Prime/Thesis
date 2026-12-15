# M08.5.4 — packed-live native route/kernel candidate (2026-12-11)

## Observed source acceptance

Exact revision 727b93c98910da7a618b3ddacb82d49cefc7f9f1, 18/18 CI successful; [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48793617544/job/150012861862), [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48793628707/job/150012901657). Each 1040 PASS + one inherited skip; all five focused packed-live methods passed, actual M08_TRACK_A_PACKED_LIVE_C_RTL_PASS frames=2 bytes_per_frame=56576 observed. Actual C + real native-top RTL two-frame parity (all 42 rows/26 ticks), 194 AR and 27 AW per frame independently BFM-counted, all fault cases PASS. Separate owner-local transcript not supplied. This verifies simulated transactions, not physical latency/DDR bandwidth.

## Distinct native increment

[Runner](../scripts/m08_application_track_a_packed_live_native.py) pins accepted trace-off physical original and its consumed guard, trace-on consumed guard, and both accepted trace-off native originals. Replays ledger/source identity and candidate checks. Route changes only bulk transport/control relative to trace-off snapshot (top trace=0 retained); route Tcl changes report profile only. Existing direct PS topology, reset/clock/fan and active hierarchy guards retained. No bitstream/XSA produced at route stage. Linux changes only effective m08_application_native.h; exact same trace-off header, scheduled owner, config, vendor checkout, disabled DT, BL33, initramfs. Captures full ELF/readelf/objdump evidence, timing/yield relocation verification and exact Image reconstruction. If runtime footprint changes, record safe extents and defer transport/firmware admission to independent review, do not force old extent. New profile-aware physical capture reviewer tests actual packed counters and fixes trace metadata for this distinct profile; older accepted reviewer/evidence untouched. Four new synthetic tests, no new vendor build observed.

Decision: keep the 84-byte record, outer per-image service timing boundary and secure lifetime checks unchanged for this matched transport-only experiment; separate timing attribution after packed physical control, not silently add instrumentation overhead to this comparison. Later new BL31 binding must cover exact new bit and Image. Reuse FSBL/PMU only after new PS/HWH compatibility review. No physical authorization until separately reviewed native package and dedicated one-shot launcher.

## Owner commands

Board off, after new exact-HEAD CI and focused source tests:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live*.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
ROUTE="$(mktemp -d "$BASE/m08_application_track_a_packed_live_route_XXXXXXXX")"
python3 scripts/m08_application_track_a_packed_live_native.py route --out "$ROUTE"
(cd "$ROUTE/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$ROUTE/original_track_a_packed_live_route.tar.gz"
cat "$ROUTE/receipt/result.json"
echo "$ROUTE"
command -v aarch64-linux-gnu-gcc
LINUX="$(mktemp -d "$BASE/m08_application_track_a_packed_live_linux_XXXXXXXX")"
python3 scripts/m08_application_track_a_packed_live_native.py linux --out "$LINUX"
(cd "$LINUX/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$LINUX/original_track_a_packed_live_linux.tar.gz"
cat "$LINUX/receipt/result.json"
echo "$LINUX"
```

Expected nine focused tests, M08_TRACK_A_PACKED_LIVE_ROUTE_REVIEW_ONLY and M08_TRACK_A_PACKED_LIVE_LINUX_REVIEW_ONLY. Preserve original route workspace/DCP and both original archives even on failure. Upload both; next independent timing/DRC/utilization/kernel numerical-array and source review, exact checkpoint bit/XSA export without reroute, binding and BL31-only package, separate physical launcher. No rerun of accepted controls. M08.5.4 remains active.
