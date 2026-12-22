# M08.6.4 — first scaled physical pilot FAIL; explicit RAM read/modify/write candidate

2026-12-16 | PR #96 | first physical release `0084bb1fbe0178ca34e5f774b9332a538b387e4d` (17/17 CI; nine owner focused tests PASS); routed revision `94c9fbf26278ca9ef2a8a99e00dd28235d30ef7b`. No numerical acceptance and no repeat of this consumed release.

## Actual original and independent diagnostic

Owner original `~/Thesis_Evidence/M08/m08_option_b_track_b_physical_r0wqwu5G/original_option_b_track_b_physical.tar.gz`, 53148625 B SHA256 `be5e9a8e2427a5759eb108fd4d37b9e7498747248c3c71e5812af941cc8feecd`. 207 safe unique members, 192 files, complete 191/191 ledger SHA `956a20e729e9baeccaa7621db2caaf4bf6590621cd683c5fed3b380c814923fc`. Nested original loader153/153, capture131/131 and preflight165/165 exact; pack/preflight SHA pins match; 138/140 archived inputs equal accepted preflight, two changed launcher/test Git blobs match release; accumulator blob 16150a2a4e8323c42b04c34e87144dfd95745a0c exact. All15 prior guard bytes equal preflight. Sixteenth consumed guard SHA `3dcf2f2e655c9f5bf609d5e62d94f6f869cb11e9ddc9ee20942e807d98fc2b7e`, persistent filename `m08_option_b_track_b_attempt_9c6af2e37e9767787d29b31f4c84f30f8ac0941ee75279838825ab19b4804d3d.json`. Preserve it, original failed physical archive and all fifteen earlier guards; no deletion or retry. Persistent owner disk not independently accessible.

Host complete, XSDB exit0, exclusive UART quiet prelaunch, 3 exact 136B M08W snapshots, 9 bundle files and all6 DDR readbacks byte-exact (8163996B), one FSBL release then UART only. Actual archived Tcl gate independently rerun against original UART with tclsh: STRUCTURAL_PASS. Actual boot deny/qualify/hash PASS, CLAIM95/ARM297, terminal rc0 frames1 capture1 retained1, complete capture, idle. This is structural success, not neural acceptance. UART 1288028B SHA ed3eff045e97896571f2215b4cd863b48c49f9b916ced874d984d6ded053e9e2. Independently decoded all9849 hex lines, exact observed 630308B SHA `8ffcc9c392ba0f7e1316f0a05bbc03594bfb4165b939c4df83ca71464af63a17`; expected `57a1abbbf1a5f376dc04727b8441f845ad5c0dca38aed5c67221ef634883d34b`. Original application result INCOMPLETE_OR_FAILED, capture header mismatch word1.

| Field | Observed | Expected |
|---|---:|---:|
| Prediction | 0 | 1 |
| Output counts | all0 | [0,25,0,0,0,0,0,0,0,0] |
| Hidden spikes delivered | 0 | 1489 |
| AXI read bursts | 5070 | 6559 |
| AXI read bytes | 1221696 | 1245520 |
| AXI write bursts | 0 | 0 |
| Matching full trace rows | 1029 | 26260 |
| Matching fields | 103653 | 157560 |

