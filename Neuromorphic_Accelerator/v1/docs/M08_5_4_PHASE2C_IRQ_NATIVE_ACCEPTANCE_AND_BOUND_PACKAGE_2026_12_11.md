# M08.5.4 — Phase 2C singleton IPI0 native acceptance and matched offline package

2026-12-11. Continues [exact PMU source and IRQ candidate](M08_5_4_PHASE2C_IRQ_FAST_PATH_2026_12_11.md), compared against the [accepted Phase 2B physical control](M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md).

## Independent native acceptance

Owner original original_control_phase2c_irq_native.tar.gz, 28843386 B SHA256 d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a. Safe unique regular/directory tar members; 27/27 ledger files match. Owner revision 9cd8955899ec9bbe409dd9b92ec46e7bc4dae3ed, exact 18/18 CI success; [actual PR real C/RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48850330031/job/150213719633) 1125 tests, 1124 pass and one inherited skip including five IRQ tests. Four archived source inputs match exact owner Git blob IDs. Nested optimized native original 27236004 B SHA b4f837b1a064eb7d6f398d8faef0c883cd2e255eb6f52724bd84fa41fdc1cb42, 71/71 ledger; nested capture 302566 B SHA 347aa7bfaf8efadd9743169644bf93cd634c4ad885a42770cb341e66c3e360eb, 159/159 ledger. All 155 captured manifest hashes recomputed and manifest bytes equal accepted optimized native manifest. Compile DB/cache and reviewed 1772 B config bytes match original. New manifest differs only at src/xpfw_interrupts.c, 87fac5ab29a629b4d5210646e710fe590bdc76ce4260a2a3fb46cdf2fb459323 -> e263eef7fce766df66a70736e8dc079c2bd4bbde8a572a1cd2676c52b7a07927. Exact source transform replay and actual host C differential repeated on the nested captured source: 8388608 ready snapshots plus one not-ready, PASS. No owner recapture or rebuild.

Actual Vitis 2025.2 compile log shows xpfw_interrupts.c.obj recompiled, link, successful build and exit=0; same -Os -flto profile, serial LTO warning only. Candidate equals observed ELF, 879420 B SHA 4148ed6a52f5ff7d8b1843cce5c6c6b9e0f81808edb4d47cf4fd61ff082839c7. Exact old ELF equals nested accepted candidate (879200 B, c6b37f2fd0fb144dae9cb44e6d6abf0ac64d8f8835da33b93eb19ea5c3ee860b). Independent ELF32 MicroBlaze program-header review:
- entry 0xffdc0050 unchanged;
- first LOAD 0xffdc0000 file 93076 B, mem 108812 B, flags7 (+56 file/+64 memory);
- second LOAD 0xffdda90c file2340 B, mem6436 B, flags6, end 0xffddc230;
- third LOAD 0xffddf6e0 file/mem1024 B, flags6 unchanged;
- all nonoverlapping, within [0xffdc0000,0xffde0000). Unique retained 443-word configuration at 0xffdd1e6c (old 0xffdd1e34), contents unchanged.

Independently matched all 17407 old and 17421 new distinct disassembly instruction words to actual file-backed ELF bytes. Original XPfw_InterruptHandler at 0xffdc4ee4 samples IRQ_PENDING then loops at 0xffdc4f60..0xffdc4f94 over 22 entries; candidate at 0xffdc4f24 tests exact singleton mask 0x00080000 at 0xffdc4f94..0xffdc4fa0. Singleton direct call at 0xffdc5058 targets XPfw_Ipi0Handler at 0xffdc3d0c, ACK at 0xffdc506c to original address 0xffd4003c with same mask, calls XPfw_PulseErrorInt at 0xffdc2294 from 0xffdc5070, then original-shaped epilogue. Mixed/unknown snapshots retain full table loop 0xffdc4fac..0xffdc4fe0 and same pulse; core-not-ready disables/acks as before. Original pulse was inlined, new pulse shared subroutine; not a claim of identical whole-ELF instruction bytes. No reduction in 96 exchanges/LIVE, no removal of readiness checks or original event handlers. This is meaningful native static path evidence, not a measured cycle or time improvement, not formal binary equivalence or universal continuous fault proof. Accept exact candidate for **offline binding only**. Singleton frequency unknown. Do not rebuild accepted PMU.

## New matched offline package gate

