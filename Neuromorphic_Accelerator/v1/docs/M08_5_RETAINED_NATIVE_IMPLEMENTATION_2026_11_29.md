# M08.5 — retained native implementation candidates (2026-11-29)

Owner reports the full retained neural regression at `5c57d99960cc1eb1df5035167e08e29b498fdfd7` passed locally (639 M08 tests, 18/18 exact-SHA CI). This increment is explicitly authorized for **offline implementation/bitstream generation only**, not board programming. Original v1.1 native BD and accepted M08.4 receipts are unchanged.

## Two separate build scopes

1. Enabled **out-of-context synthesis only**, exact integrated retained v1.2 source, K26 part xck26-sfvc784-2LV-c, nominal 10 ns clock, enabled generic solely in OOC synthesis, no bitstream/XSA. Capture hierarchical utilization, estimated timing, hierarchy and synthesized DCP. No external IO constraints or PS timing; no routed enabled accelerator resource or timing claim.
2. Quarantined **PS/PL implementation**: new fixed-disabled wrapper restores the prior owner's validated explicit AXI interface annotations, same K26 preset, HPM0 128 to 32 AXI-Lite, HP0 128, proposed map 0xA4000000/0x1000 and HP0 low 0x0/0x80000000, TTC0 fan route A12. Fixed enable=0 and independently all four trust/driver/route/drain pins tied to zero. The startup POR is shared across both reset inputs and SmartConnect; this is ONLY safe as a no-admission build, NOT physical retained reset or isolation. No downstream independent observer/PS queue witness exists. No changes to the previous accepted BD or its native sources. Quarantine may prune the neural/transport datapath entirely, so routed utilization and timing are **not** enabled accelerator figures.

New owner runner creates two unique original directories in ~/Thesis_Evidence/M08. Each captures original native logs/journal/stdout/stderr/exit, exact first-party source snapshots, builder and runner, SHA ledger and reports/checkpoint. Image generates wrapper and realized BD Tcl, then synth and route, reports DRC/timing/unconstrained/clock/route/methodology/utilization, checks zero native DRC errors and nonnegative measured worst setup/hold slack, then writes only an **UNRELEASED** .bit. All critical warnings, unconstrained paths, exact timing/route and pin/equation findings remain for human review; automated reviewer is only receipt consistency and cannot authenticate a Vivado run. Native failures preserve original evidence; no automatic retries. No live PS settings, kernel binding, DDR, hardware programming, XSA release or bit acceptance.

## Owner commands (offline only)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git rev-parse HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_retained_native.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
vivado -version
bash scripts/run_m08_m085_retained_native_pc.sh
```

Use the exact printed OOC and image directories (do not select a previous run via glob). For each run, independently `(cd "$D" && sha256sum -c 99_evidence_sha256.txt)` and `python3 scripts/m08_m085_retained_native_review.py --run-dir "$D"`. Provide reviewer JSON plus original route DRC/timing/methodology/route status and enabled OOC utilization/hierarchy reports. If either stage fails, provide original directory, exit status and last log/error lines; preserve originals and do not rerun until reviewed. Board may remain disconnected.

Source tests use genuine Icarus elaboration, actual Tcl preflight and synthetic receipt negatives; they **do not** run Vivado. Owner native output is required to establish implementation status. Next after independent review: physical PS-side completion/isolation, actual retained clock/reset and platform DMA binding/lifetime, separately reviewed enabled implementation and explicit one-shot hardware approval. No program command supplied.
