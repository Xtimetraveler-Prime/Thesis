# M08.5 — diagnostic BL31 source increment (2026-12-02)

Separate native BL31 profile, using only the accepted first-fault PMU original. Existing accepted Test3 and PMU sources/receipts unchanged. Fixed failed LIVE response gates at-most-once page3/page4 read; raw status and six values preserved by private APU0/PMU0 transport. Terminal client failure is latched before diagnostic queries. Original ARM and protection policy retained. Diagnostic UART tail has a source-only exact transform for the later distinct package, never the consumed physical runner. Tests exercise both complete boot/probe and strict success gates, partial poll arrival, bounded timeout, reset/panic and malformed reply. No deployable pack has been derived. It drains UART only for at most three seconds after observing PMU_FAILED (within the original 90-second ceiling); panic/reset/transport failure stops immediately; COMPLETE and UNAVAILABLE both fail the workload. Strict active-generation prefix required; earlier faults remain incomplete original evidence. No root-cause or physical parity claim.

Native builder validates exact PMU archive, ledger, source identities, patch replay, config and linked evidence; clones exact accepted qualified TF-A and builds only BL31 in a fresh directory. Linked instruction comparison is not a control-flow proof. Native result is offline only and requires independent map/disassembly review, then a separate pack/preflight and physical authorization. Do not rerun PMU, FPGA or physical Tests1/2 or the consumed Test3 pack. Source/CI verification pending at initial commit.

Board-off commands from repository root:
```bash
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_test3_diagnostic_bl31.py' -v
```

After source verification, with the board off and only after checking the accepted evidence originals, use the targeted BL31-only builder:
```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test3_diagnostic_bl31_native_XXXXXXXX")"
python3 scripts/m08_m085_test3_diagnostic_bl31_native.py --evidence-root "$BASE" --out "$OUT"
printf '%s\n' "$OUT/original_test3_diagnostic_bl31_native.tar.gz"
```

Upload original archive even if build fails; do not rerun a successful compile if post-link validation fails. No physical action authorized.