[Builder](../scripts/m08_application_control_phase2c_irq_pack.py) pins native receipt and exact Phase 2B physical original/package. Replays nested native config, source, build and LOAD gates, previous exact accepted package validator and all six persistent consumed guard identities. Reuses unchanged PL, FSBL, Linux, frozen TRAIN validation population and diagnostic effective TF-A sources. Only outer PMU digest changes; derive canonical binding/header from actual exact prior package. Rebuild BL31 solely for descriptor binding in a fresh clone; demand 10915 old/new instruction words, zero changed instructions, identical RW and RX exact except descriptor and same-size build timestamp, unchanged LOAD geometry. Derive runner only title and two payload rows (PMU ELF and BL31 RX); retain six staged DDR ranges totaling 6595204 B, unchanged other payloads and bit, Tcl syntax review. All authorization flags false. No physical launcher or guard created. No coalescing. New binding/header hashes not claimed until actual accepted prior package bytes replayed locally (prior physical/package originals are not present in this assistant's current upload). New native IRQ PMU itself already accepted for offline scope; no repeat Vitis build.

Four focused tests in [test_m08_application_control_phase2c_irq_pack.py](../tests/test_m08_application_control_phase2c_irq_pack.py): wrong native receipt refusal, exact binding-only change, RX unexpected-byte refusal, loader two-row restriction. Functional revision 09aa61779057e920cb9833ad190d4ba4069f7598; exact new CI check required, no native TF-A build by assistant. No physical release. Next independently inspect new package original, then decide distinct one-shot matched timing gate.

## Owner-local verification

Board off; stop on any mismatch or test failure, preserve failure receipt rather than rerun. Existing archives and all six guards must remain present.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2c_irq*.py' -v
# After exact new functional CI and focused tests pass:
command -v git make aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_phase2c_irq_pack_XXXXXXXX")"
python3 scripts/m08_application_control_phase2c_irq_pack.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2c_irq_pack.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected nine focused tests OK and M08_PHASE2C_IRQ_BOUND_PACKAGE_REVIEW_ONLY if actual build and gates succeed. Share new original_control_phase2c_irq_pack.tar.gz even if refused. No new physical release, no prior physical rerun, no PMU rebuild. The 49-exchange study remains rejected and all 96 exchanges remain mandatory. 

## 2026-12-14 — Package preflight refusal and provenance repair

Owner-supplied failed original `original_control_phase2c_irq_pack.tar.gz`, 686 bytes, SHA256 `f64c95ba0066636cc03031c1a4b5481565d9a58059f040c4d423f0fd7541b34b`. All four unique members safe; 2/2 ledger entries verified. Owner revision `93a87a621c3874119076f7354189bb774e2f7709`; status INCOMPLETE, error `package source drift tests/m08_application_control_phase2_test.c`. BL31 not built, no loader, no board access, no rebuild or release. Preserve the original refusal. This is a development/provenance integration defect, not an operator command error. The historical Phase 2B package validator correctly requires archived source bytes equal its owner revision, current Git and worktree; our Phase 2C extension had changed two historically pinned regression files in place. Both files were verified at accepted native owner 909c2b9a67adfd91db4973900e655cd437b343e4 and package owner 857fb45baa113b84a784d1afc27a562e85f6b5e1. Repair commit `c23082837c2c5e09ad4e630bed800070a4cb5a69` restores those exact historical Git blobs (C 7168194444bf15b9fb7de835f26ed2966ab7beef, Python d604b23807f74661827bb3b2575f34e4baf7bfc8), preserves expanded C transient fixture byte-for-byte as `tests/m08_application_control_phase2c_transient_test.c`, adds separately discovered `test_m08_application_control_phase2c_transient.py` with original 47/0 transient assertions and explicit immutable blob regression. Git comparison against Phase 2B physical owner f229f5e81916f009549363f6773d1501c4c5c0d2 now shows no modified existing code/test files (only roadmap and handoff). No gate relaxation or change to accepted firmware, native/package builders or historical evidence. Previous owner revision 18/18 workflows succeeded; repair exact CI initially running ([push real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49296043258), [PR real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49296052894)); owner package retry not run here. Run `python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2*.py' -v` after pulling repair and confirm both pinned and expanded regressions, then use the existing offline package command in a new exclusive directory once exact CI is green. No need to rebuild PMU or replay a physical test. This retry is justified because the first attempt stopped before native compilation. If refused again, preserve the new original and diagnose rather than repeat blindly.
