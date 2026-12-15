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

## Follow-up — verified local preflight, missing Vivado environment

Owner first export attempt at published HEAD expected `35dc80c749478b1b42f6257ff69283c20a554fce` reported INCOMPLETE solely with "source Vivado 2025.2 settings". Original `~/Thesis_Evidence/M08/m08_track_b_native_export_trace_on_3cV3jP2Z/original_application_track_b_native_export.tar.gz`, reported SHA256 `b30ba98680b78e6ed7ec235ee2091921199496362c818bfee985921069b0e0e0`; retain unchanged. Owner result records exact original route/Linux/DCP pins above, copied XPR SHA `0a693e80180ec97dc6a0abacc256872c2a7f2c8c2a3b52b51513f0ce44cb5d45`; this code path reached shutil.which("vivado") only after successful full original archive, committed source, nested Linux, report, DCP and copied project checks. The reported route_review.json establishes setup +0.373 ns, hold +0.016 ns, pulse width +3.5 ns, 17829 routed nets, DRC and methodology both zero; utilization SHA `c9519a4895cb18bf6a3bf67fb099c96ab18d4d0ac3adc1e5fcc55f51455a5ad4`, CDC report SHA `db344bc911c673ee95ff541abc8204c7bb770e2c32ac69095aa411ae79c4af03`. These are owner-reported local byte-level gate results, not independent assistant access. Actual utilization rows not supplied, CDC/PS/protection review still outstanding. No Vivado invocation, export or board access; no reroute. No functional change needed. Exact previous HEAD CI 18/18 successful; [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49347124003/job/151857957253) 1184 tests, 1182 passed/2 skips including all three export tests.

### Recovery

Use the existing installed Vivado 2025.2 settings script in the SAME shell as the export; if the path is unknown, locate it with `find /opt /tools /usr/local "$HOME" -maxdepth 7 -name settings64.sh 2>/dev/null | grep -i vivado | grep '2025[.]2'`. Select the actual local Vivado settings64.sh and source it, then confirm `command -v vivado` and `vivado -version` before creating another fresh export directory. Do not install a new toolchain or use another Vivado version. Reuse the exact original Linux and route paths from above; rerun only the offline export launcher with a fresh mktemp output, preserving the first failed export directory. No route, Linux build, or source staging repeat. For hierarchical utilization use `sed -n '1,35p' "$ROUTE_B/receipt/route_utilization.rpt"` rather than flat CLB LUTs labels; share the top-level row plus relevant hierarchy. On success record exact bit/XSA archive SHA and export checks; then review PS/CDC and compatible firmware. No physical release.
