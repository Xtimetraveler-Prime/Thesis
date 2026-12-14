# M08.5.5 — exact trace-one Track B Linux receipt and offline native route

2026-12-14 | Functional revision `f52cca200e1e4e3619833003f9b35b08a2b7d92b` | PR #95. No physical or bitstream release.

## Owner native Linux build outcome

Owner reported successful corrected disabled Linux build, original `~/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK/original_application_track_b_linux_build.tar.gz`, SHA256 `782faa0fd456e168523682f3ac95f9999dadf315adf6f655ad448bc3fda2f85e`. The pasted output shows M08_TRACK_B_DISABLED_LINUX_BUILD_ONLY_PASS, true linux_built and route_prepared, all authorization flags false. Config correction exact observed package revision only; accepted config SHA `723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595`, resolved `05b88afaf7acb772b533967d354da16bf932981539b98bcf7ff1c56198dd2032`, compiler log `d6353e998f2f650b5ba63d276aedb59aa8ddf2972cf583d2f0cdc48fe6029c2c`. No binary-equivalence claim. Trace1 header `06965a63e458fe8148d4e4e6ddd75365d22a1d7f5ccbb133873a5cdd65ea8495`, first pixel frame `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3`. All six compiled symbols match the geometry plan, including capture 315204 and trace workspace 315120 B. Actual raw Image 7794696 B, runtime 8978432 B (entry 33554432, end 42532864), DT 100663296..100709366, initrd 102760448..102763820, BL33 134217728..134221824; BL31 reserved 0..2097152, DMA 2145386496..2146435072. No overlap in reported spans. Owner archive and owner_revision.txt not independently opened here; gate pins expected published build revision `45588cbd62aa92660238cbfe23bba8282cf34c6a` and refuses mismatch. Do not rebuild a successful Image to resolve an audit mismatch; retain original. Keep initial failed archive unchanged as well. [Previous record](M08_5_5_TRACK_B_DISABLED_LINUX_2026_12_14.md).

Prior exact HEAD `45588cbd62aa92660238cbfe23bba8282cf34c6a`: 18/18 workflows PASS; [real C/RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49339112712/job/151829074753) 1177 tests, 1175 passed/2 skips, exact compiler revision test passed.

## New route gate

[Launcher](../scripts/m08_application_track_b_native_route.py) pins the original archive digest, validates safe complete ledger via existing records helper, expected owner revision, committed source set against original/current Git and working files, actual config/log hashes and exact config review. Replays original trained header selection and staged profiles, pinned vendor source and effective overlay, real compile/link command logs, owner symbol sizes, Image runtime and padding, deterministic initramfs, disabled DT/sole pool and boot ranges. It records actual payload hashes and retains the exact original nested archive. No Linux compilation is run. It uses only exact staged trace1 RTL and derived route-only Tcl, preserving 128-bit direct HPM/HP, retained reset, explicit startup qualification, fan constant, UART1, pinned board preset and nominal 100 MHz PL0. Actual Vivado 2025.2 synthesis/route to route_design with active hierarchy, clocks, CDC, DRC, timing, resource and IO reports. No bitstream/XSA, board, firmware binding, or physical release. Keep route directory and DCP (checkpoint SHA in receipt); do not reroute just to repair review. Route completion with negative slack is still a review-only result, not timing closure or native acceptance. Subsequent audit must inspect actual DRC/timing, route status, PS configuration and protection before new package release.

Four new focused tests cover wrong archive refusal, disabled-state gate, stage identity and route status/finite timing consistency including negative slack. No mock native pass, no owner archive or vendor tools available to assistant. New exact-head CI and actual route not yet run at checkpoint.

## Owner-local commands

Keep KV260 off. Preserve prior successful Linux and first failed configuration receipts.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_native_route.py' -v
```

Expected four tests PASS, stop on failure. Source installed Vivado 2025.2 settings64.sh using actual local install path if not already in PATH; verify version. Then:

```bash
command -v vivado
vivado -version
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK"
sha256sum "$LINUX_B/original_application_track_b_linux_build.tar.gz"
cat "$LINUX_B/receipt/owner_revision.txt"
ROUTE_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_native_route.py --linux-archive "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
sha256sum "$ROUTE_B/original_application_track_b_native_route.tar.gz"
```

Expected review-only marker M08_TRACK_B_NATIVE_ROUTE_REVIEW_ONLY, route_observed true, native_acceptance false, physical_release false, bitstream_created false. If archive/revision differs, stop and share existing original receipt. If route succeeded, share native_route_result.txt, route_timing.rpt, route_utilization.rpt, route_drc.rpt, route_status.rpt, routed_checkpoints.json and archive SHA/original; retain checkpoint. Negative timing or DRC issues require review, not a release. On error share result and first failed log, no automatic repeat. No hardware manager or bitstream. Next: exact native route review and compatible retained boot/lifetime package, only later physical parity. Preserve 96 exchanges, nine consumed guards, frozen twin and sealed TEST.
