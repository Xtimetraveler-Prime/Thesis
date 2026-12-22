# M08.7.2C guarded native route candidate — 2026-12-17

Owner reported local PASS at 983b1958320a8105a25f9300279be42f22b0afea: two unittest methods, 1.241 s, actual portable C two geometries, four frames, twenty negatives. Transcript supplied in chat; no independent assistant execution. Prior functional CI 14/17 success, three M08 running at inspection. No physical acceptance changes.

Functional revision a4eb5f69002f063e9db6493e4005e4d45d901636: [native candidate](../scripts/m08_option_b_guarded_native.py), [tests](../tests/test_m08_option_b_guarded_native.py). New files only. Reuse exact accepted guarded projection and route Tcl, add observer active hierarchy witness and distinct route identity/ABI, keep same nominal 100 MHz clock, 16 lanes, trace capability, fan, ownership, reset and direct AXI topology. Stage 18 synthesis RTL files (no benches), paired ABI 0x20000 owner headers/source and output-only PID1 with new capture path and markers; capture extent 352256 B. Disabled DT unchanged. No Linux build or package binding yet. Original source pins and committed input bytes required; preserve receipt and original archive even on route failure. Check actual native route timing/DRC/resources versus each geometry's existing original; a route completion marker is NOT timing or DRC acceptance. No bitstream/XSA, board, or target measurement.

Connector independently checked five Tcl and three PID1 replacement anchors, all reversible. Actual enabled wrapper elaboration and native vendor build not run by assistant. No direct checkout available. Owner commands below; do not repeat accepted baseline route or old guarded benches.

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_native.py' -v
```

Expected three tests OK, real Icarus required (no skip acceptance), two M08_OPTION_B_GUARDED_NATIVE_TOP_ELABORATED markers. Then source stage both geometries in fresh external directories:

```bash
BASE="$HOME/Thesis_Evidence/M08"
STAGE=$(mktemp -d "$BASE/m08_option_b_guarded_sources_XXXXXXXX")
python3 scripts/m08_option_b_guarded_native.py --hidden 32 --source-out "$STAGE/a"
python3 scripts/m08_option_b_guarded_native.py --hidden 1000 --source-out "$STAGE/b"
```

Expected M08_OPTION_B_GUARDED_NATIVE_SOURCE_PASS for each. Stop on failure. After source and pending exact CI verification, owner with Vivado 2025.2 configured can run new compact route only, not prior route:

```bash
ROUTE_A=$(mktemp -d "$BASE/m08_option_b_guarded_native_route_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_native.py --hidden 32 --out "$ROUTE_A"
cat "$ROUTE_A/receipt/result.json"
```

Return original_option_b_guarded_native_route.tar.gz even if route fails. Review original reports before scaled route; no native export, Linux boot, package release or hardware. Next distinct work: actual Linux build integration with pinned frozen workload and new PID1 extent/symbol checks, capture provenance, exact route and binding acceptance. Retain all 18 guards, full96, frozen twin and TEST seal.
