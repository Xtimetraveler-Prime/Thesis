# M08.5.4 — Phase 2D.2 OBR-only polling source and native review gate

2026-12-14. Continues [Phase 2D.1 physical acceptance](M08_5_4_PHASE2D1_PHYSICAL_ACCEPTANCE_2026_12_14.md). Narrow source-only candidate followed by independent native review. No physical release.

## Rationale and register semantics

Phase 2D.1 generic-poll specialization had no meaningful measured benefit (mean 245.403337 ->245.415614 ms); IPI still 96.7471% of service. Test the redundant MMIO transaction separately before considering further small transport optimizations. AMD Zynq UltraScale+ Devices Register Reference UG1087 revision 1.11 (2025-06-20): [APU_OBS](https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/APU_OBS-IPI-Register) at 0xff300004, read-only sender observation; bit16 PMU0 reflects the target interrupt status. [APU_ISR](https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/APU_ISR-IPI-Register) at 0xff300010, receiver interrupt status, active bits readable and cleared by writing one; ordinary read is not acknowledgement/clear. Existing fixed helper ignores ISR read value. Only the two fixed exchange polling sites use helper; generic mailbox status, receive/ack handling, actual request/response, locks, barriers, frequency/timeout/panic, profiling and 96 lifetime exchanges unchanged. Source candidate removes one executable line from helper and updates its comment to reflect register semantics.

This is equivalence of decisions on identical sampled OBR values under nonfaulting MMIO and documented register behavior. Not proof of equal physical sampling times, polling count, timeout boundary timing, bus-error observability (an omitted ISR transaction cannot fault), general lifetime coverage, or physical performance. No ISR reads outside this helper removed; no readiness observation skipped. Independent native review must verify exact read removal at both sites, all remaining transport and fault handling, and accept the documented scope before any separate physical gate. No 49-exchange/coalescing deployment.

## Implemented and tested

[Source candidate](../scripts/m08_application_control_phase2d2.py) pins exact accepted physical original, nested native original, exact prior effective pm_ipi.c SHA 38b1b4a050ed549bb7626a6cca05fdc064be722898231d1b77c208c59df6d5f0 and candidate SHA 67b71450e4be401a4911423b9da69c1330ede3985e4f262407055112560b8715. Independently extracted actual prior helper from uploaded archive, applied exact single executable-line removal and comment change, compiled both helpers with GCC C11 -O2 -Wall -Wextra -Werror and modeled nonfaulting MMIO. 4096 bit/flag pairs, 65536 deterministic pseudo-random pairs, 2 boundary cases; 69634 pass, equal OBR decisions, no modeled ISR state change, old two addresses in order, new only OBR. Observed M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=69634 reads=2_to_1. Modeled receiver state is an explicit premise, not a hardware observation. Four source and two native focused tests.

[Offline native builder](../scripts/m08_application_control_phase2d2_native.py) reopens exact physical original and preceding native artifact, replays all prior validators, checks eight consumed guards, six DDR readbacks, 171 historical source files and four new committed inputs. Fresh exact TF-A checkout, one effective source file changes, actual volatile MMIO implementation retained, builds BL31 only. Requires same RX/RW geometry, byte-identical RW, linked binding and boot table, captures actual ELF/disassembly, machine delta and exchange listing; no loader or physical release. Native instruction review still required; no native build performed by assistant. Functional revision bc805a9f375823f32d9123454e06b4be2c9430bf, CI initially running [PR real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49308185362). Original accepted sources and historical evidence remain untouched.

## Owner-local verification

Board off. No prior build or physical repeat. Preserve all originals and eight guards.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2d2*.py' -v
BASE="$HOME/Thesis_Evidence/M08"
SRC="$(mktemp -d "$BASE/m08_control_phase2d2_source_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d2.py --out "$SRC"
cat "$SRC/result.json"
# Only after exact functional CI and focused/source tests pass:
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump
OUT="$(mktemp -d "$BASE/m08_control_phase2d2_bl31_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d2_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2d2_bl31.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected six tests, M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=69634 reads=2_to_1, M08_PHASE2D2_OBR_ONLY_SOURCE_REVIEW and M08_PHASE2D2_BL31_NATIVE_REVIEW_ONLY if gates pass. Share native original even on failure; no retry, no board power. Next independent native instruction review, separate exact package/physical gate only if accepted. If subsequent measured gains remain negligible, prioritize source-level hardware-assisted lifetime protection study rather than indefinite micro-optimizations. No change to existing authorization boundaries.
