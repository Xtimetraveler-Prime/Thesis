# M08.6.3C.6 — Track A route accepted; Track B route and native Linux

2026-12-15 | parent and accepted routed source `2d46b83855b5101de9eca6d66324ca6ef760a8f3`. Exact CI17/17 PASS, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49620582293/job/152814442975), 1333/1336 M08 and 2219/2222 full, three inherited skips, M07 40. Actual fixed decay cases16420 and both synthetic AXI/protected-frame markers. Owner frozen AXI timing-repair JSON not supplied; do not infer trained parity from route. 

## Native Track A route evidence (accepted route only)

Owner original `~/Thesis_Evidence/M08/m08_option_b_native_route_a_fnYQPlY8/original_option_b_native_route.tar.gz`, size568283 SHA256 `1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19`; 122 members, 86 files, 85/85 ledger verified, 19/19 source blobs match exact Git tree. Unique routed DCP digest `31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020`, bytes8918745 (digest in receipt, actual checkpoint remains owner-local). All 16962 routable nets routed, zero routing errors; 13 active hierarchy witnesses, DRC0 and methodology0, timing summary all constraints met, no unclocked/unconstrained internal endpoints, CDC report empty (not general CDC proof). 10ns, setup +0.116ns, hold +0.012ns; critical r_count[10] to control CSR rdata[2], 9.645ns (4.581 logic/5.064 route), 41 levels. 10865 LUT (10417 logic/448 LUTRAM),10254 FF,0 DSP/BRAM/URAM. Compare original -5.669/+0.019ns,16941 LUT,7932 FF,32 DSP, LUTLP-1. Fixed fan and direct two links/reset separation validated. No bitstream/XSA/board. Preserve original route; narrow timing margin, no claim another geometry passes. Do not rerun A.

## New development

[Native Linux build](../scripts/m08_option_b_build_linux.py) derives from original exact closed-kernel build and the previously accepted Track B compiler-string exception only. [Staging](../scripts/m08_option_b_stage_native.py) reconstructs exact NWB1 and pool ordinal0 header/manifest from pinned sources, rejects altered input, stages isolated NBC1 built-in owner and disabled DT, checks exact linked weight/pixels/capture/trace symbols, Image replay and fixed load ranges, no programming outputs. Traced pilot only for this increment; trace capability must be distinguished from runtime trace selection before trace-off population. [PID1](../kernel/m08_option_b_console_init.c) output-only, distinct sysfs capture path and markers. No live owner enabled; actual cross-compile pending. Capture extent 26276B A,630308B B. No full-service timing field yet: required before performance experiment, not inferred from trace. 

[TF-A service source](../firmware/tfa2025_2/m08_option_b_custom_svc.c) and [makefile](../firmware/tfa2025_2/custom_pkg.option_b.mk) adapt prior actual EL3 callback implementation to NBO1 provider and FID, retain fixed PMU exchange/SEAL/LIVE, boot hash verification, barriers, serialized calls, one-shot ARM and startup qualification. Reuse unchanged boot-hash helper, lifetime client and corrected XMPU sources in future isolated build. Dispatcher helper replaces only old case with 0xc2002002; not yet a registered native service. No generated boot binding until exact Linux/DT/bitstream/FSBL/PMU identities and route are reviewed. Existing 96 exchanges per LIVE preserved; no new PMU binary or physical grant. Source tests pending. No new outside algorithm or sources; derived from existing native workflow/provenance. Keep all13 guards and frozen TEST seal.

## Owner commands

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_linux_source.py' -v
```

If timing-repair trained replay already ran, send existing `$OUT/axi_timing_repair_review.json`; otherwise run documented C.5 replay once. No repeat accepted synthetic or Track A native build. After source PASS, existing Vivado2025.2 environment:

```bash
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B=$(mktemp -d "$BASE/m08_option_b_native_route_b_XXXXXXXX")
python3 scripts/m08_option_b_native_route.py --hidden 1000 --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
```

Independent Track A Linux source native build (can run separately, not dependent on B route):

```bash
LINUX_A=$(mktemp -d "$BASE/m08_option_b_linux_a_XXXXXXXX")
python3 scripts/m08_option_b_build_linux.py --workload "$OUT/option_b_a_pilot" --images "$OUT/nwb1" --pixels "$PIXELS" --out "$LINUX_A"
cat "$LINUX_A/receipt/result.json"
```

Expected M08_OPTION_B_LINUX_BUILD_ONLY_PASS, owner/dt disabled, no BL31 or board. Requires original accepted local vendor checkout and console archive already used in prior builds, exact cross toolchain or documented compiler-string revision. Send both original archives even on failure. No Track B Linux until A Linux source build review; do not enable DT, generate bitstream, program or boot. Next qualify B route and actual Linux then exact export/FSBL/PMU and TF-A binding, capture oracle and timing boundary before physical.