Field match counts (received/current/voltage/refractory/count/spike): 1130/26260/1255/26260/24002/24746. First tick 998/1000 hidden rows wrong, hidden sum range observed -12..11 vs expected -258..178. Final empty injection tick all hidden sums zero, but missing accumulated count. Output sums/spikes zero throughout. Original packed weights806656B SHA de18977dcb438f0696a67868c8c183f36660af073bea125f10a945aa30019c90 and pixels784B SHA 5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3 decoded from actual accepted protected header. Independent NumPy signed64 sum from exact NWB1 rows, floor-difference encoder phase=(t+17*i)%25, matched all25000 expected injection hidden sums; **all25000 actual injection hidden sums exactly equal only the LAST active row** (last axon627 or628; tick0 51 rows, last628; tick1 49 rows last628; tick2 48 rows last627). Tick0 output zero as causal; all subsequent hidden events missing because no received sum crosses32. 1212 input rows *63 beats *16=1221696B and all5070 expected input bursts observed; no readout traffic because no spikes. Not a UART, host oracle or argmax problem. Strong localization to physical scaled accumulation feedback/validity/write path; exact netlist/primitive-level cause not yet proven. Old RTL and trained replay passed despite this physical behavior. XSDB staging 13:16:07–13:16:35; release to structural capture ~113s including boot and UART, no service timing or speedup inferred. Track A timed accepted median84.282338ms remains unchanged; no matched Track B speed comparison possible.

## Repair candidate and new qualification boundary

[Accumulator](../rtl/m08/m08_option_b_accumulator.v) keeps compact behavior and private signed32 banks. Scaled uses 16 independent 64x18 synchronous single-address RAMs, requests block RAM inference. Existing CLEAR traverses and physically writes zero to each group, without reset pins on memory; eliminates scaled validity-dependent feedback. On consumed beat the old sum is synchronously read, exact group/mask/weights/last captured. Separate RMW edge performs signed addition/write; only then retire row. Result groups also use synchronous read before public valid, held stable across backpressure. A fault on either read or write edge blocks commit/publication; presented/accepted weight-reader obligations remain held/drained by unchanged reader. No change to external weights, AXI offsets/masks, secure authority, 96 exchanges, tick semantics or frozen oracle. Extra internal cycles per beat/group are a deliberate correctness tradeoff; no claim of vendor timing or measured performance. The former physical route/bit/pack remains historical, not usable for repaired RTL. New native route/export/binding required after source and vendor proof. Reuse unchanged qualified components only after exact compatibility review; no unrelated rebuild.

[Integrated bench](../rtl/m08/tb_m08_option_b_accumulator.sv) preserves extreme signed bounds, empty ticks, stalls, fault/debt tests and adds both explicit fault and unsolicited response between scaled read and write (13 scaled /11 compact fault cases). [Public-port regression](../rtl/m08/tb_m08_option_b_bank_native.sv) checks 3 independent input rows incl627/628, 2 readout rows, empty tick and single-row tick, signed mixed lane/group values, padding, output stall and late commit fault, 192 groups/3030 sums/255 beats; old behavior lacking a commit boundary must fail. [Native gate](../scripts/m08_option_b_bank_native.py) runs Vivado 2025.2 OOC synthesis, inventories actual block RAM, writes actual functional netlist and DCP, handles an embedded or external vendor glbl exactly once, then compiles/elaborates/runs that netlist with XSim and the same public-port bench, sealed original even on failure. No route or board; actual OOC functional simulation is stronger than RTL but does not prove integrated routed physical behavior. Later full route must verify actual bank implementation and timing; require integrated vendor-level replay before another physical release. Assistant independently ran capture diagnosis; no Icarus/Vivado/XSim in scratch, new RTL and vendor tests NOT RUN here. Exact CI and owner tests required.

## Owner-local scaled simulation timeout (251b610)

Owner transcript: compact integrated result PASS (941 rows, 1838 beats, 210 sums, 11 fault cases), signed vector test PASS, native marker guard test PASS and scaled public-port bank regression PASS. Full scaled integrated run timed out in vvp at the existing 60-second host cap; no scaled completion marker or mismatch reported. Not accepted as a functional pass. At inspection the exact host/RTL CI jobs were still running. No native synthesis or board run authorized.

