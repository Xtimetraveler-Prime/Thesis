# M08.5.5 — scaled protected FSBL binding and general-ABI BL31 native build

2026-12-14 | Functional revision `261f355d40893230cd86067a0d6f0f14caabe664` | PR #95. Offline only.

## Owner protected FSBL result

Owner reports M08_TRACK_B_PROTECTED_FSBL_BINDING_REVIEW_ONLY, protected FSBL compiled, baseline recovered, exact generated workspace patched, binding created, no PMU rebuild, BL31 or physical authority. Original `~/Thesis_Evidence/M08/m08_track_b_protected_fsbl_trace_on_bYNOnKsj/original_application_track_b_protected_fsbl.tar.gz` SHA256 `d1bee0744ab09acbd89e1045d23c29aa254c564222dcf995f67cca07d795bc15`. Expected owner revision `a56de23b30a0e3cf185c999c8adcb5167d1cb1c9` (not printed). Protected FSBL SHA `02da02a8329e396c52108c920c0cff080f2c39dc7c40e8327d64ef57f3c3e338`; linked PM configuration address 0xfffcbe80, unchanged bytes verified locally. PMU SHA `8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f`. Binding SHA `3dd3754c6af8237c328c38f16f3ba59a2050e8ad6a1dcef97eb21c6cfdcd46b6`, hidden1000/lanes8/trace1, 97536 B logical window in 1 MiB reservation, exact workload header SHA `06965a63e458fe8148d4e4e6ddd75365d22a1d7f5ccbb133873a5cdd65ea8495`. Bound image 8978432 B SHA `31e924e39c51daff42b7de7d6ade50a4367c5746185f5ac3972476616519d6ec`; DT 46310 B SHA `cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c`; initrd 3372 B SHA `8ac30b215d6242545d4ed8a90f56391df6296dd4813b445809bd7d023a69784a`; BL33 raw 152 B SHA `e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb`. Note raw BL33 length vs reserved 4096 B. Exact previous bitstream unchanged. Owner-local evidence, not independent assistant access to originals. Previous exact HEAD CI 18/18 PASS, [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49364677467/job/151920975867) 1194 tests, 1192 passed/2 skips, five new tests passed. Preserve baseline, patched workspace and all originals; no rebuild.

## Compatibility decision and CDC limitation

This scaled trace-one source uses the general NPS1 ABI 0x00010000 and original protected PMU pinned above. The latest compact Track A Phase 2D.2 uses a different optimized PMU (IRQ image SHA 4148ed6a52f5ff7d8b1843cce5c6c6b9e0f81808edb4d47cf4fd61ff082839c7), packed live ABI and Track A full1024 diagnostic instrumentation. Do not import that effective overlay wholesale or replace the already-bound PMU. For the first scaled pilot use the prior general-ABI provider, original full transport and unchanged lifetime logic, with all 96 exchanges per successful LIVE. No coalescing or 49-exchange deployment. This is a deliberate compatibility-first choice, not a claim of equivalence to the optimized compact firmware or matched timing. Any later optimized scaled firmware needs separate rebind/review. The pasted CDC report ends immediately after "CDC Report"; it contains no crossing classification or explicit no-crossings statement. Do not label CDC clean from an empty body. Actual route uses nominal single PL0 clock; review existing clock and interaction reports, validated interfaces, CDC log context before physical release. No need to reroute.

## New implementation

[BL31 builder](../scripts/m08_application_track_b_tfa_native.py) verifies exact protected original and expected revision, nested baseline, source ledger and patch replay, actual protected FSBL ELF/config, same PMU original and linked config, regenerated binding and exact boot payloads. Builds from a fresh pinned vendor TF-A checkout, reuses general application overlay; verifies provider/service source identity and unchanged general IPI transport. New [C fixture](../tests/m08_application_track_b_lifetime_test.c) executes the real provider at scaled geometry with mocked platform witnesses: exactly 96 lifetime callbacks for each successful LIVE before/after publication, injected lost witness at each of 96 positions requires terminal failure and no further operations. Not a physical PMU timing or hardware test. Native build gate runs this fixture before compiling. TF-A build log, effective sources, ELF disassembly/actual instruction words and LOADs checked; linked complete 64-byte descriptor and all four 48-byte boot payload rows must be unique in RX. Inventory includes exact raw LOAD images with zero-fill, FSBL/PMU/bit identities, BL33 raw/ELF match and six nonoverlapping staging extents. No loader generated or board access. Six focused tests (archive gate, binding mutations, native log, linked table mutation, real C fixture, LOAD extent mutation); new CI and native build pending. Preserve linked ELF even if later review fails; no automatic rebuild.

## Owner-local commands

KV260 off. Existing GNU AArch64 Linux cross tools, host cc and prior exact TF-A vendor checkout/receipt required. No Vivado/Vitis invocation needed.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_tfa_native.py' -v
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump
```
Expected six tests PASS, including real provider. Stop on failure. Then:
```bash
FSBL_B="$HOME/Thesis_Evidence/M08/m08_track_b_protected_fsbl_trace_on_bYNOnKsj"
TFA_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_tfa_native_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_tfa_native.py --protected "$FSBL_B/original_application_track_b_protected_fsbl.tar.gz" --out "$TFA_B"
cat "$TFA_B/receipt/result.json"
cat "$TFA_B/receipt/lifetime_test.txt"
cat "$TFA_B/receipt/lifetime_scope.json"
cat "$TFA_B/receipt/linked_binding.json"
cat "$TFA_B/receipt/payload_inventory.json"
sha256sum "$TFA_B/original_application_track_b_tfa_native.tar.gz"
```
Expected M08_TRACK_B_BL31_NATIVE_PAYLOAD_REVIEW_ONLY, bl31_built/inventory_created true, exchanges_per_live 96, all authority flags false. Share original receipt/result, linked/inventory/lifetime evidence. If failed, share result and first relevant log; preserve work, do not rebuild automatically. For CDC review send existing `route_clocks.rpt`, `clock_interaction.rpt`, `validated_interfaces.txt` and relevant CDC messages from original route `vivado_stdout.txt`, not another implementation run. Next independent native/loader/package review, one-shot cold pilot only after exact physical gate. Preserve nine guards, no prior replay, no merge/frozen twin/TEST change.
