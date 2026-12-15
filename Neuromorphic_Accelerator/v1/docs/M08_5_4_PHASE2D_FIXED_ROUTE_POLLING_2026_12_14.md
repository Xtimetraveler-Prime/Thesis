# M08.5.4 — Phase 2D fixed-route A53 polling specialization

2026-12-14. Owner approved continuation from the [accepted Phase 2C physical baseline](M08_5_4_PHASE2C_IRQ_PHYSICAL_ACCEPTANCE_2026_12_14.md). Scope: exact fixed APU0-to-PMU0 lifetime exchange, not arbitrary IPI transport or a new protection contract.

## Source and design

Reopened actual nested Phase 2C effective `plat/xilinx/common/pm_service/pm_ipi.c` SHA 99f578d9bb788d010daef2dbb4e34cd835eb6a3cba7b9c3d7562211eb382b51a, pinned vendor `plat/xilinx/common/ipi.c` SHA 26a02982c6d511171bf3a18cca75db4874a1b055649c58b4d50380746c63f6b9, `zynqmp_ipi.c` SHA 65a30a4adb4c8983d3ec8d57e98a7a8f0e57e1daf41a422d126b7d05bbe0911a and `plat_ipi.h` SHA f3ef1cd30c0b2c4a2fe3149628c09253a28646e305c54d984a292adf4f55a5b2. Vendor table declares APU index0 base 0xff300000, PMU0 index3 mask 0x10000, OBR offset4, ISR offset16. Original generic status constructs send/receive bits after both ordered reads; fixed exchange consumes only send-pending. Actual accepted AArch64 function at 0x898c contains two calls to generic `ipi_mb_enquire_status` at 0x8a98 and 0x8b38 (poll loop returns to 0x8b30), followed by bit0 decisions. Current core0, fixed IDs, buffer-base, request shape, frequency, lock, barriers, send, timeout, response and diagnostic accounting retained.

[Source builder](../scripts/m08_application_control_phase2d.py) requires exact physical/package identities and pinned source bytes. Insert one inline helper and replace exactly the two status expressions inside fixed exchange. Helper reads OBR 0xff300004 then ISR 0xff300010 via original MMIO API, returns OBR bit16. No ISR removal or route register changes, no generic mailbox status API change, no PMU change. Independently replayed actual transform and exact reverse reconstruction: candidate SHA 38b1b4a050ed549bb7626a6cca05fdc064be722898231d1b77c208c59df6d5f0. Native gate records actual vendor volatile read implementation from pinned clean TF-A checkout, must confirm actual AArch64 retains both reads and original ordering at both call sites before any physical admission. Fixed-route assumption limited to exact platform config; no claim of generic table mutation equivalence. Read sequence equivalence is conditional on same sampled values; timing and asynchronous sampling can change, as with any optimization. No claim of formal binary equivalence.

Actual host GCC C11 -O2 differential compiled extracted exact vendor status function and actual candidate helper; 4096 single-bit/flag combinations, 65536 deterministic pseudo-random pairs, all-zero/all-one endpoints, 69634 cases, identical addresses/order/count and pending decisions. Observed M08_PHASE2D_POLL_DIFFERENTIAL_PASS cases=69634 ordered_reads=2. Source test fixture in CI is synthetic; source/native command reruns actual vendor differential. Existing tests, including frozen 47/0 transient study, remain unchanged. Six new focused tests cover exact source transformation, route/receipt refusal, helper differential, native LOAD/binding gates. Functional revision ecae2cc0b29454961ac88d7e252e72000540244c; initial [push real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49302428911) and [PR real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49302449514) pending at inspection.

## Native review gate

[Native builder](../scripts/m08_application_control_phase2d_native.py) reopens exact accepted physical/package originals, invokes prior exact package validator, checks all seven retained guards, six DDR readbacks, 165 historical source inputs and four new committed inputs. Reuses same TF-A revision and all other effective source files; only pm_ipi.c changes. Builds BL31 only in fresh clone, retains original binding/header/layout, requires RX 61440 and RW 126976 LOAD geometry, exact linked descriptor and boot table. Records native build, ELF, disassembly, actual instruction delta, exchange listing, MMIO source, exact inputs and SHA ledger. Requires actual changed machine instructions and no direct generic status call in fixed exchange; this check is not proof of full instruction semantics. Independent native review must verify both ordered reads, timeout, panic, locks, barriers, response and unchanged protection, memory extents and source/ELF before deriving any loader. Same PMU/FSBL/Linux/PL; no board, loader, new guard or release. No new binding digest expected because outer identities unchanged; BL31 payload itself requires distinct exact package review. No estimated speedup beyond direction; previous exchange count reduction still nondeployable.

## Owner-local verification

Board off. Preserve seven guards and all old originals. Pull fast-forward only, no discarded local changes.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2d*.py' -v
BASE="$HOME/Thesis_Evidence/M08"
SRC="$(mktemp -d "$BASE/m08_control_phase2d_source_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d.py --out "$SRC"
cat "$SRC/result.json"
# after exact new CI and all focused/source tests pass:
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump
OUT="$(mktemp -d "$BASE/m08_control_phase2d_bl31_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2d_bl31.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected six tests, source differential and M08_PHASE2D_FIXED_ROUTE_SOURCE_ONLY, native M08_PHASE2D_BL31_NATIVE_REVIEW_ONLY only if actual build/gates succeed. Upload original_control_phase2d_bl31.tar.gz even on failure. Preserve output; no automatic retry, accepted PMU rebuild or physical experiment. Next native disassembly/volatile MMIO review and exact package derivation if accepted.
