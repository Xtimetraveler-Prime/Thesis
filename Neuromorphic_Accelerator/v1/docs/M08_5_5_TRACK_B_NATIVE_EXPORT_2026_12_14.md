# M08.5.5 — scaled trace1 route result and exact checkpoint export

2026-12-14 | Functional revision `b3e90036990e9421a759ded98e2e5bdd7fcba96e` | PR #95. Offline only.

Owner reported M08_TRACK_B_NATIVE_ROUTE_REVIEW_ONLY, 1000 hidden/10 readout, 8 lanes, trace on, 97536 B logical window. Vivado 2025.2 fully routed: 29819 logical nets, 17829 routable and fully routed, zero routing errors, zero default DRC checks, 10 ns PL0, global and register setup +0.373 ns and hold +0.016 ns. Reported route archive `~/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf/original_application_track_b_native_route.tar.gz` SHA256 `e552691c3fb5b07eeed424b860b840e78226b7f8f5e052d8f9a529b3627db38d`. DCP `project/nps1_application_route.runs/impl_1/nps1_application_route_wrapper_routed.dcp`, 10308473 B, SHA256 `6c1c50767e98d083298a021f0eac965e14b6756be98ab0f18a09d810fdd3ed68`. Original bytes and owner revision not independently read; expected published build revision `9650cc2116b6c306aa9f04ca8d893118daa8f7ae`. Pasted excerpt lacks utilization table, full timing summary, methodology/CDC detail. Not yet native or physical acceptance. Prior [real CI job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49341838949/job/151838979038) 1181 tests, 1179 passed/2 skips, all 18 workflows passed at exact `9650cc2116b6c306aa9f04ca8d893118daa8f7ae`. Preserve route, DCP and successful Linux, no reroute.

New [export gate](../scripts/m08_application_track_b_native_export.py) verifies exact original route archive, safe complete ledger, original and current committed inputs, nested Linux receipt, derived trace1 RTL/Tcl and DCP identity. It requires complete timing summary with reported WNS/WHS, zero failing setup/hold/pulse endpoints, zero DRC and methodology checks, exact route counts and required reports. Copies the original verified project and checks copied sources, HWH, PS init, constraints and DCP. [Export Tcl](../scripts/m08_application_track_b_native_export.tcl) derives from prior reviewed export procedure with exact scaled counts/slack and marker; reopens copied routed run, rechecks route/DRC/methodology/clock/timing/fan ground, generates bit and XSA offline, no implementation launch or board access. XSA must embed exact bit and original HWH; verify original project remains unchanged. Archive records full original reports, rechecks, bit/XSA identities; CDC and PS/protection remain subsequent review. No native firmware or physical release. Strict report format may refuse a legitimate report, in which case preserve and review existing archive rather than reroute. Three new tests exercise report mutations, wrong archive refusal and exact export Tcl delta; current CI and actual export pending.

## Owner-local commands

KV260 off; use existing Vivado 2025.2 environment. Preserve all prior originals.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_native_export.py' -v
```

Expected three tests PASS. Stop on failure. Then:
```bash
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK"
command -v vivado
vivado -version
EXPORT_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_native_export_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_native_export.py --route-dir "$ROUTE_B" --linux-archive "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$EXPORT_B"
cat "$EXPORT_B/receipt/result.json"
sha256sum "$EXPORT_B/original_application_track_b_native_export.tar.gz"
```

Expected M08_TRACK_B_OFFLINE_EXPORT_REVIEW_ONLY, reroute false and authorization false. Share result, route_review.json, utilization table (not giant path listing), archive SHA; if failed share result and first relevant log/report, preserve original project and any outputs, no reroute/rebuild/re-export automatically. Subsequent exact compatible PS init, FSBL/PMU and 96-exchange retained lifetime binding and scaled package preflight before physical gate. No merge, frozen twin or TEST changes.