Diagnostic increment changes only the simulation bench, runner and tests (not synthesizable RTL, memory geometry or fault protocol). Preserve the original full-active, sparse, single-row, empty, signed-extreme and all 13 fault checks. Increase only scaled vvp host budget to 240 seconds (compact still 60); preserve 20ms simulated-time watchdog and add a bounded per-tick clear check. Flush phase and every-4096-beat checkpoints with simulated time, tick, counters, accumulator/reader states and protocol flags. Timeouts retain a bounded tail of actual stdout/stderr, not a bare TimeoutExpired. Mocked timeout regression verifies fail-closed diagnostics; actual scaled simulation still needs owner-local and exact CI. No assertion that the timeout is simply slow execution or that the repair passed. If a timeout remains, preserve the terminal checkpoint and investigate the stalled phase rather than extending repeatedly.

## Owner local RTL acceptance and native version gate repair (d81a527)

Owner transcript at exact d81a527: accumulator 5/5 PASS in 71.765s (scaled 2232 rows, 57846 beats, 5050 sums, 13 fault cases), tick 2/2 PASS in 74.213s (scaled 26 ticks, 1664 groups, 157560 fields, 8 fault cases), frame 3/3 PASS in 146.219s (both geometries, 3 frames/78 ticks), AXI 2/2 PASS in 161.064s (both geometries, default deny, 11 faults/3 poisoned). Scaled synthetic AXI traced/untraced traffic equal: 102224 beats, 16649 bursts, 1635584B; cycles708587/708576, empty51545 cycles and zero traffic. These are synthetic RTL metrics, not trained replay or physical timing. Original 60s timeout resolved without DUT changes. Exact d81a527 CI at inspection 12/17 PASS, 5 running.

Owner native attempt ieTa0vdw returned INCOMPLETE, source_snapshot true, synthesis_pass false, post_synth_functional_sim_pass false, all route/bit/board flags false, error "Vivado 2025.2 required". All four executables resolved to /home/dna/Vivado/2025.2/Vivado/bin. Old Python guard matched a literal human-readable banner; actual banner not supplied, so exact cause of formatting mismatch not established. No synthesis invoked (guard precedes call). Preserve original archive; not a consumed physical attempt.

Replace banner substring predicate with actual Vivado Tcl version -short, exactly 2025.2, checked before any read_verilog/synthesis. Preserve human-readable log and actual short-version receipt; Python rechecks receipt before marking synthesis passed. New separate two-test wrapper regression checks exact version receipt and actual Tcl early gate using a stub version/source-read boundary; it is not vendor synthesis. No DUT, bench, AXI, or numerical oracle change; do not repeat accepted local RTL regressions just for this wrapper fix. Exact CI still required; use new fresh output directory and existing native commands after focused test. Native actual result remains unverified. Original failed version log/archive should be preserved.

## Owner-local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b_accumulator.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_tick*.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_frame_engine.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_axi*.py' -v
```

Expected accumulator synthetic test both geometries (scaled sums5050/fault_cases13; compact sums210/fault_cases11), public-port marker M08_OPTION_B_BANK_RMW_PASS groups=192 sums=3030 beats=255 fault_cases=1. Stop on any required simulator test failure or skip. After exact CI, run the new OOC native gate with board off:

```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
BASE="$HOME/Thesis_Evidence/M08"
command -v vivado && command -v xvlog && command -v xelab && command -v xsim
BANK_B=$(mktemp -d "$BASE/m08_option_b_bank_native_XXXXXXXX")
python3 scripts/m08_option_b_bank_native.py --out "$BANK_B"
cat "$BANK_B/receipt/result.json"
sha256sum "$BANK_B/original_option_b_bank_native.tar.gz"
```

Expected M08_OPTION_B_BANK_POST_SYNTH_ONLY_PASS, synthesis and actual post_synth_functional_sim true, nonzero block RAM count, no route/bit/board. Upload original even on failure; no new full route or physical session yet. All16 guards, failed routes MEOXgge3/tgFcBbIS/lrHWM5oE, accepted old route KkOMUToz and all boot/native/pack originals, frozen TRAIN-derived pool, original twin and sealed TEST preserved. M08.6.4 remains ACTIVE; M08.7 after scaled pilot and timed population.
