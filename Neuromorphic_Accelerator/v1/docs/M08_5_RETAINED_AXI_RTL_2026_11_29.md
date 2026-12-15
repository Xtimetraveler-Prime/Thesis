# M08.5 — retained AXI transport and independent observation RTL (2026-11-29)

**SOURCE ONLY, same draft PR #95.** Owner independently reports all preceding drain-model/complete regressions passed on commit `44fd31b196a8c6a0fb3dad047182052e9f9a200f` (18/18 exact-SHA checks, 633 M08 tests). No previous RTL, source-native BD snapshots, kernel source or oracle changes. No new hardware operations.

## RTL increment

- `rtl/m08/m08_m085_axi128_retained_page_engine.v`: separately named derivative of original fixed ID-zero, 49-bit-address, 16 x 128-bit page master. Admission defaults disabled (`ENABLE_SOURCE_TRANSPORT=0`), explicit test opt-in only; must eventually be behind a verified immutable range/lease gate. STOP closes admission one-way without truncating an active burst; previously captured address and data remain stable. A reset **event** (`local_reset`), owner loss, timeout, malformed response or conflicting request quarantines useful results and closes admission but does not cancel the transport FSM. Actual `busy` remains asserted until matching response obligations settle; wrong IDs cannot settle debt. Missing final RLAST leaves read pending; malformed sequences are sticky faults even if later traffic clears observed counts. No operational reset clears retained transport state. Separate `retention_resetn` is for cold initialization of an already empty bus only; actual retained clock/reset domain and safe startup/recovery remain to be engineered. A fault can leave the master pending indefinitely; never release memory on timeout.
- `rtl/m08/m08_m085_axi_retained_observer.v`: independent passive actual-wire monitor for one fixed-shape cut; tracks accepted AW, W (including W-before-AW), B, AR, R, held VALID/payload (all five channels), exact 16-beat shape, response ID/RESP/last, saturating counts and sticky faults. Operational reset sets fault without clearing counts/obligations. The two-cut combinational comparator requires source admission closed, both cuts quiet, equal counts and no monitor faults. This is **only an observed quiet predicate**, not physical isolation or a drain ACK. Same-shape downstream observation is a proposed architecture: SmartConnect ID/width/burst transformations and PS internal queues are not yet characterized. Actual external proof and generation-tagged ACK are not implemented. Monitor does not control any ready/valid.
- No changes to existing bank, neural engine, managed MMIO controller, accepted BD or DMA preflight. In particular the existing trusted CSR's Boolean ACK has NOT been replaced or connected to the comparator. No new default-live path. Source-local engine admission isolation is not PS firewall, ownership authentication or hardware isolation.

## Real simulation

`tests/test_m08_m085_axi_retained_rtl.py` compiles actual new Verilog with Icarus and executes the two testbenches in `rtl/m08/`. 18 transport scenarios (including default-denied opt-in) and 8 observer scenarios cover exact normal write/read payload, STOP at stalled AW/W/AR, delayed B/R, same-edge STOP and revoke, local reset, timeouts, wrong IDs, malformed RLAST, held response mutation/withdrawal, W-before-AW, concurrent AW/W, premature responses, cross-cut mismatch and late traffic. The independent original 75-command/512-value M02/M03 managed-neural Icarus regression remains unchanged; it does NOT yet exercise the new retained transport. Tests of the new RTL are transport/observer only, against synthetic stimuli, not full new neural integration, Vivado or PS/DDR.

## Owner replay (PC only)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git rev-parse HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v python3 && command -v iverilog && command -v vvp && command -v cc
python3 -m unittest discover -s tests -p 'test_m08_m085_axi_retained_rtl.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_drain_model.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_axil_managed_neural.py' -v
python3 scripts/m08_m085_pspl_quarantine_source_check.py --source-only
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
```

Next after owner replay: integrate retained transport into a separately named range-admitted bank/neural/control candidate, retain control/work-vs-transport distinction and verify independent 512-value parity on the NEW path and STOP at LOAD/SAVE/readback/dispatch boundaries. Then establish independent PS completion/isolation and safe clock/reset/boot/mapping lifecycle, not merely equal observed counts. Only after source review and separately authorized native/physical gates create a new source-pinned offline K26 implementation and bounded owner experiment. No new board or kernel deployment authorized.
