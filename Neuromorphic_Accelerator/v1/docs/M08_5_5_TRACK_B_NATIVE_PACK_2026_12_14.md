# M08.5.5 — scaled trace-one native acceptance and offline package preflight

2026-12-14 | Functional revision `0d50d5f92961ba03e249060bf0bc6ad9f12ab494` | PR #95. Offline only; no physical launch.

## Actual owner evidence

Clock review original `~/Thesis_Evidence/M08/m08_track_b_clock_review_ABU41seH/original_application_track_b_clock_review.tar.gz`, SHA256 `c9c1f20654cc649d56c6a6702844487d94146dc015f59a4bd9e3a1f0529e83ab`. Status M08_TRACK_B_CLOCK_TOPOLOGY_REVIEW_ONLY, PL0-only timed pair, 55203 endpoints, zero failing, all 12 check_timing categories present and zero, no missing/nonzero categories. Accept reported timing coverage for this routed design with prior clean setup/hold/pulse/DRC/methodology and exact interface/reset topology. CDC header only is consistent with no reported inter-clock paths; not proof of all reset-pulse or fault behavior. Original receipt keeps full_timing_coverage_accepted and cdc_full_coverage_proven false; separate scoped disposition, no rewrite. No reroute or Vivado invocation. [Prior clock record](M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md).

BL31 original `~/Thesis_Evidence/M08/m08_track_b_tfa_native_trace_on_3MzoAUTt/original_application_track_b_tfa_native.tar.gz`, SHA256 `e97acf773f8b454ee4deccea1623c0f8aeaf0d0d36c2a0943134acd96f5be9e0`, status M08_TRACK_B_BL31_NATIVE_PAYLOAD_REVIEW_ONLY. ELF655192 B SHA `87085e40f7db56db70c6b411eb5645ca4f5ba42363ce0d7f1995cf6c5e614f78`, 10585 instruction words checked, binding SHA `3dd3754c6af8237c328c38f16f3ba59a2050e8ad6a1dcef97eb21c6cfdcd46b6`, inventory SHA `0123c1ed5a07dd249a7baffd5a3ebcab40c703fd83d905536082c08ffa1a3541`. Actual C provider fixture terminal M08_TRACK_B_LIFETIME_PASS live=96 fault_positions=96 exit0 (modeled witnesses, not physical proof). General ABI 0x10000, no coalescing. No PMU/FSBL/bit rebuild. No authority. Linked boot table offset45616 and descriptor45856 in RX. RX 0x1000 57344 B flags5 SHA `4eeb25dc2097646ff2e30279ab0833afc3e3cfc3df42b9752d7466c1b33355b0`; RW 0xf000 126976 B flags6 SHA `d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c`. Both in BL31 2MiB reservation. Other four staging spans: padded Image 8978432 B @0x02000000, DT 46310 B @0x06000000, initrd3372 B @0x06200000, BL33 raw152 B @0x08000000. Six nonoverlapping spans total9212586 B. Eight transported payloads (plus separate bitstream); FSBL 417328 B, PMU876036 B unchanged. [Prior BL31 record](M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md).

Evidence is owner-reported; original archives not independently accessible to assistant. Expected clock owner revision `a76461cd80f10c73e43eb26c7c2df1474b720eec`, BL31 owner revision one of `69f1b176892b473ab73f44d01a1d6a750e928309` or `a76461cd80f10c73e43eb26c7c2df1474b720eec` (pasted outputs omit revision, identical BL31 input bytes); gate verifies recorded revision and sources. Prior exact clock commit CI 16/18 passed, two pending at review; [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49367874996/job/151932408157) 1204 tests, 1202 passed/2 skips; all four clock tests passed.

## New increment

[Pack builder](../scripts/m08_application_track_b_native_pack.py) replays exact protected baseline/patch, PMU/FSBL, binding, TF-A vendor pins/effective overlay, lifetime fixture logs, compiled instruction words, linked table offsets/LOAD hashes and payload inventory. Replays exact clock archive against original route/Linux and all six reports; all 12 zero checks required, scoped coverage disposition only. Derives from exact accepted historical Test4 loader by exact anchors and substitutions, not its consumed guard. Keeps eight payload names as transport aliases, exact six addresses, new byte counts/digests and bit identity. Uses scaled structural UART gate: one frame, 315204 B, 4926 hex lines, 630408 hex digits, exact markers and ordered CLAIM/ARM. Host UART collection bound increased from 90 to 180 seconds to accommodate roughly 630k ASCII characters, not an increase in the existing 5-second inference deadline or performance measurement. Preserves single release boundary and post-release UART-only wait; definitions-only Tcl syntax check and XSDB terminal smoke (no target operations). Offline manifest is not authorization to execute derived runner. Five tests cover wrong archive, timing coverage, scaled UART extent, UART mutations, exact loader transforms; new CI and owner offline package pending.

Next separate exact package/physical gate must replay all nine historical consumed guards, review actual runner and host timeout/bounds, implement independent original-input 26x1010 trace and count/prediction/counter/timestamp review, verify staged DDR readbacks, exclusive cold one-shot and supervisor workflow. No physical launch, guard creation or removal here. Do not repeat successful native work. No official TEST/frozen twin changes or merge.

## Owner-local commands

KV260 off. 
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_native_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb tclsh
```
Expected five tests PASS. Existing exact historical Test4 native pack must be available in M08. No new vendor compile.
```bash
TFA_B="$HOME/Thesis_Evidence/M08/m08_track_b_tfa_native_trace_on_3MzoAUTt"
CLOCK_B="$HOME/Thesis_Evidence/M08/m08_track_b_clock_review_ABU41seH"
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK"
PACK_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_native_pack_XXXXXXXX")"
python3 scripts/m08_application_track_b_native_pack.py --native "$TFA_B/original_application_track_b_tfa_native.tar.gz" --clock "$CLOCK_B/original_application_track_b_clock_review.tar.gz" --route "$ROUTE_B/original_application_track_b_native_route.tar.gz" --linux "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$PACK_B"
cat "$PACK_B/receipt/result.json"
cat "$PACK_B/receipt/clock_disposition.json"
cat "$PACK_B/receipt/manifest.json"
cat "$PACK_B/receipt/xsdb_smoke.log"
sha256sum "$PACK_B/original_application_track_b_native_pack.tar.gz"
```
Expected M08_TRACK_B_OFFLINE_PACKAGE_PREFLIGHT_ONLY, xsdb_smoke_pass true and all authority flags false. Share results, manifest, SHA and path. If refused preserve output and all originals; do not rebuild. Do not run generated Tcl on hardware. 
