# M08.5 — retained MMIO-managed recurrent neural integration (2026-11-29)

Owner reports all local regressions at `29d0c5a7da0172c120f696c4e4166ffab004752b` passed (637 M08 tests; 18/18 exact-SHA CI). Same draft PR #95; source only, no hardware release.

## Integration

Separate default-disabled candidate `m08_m085_retained_managed_neural_candidate.v` composes separately named retained AXI-Lite control, neural shell, bank bridge and range-admitted page candidate, with the existing retained page engine/observer and **unchanged** original M06 LIF, 64-word bank, lease fence, seven-slot page admission and work sequencer. This preserves the accepted native BD source bytes. New source ABI v1.2 explicitly differs from the old v1.1 preflight. No IPI metadata or new BD is supplied. The actual 16-beat transport is independent of transient AXI-Lite work embargo and ordinary bank activity; the existing range/owner guard still authorizes each forward request and permission is rechecked on launch. A guard fault withdraws successful result authority, not outstanding bus handshakes. Retained busy is included in top/bridge idle. A passive source observer independently sees all five channels.

**Policy:** STOP closes new transport admission one-way; interrupted work is quarantined, not resumed. An already presented burst must finish its protocol obligations, even when LOAD or SAVE/verification is abandoned. A partial dirty SAVE may have changed simulated DDR; it must NOT be treated as a committed verified neural page. STOP while compute or bank copy is active suppresses work completion, not a guarantee of full neural rollback. A local reset leaves retained transport/observer history intact; new descriptor/grant is denied after reset. Cold initialization must only occur with independently empty bus; no physical retained reset architecture established.

The existing Boolean interconnect ACK is **initial-only**, a synthetic pregrant empty-bus claim in test. After any grant, even a fake fresh ACK cannot seal the lease; a clean STOP eventually faults in the old CSR drain timeout, deliberately retaining quarantine until an independently authenticated physical drain design exists. Source-observer quiet is NOT a release signal. No kernel preflight changes, no enabled DT, no driver or physical DMA.

## First integration CI correction

The first real CI at `69a88789bcb57c1cafdaad48df82d024ac93a318` failed normal LOAD and four dependent cases. The retained engine exposed combinational `fault_now` as public poison: immediately after accepting final R/B, VALID may still be high while the FSM has already returned to IDLE. Edge-qualified sticky poison is now exposed, while combinational fault still blocks admission and the completing edge checks both sticky and current fault before publishing results. Prior native BD snapshots remain unchanged; the previously owner-tested separate retained engine is deliberately revised by this fix. Re-run both retained suites.

## Tests

`tests/test_m08_m085_retained_managed_neural.py` compiles new top with the original independent M02/M03 input pages and comparison-only golden. Checks 75 MMIO commands, 25 write / 50 read bursts, 19,200 simulated AXI bytes, all 512 exact values, source-observer counts, and no physical seal. Additional independent Icarus sessions exercise STOP during outstanding LOAD, stalled SAVE W, SAVE verification readback, dispatch and pre-burst bank copy; operational reset and owner revocation during LOAD; default-denied descriptor. Synthetic memory preserves pending operations across accelerator local reset. Original v1.1 full regression remains unchanged.

## Owner PC replay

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
python3 -m unittest discover -s tests -p 'test_m08_m085_retained_managed_neural.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_axi_retained_rtl.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_axil_managed_neural.py' -v
python3 scripts/m08_m085_pspl_quarantine_source_check.py --source-only
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
```

Next after owner replay: independently establish PS-facing observation shape/ID and physical isolation/completion source, retained clock/reset and exact boot/device/mapping lifecycle. A new separately reviewed quarantined offline BD/native build may be prepared after source integration review; no automatic bitstream or physical program.
