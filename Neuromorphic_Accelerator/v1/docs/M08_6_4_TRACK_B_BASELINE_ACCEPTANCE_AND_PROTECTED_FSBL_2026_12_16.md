# M08.6.4 — scaled baseline FSBL and PMU compatibility ACCEPTED; protected FSBL candidate

2026-12-16 America/Denver | PR #96 | exact baseline build revision `f75f2feb4e86dc7afb2b933cb54f693e973f5b19`. No physical authority.

## Original baseline evidence

Owner `~/Thesis_Evidence/M08/m08_option_b_track_b_boot_inputs_Q4GcFMmx/original_option_b_track_b_boot_inputs.tar.gz`, 28197481 B SHA256 `fd6a66a1b98b7f4c626a8885ad9812bddea5755b8510ca8bdf88bf9bc7a83b9c`. 188 safe unique members, 133 files, 132/132 ledger, ledger SHA `ccd98234135287182346093d653c3fbb4ba6c963fefea297ad2cbbeb177adb1d`. 62 input source blob identities reviewed against exact parent tree. Nested original export 42/42, route 85/85, Linux82/82, PMU35/35 ledgers verified; actual Linux payloads and header, bit/XSA, PMU ELF/config exact to nested originals. Export recovery success in actual baseline receipt, no separate recovery needed. Vitis2025.2 compile/link actual exit0 and completion marker, known macro redefinition/lto serial warnings only in inspected log tail. Both generated FSBL copies exact 420888 B ELF SHA `25a8e18425702187efaf6291ee7fdf03d52a751cf5d176fb4e0760bdbaea9ded`. Actual ELF64 little-endian AArch64 section/symbol decode: XPm_ConfigObject at 0xfffcc300, 1772 B SHA `3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4`, byte-identical to receipt and nested protected PMU config. ATFHandoffParams at 0xfffe9e00 size136. APU IPI configuration checked from actual xparameters.h. All six C and six header PS-init copies equal accepted XSA bytes except exact reviewed FSBL-local wrapper. New console-disabled DT 46314 B SHA `b9d05c69d5af003d667874aa50b206c57826a71969ee5af04ff0f228f4fa7989`. Actual parsed FDT changed only console/chosen, two fixed clocks and fan status; owner still disabled, original pool/reservations unchanged. Kernel span 0x02000000+7929856, DT0x06000000+46314, initrd0x06200000+3356, BL33 0x08000000+4096. PMU ELF unchanged 876036 B SHA `8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f`. Accept baseline and compatibility only; not a protected FSBL, enabled DT, BL31 or physical test.

Exact baseline revision CI17/17 PASS. Actual [host job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49878872696/job/153708760808) M08 1408/1411, full 2294/2297 (3 skips each); [real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49878872658/job/153708760434) 1409/1411 (2 skips). All 12 new export/recovery/boot-input tests passed. Prior routed revision CI17/17 and trained replay accepted; no RTL change.

## Protected FSBL increment

[Scaled protected FSBL builder](../scripts/m08_option_b_track_b_protected_fsbl.py) reuses the accepted compact exact vendor patch, source/PS-init/workspace guard and native Vitis Ninja compile/link. Pins baseline archive, old revision and all unchanged captured inputs, replays nested scaled Linux/export verification and exact recovered metadata, validates baseline linked PM config/PMU, disabled DT and boot layout, checks unchanged workspace before mutation. Reuses protected PMU original (no rebuild), applies only vendor-pinned misc-drivers and handoff changes and the two established headers, keeps absolute native workspace paths; requires both changed C objects, linked executable, changed FSBL SHA, unchanged linked PM configuration and fixed 136B handoff symbol. Original archive preserved unchanged; **only existing generated FSBL workspace is mutated**, as in compact procedure; do not repeat after successful patch/build or on drift. Fresh receipt archives even failure; no BL31/binding/owner enable or target access. [Four focused tests](../tests/test_m08_option_b_track_b_protected_fsbl.py) plus five reused compact helper tests. Source committed; new CI and owner-native build pending. Scratch vendor tools absent; actual archive inspection is not new vendor compilation. 

## Owner-local verification (board off)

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
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_protected_fsbl.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_a_protected_fsbl.py' -v
```

Expected 4 scaled and 5 compact focused tests PASS, no skips. After tests and exact-head CI pass:

```bash
BASE="$HOME/Thesis_Evidence/M08"
BOOT_B="$BASE/m08_option_b_track_b_boot_inputs_Q4GcFMmx"
command -v vitis
command -v fdtput
command -v aarch64-linux-gnu-readelf
PROTECTED_B=$(mktemp -d "$BASE/m08_option_b_track_b_protected_fsbl_XXXXXXXX")
python3 scripts/m08_option_b_track_b_protected_fsbl.py --baseline "$BOOT_B/original_option_b_track_b_boot_inputs.tar.gz" --out "$PROTECTED_B"
cat "$PROTECTED_B/receipt/result.json"
sha256sum "$PROTECTED_B/original_option_b_track_b_protected_fsbl.tar.gz"
```

Expected `M08_OPTION_B_TRACK_B_PROTECTED_FSBL_REVIEW_ONLY`, baseline_recovered/protected_fsbl_built/pmu_config_compatible true; physical, boot, arm, binding, owner, DT, BL31 and PMU rebuild false. Upload original protected FSBL archive even on failure; inspect existing changed workspace/log before any rerun. Next chat reviews actual linked protected FSBL, then prepares exact scaled TF-A binding/native build, traced capture oracle and separately gated offline loader/cold pilot. M08.6.4 ACTIVE; M08.7 after scaled physical pilot and full1024 population. No reroute, bitgen, Linux rebuild, baseline rebuild, repeated trained replay, board access, merge, warm rearm, allocation release, flash, TEST or retraining. Preserve all96 exchanges/LIVE, all15 consumed guards and compact accepted artifacts.
