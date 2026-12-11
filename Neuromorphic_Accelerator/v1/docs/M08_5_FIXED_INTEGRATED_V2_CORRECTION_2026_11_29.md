# M08.5 enabled integrated route diagnostic — v2 fixed-literal correction

> **Historical runbook, superseded.** V2 fixed the parameter issue and native routing completed, but timing failed; see [current recovery and v3 reporting correction](M08_5_INTEGRATED_ROUTE_TIMING_FAILURE_2026_11_29.md). Do not repeat v1/v2 implementation.

## Original failure (preserve; do not rerun v1)

Owner native Vivado 2025.2 attempt `~/Thesis_Evidence/M08/m08_m085_fixed_integrated_20261129T232154Z_mE0NNFO2`, source commit `15692b425a2812bf667db0d1c66ddb1ef9441f3b`, exited 1 before BD validation/synthesis/placement/routing. Uploaded original archive `m085_fixed_integrated_failed.tar.gz` SHA-256 `d8c08715efe9353dd082deeb9acafac67b78ecfa2480723363834e46c87cba97`; independent verification 23/23 ledger records, exact archived file set, ledger SHA-256 `538d1ab946e22242829bc23d5f9408ba5c7833e233b8dc5bdfe926dc194a8f44`; all 17 source/builder/runner Git blobs match exact owner revision. Reports directory empty. No native timing or utilization data and no board activity.

The PS HPM0/HP0 checks passed; module inference identified AXI4 and AXI4-Lite and emitted a warning that clk had no FREQ_HZ parameter. The actual terminating error was our Tcl line 148 `Fixed aperture parameter did not resolve to enabled exact observed CPU DMA handle`. Requested decimal 2146369536 is exactly 0x7fef0000. Actual CONFIG readback values were not printed, so formatting versus parameter application failure cannot be distinguished from this receipt. No evidence of an RTL/timing problem yet. Do not weaken the check or infer the address from a CPU pointer.

## Correction

Separate `rtl/m08/m08_m085_fixed_pspl_route_top.v`: no top-level configurable parameters; original annotated interface wiring identical, child literals ENABLE_RETAINED_SOURCE=1 and POOL_BUS_BASE=64'h000000007fef0000, original default timeouts. The general-purpose fixed wrapper remains default-disabled, unchanged. V2 builder selects the literal top and verifies its source snapshot; no Vivado module-reference CONFIG set/get override. Metadata explicitly describes source configuration, NOT live readback. Real synthesis/routed hierarchy retention remains mandatory. Original v1 builder/runner/reviewer and evidence remain unchanged. V2 retains symbolic external authority, separate resets, no tied-high trust, no bitstream/XSA, no physical programming/DMA, no changes to accepted kernel/DT/board. Native Vivado execution pending; clock/interface/placement/routing issues may still be revealed. New source/wiring/Tcl/receipt tests and real Icarus literal-top full 75-command/512-oracle and wrong-lease tests; CI pending at code commit.

## Owner next step (workstation only)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_fixed_integrated_v2.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_fixed_literal_route_top.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```

After tests pass:
```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_fixed_integrated_v2_pc.sh
```

Expect fresh `M085_FIXED_INTEGRATED_V2_EVIDENCE_DIR=...`, source-literal marker in stdout, and on completed routing `M085_FIXED_INTEGRATED_V2_ROUTE_DIAGNOSTIC_NO_BITSTREAM_NO_BOARD` / receipt-ready marker. Preserve failure if any; do not retry v1 or edit original evidence.
```bash
read -r -p 'Exact v2 evidence directory: ' D
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B scripts/m08_m085_fixed_integrated_v2_review.py "$D"
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_fixed_integrated_v2_archive_XXXXXXXX")
tar -czf "$A/original_fixed_integrated_v2_route.tar.gz" --exclude='./project' -C "$D" .
sha256sum "$A/original_fixed_integrated_v2_route.tar.gz"
printf 'Upload %s\n' "$A/original_fixed_integrated_v2_route.tar.gz"
```

Even if Vivado or review fails, package the original evidence and share the actual failure log. No board required. Next: resolve native diagnostic issues, protected admission and retained kernel/PS ownership adapter; first bounded physical pattern transfer only after separately reviewed physical gate, then neural inference. CPU-only DMA allocation accepted, do not repeat.
