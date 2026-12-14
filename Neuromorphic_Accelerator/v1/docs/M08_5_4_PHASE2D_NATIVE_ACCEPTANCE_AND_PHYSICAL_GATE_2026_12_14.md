# M08.5.4 — Phase 2D.1 fixed-route A53 native acceptance and matched physical gate

2026-12-14. Continues [Phase 2D source/native gate](M08_5_4_PHASE2D_FIXED_ROUTE_POLLING_2026_12_14.md) from [Phase 2C matched physical baseline](M08_5_4_PHASE2C_IRQ_PHYSICAL_ACCEPTANCE_2026_12_14.md). No new physical result; no prior native or physical repeat.

## Independent native acceptance

Owner original `~/Thesis_Evidence/M08/m08_control_phase2d_bl31_nkbvkkEh/original_control_phase2d_bl31.tar.gz`, 77913512 B, SHA256 66681e6862c6537493006fd7a96a7fd6a7056f3ddd7f4f147015449d6058b71a. Actual safe archive scan 290 members, 245/245 ledger entries verified, ledger SHA 4ef16ae2b8da6502e7c06248475c63d8d8656b025158a93b6faf2d9aa6059e20. Exact owner 9b92478e55a5ddc423ef5a858217958148f9e0a7: 18/18 CI success, [PR real C/RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49303114220/job/151700394182) 1141 tests, 1140 pass/one inherited skip, all six Phase 2D source/native tests pass. Independently reopened nested accepted IRQ package (SHA b2fc5b9a54e8c779c1d9ae9a52c275bcd7d0fdeac3478a712eb5b8cd98f31c0b), 248/248 ledger verified. All 163 previously archived input bytes unchanged, all six additional Git blob hashes verified at exact owner revision; 169 total inputs. Six earlier guards byte-identical to nested package, seventh guard SHA fafc7826361df7e01ceb16d312acb99442680ccb513b955f0458072e80254a77. Phase 2C physical original itself not supplied in this turn; owner preflight requires exact prior physical original and persistent guard revalidation.

Upstream files identical; effective source set unchanged except `plat/xilinx/common/pm_service/pm_ipi.c` (99f578d9bb788d010daef2dbb4e34cd835eb6a3cba7b9c3d7562211eb382b51a -> 38b1b4a050ed549bb7626a6cca05fdc064be722898231d1b77c208c59df6d5f0). Independently replayed exact archived source transform and compiled actual pinned vendor function plus candidate helper, 69634 cases PASS with both ordered reads and same decision. Actual archived mmio.h implements read with volatile uint32_t dereference. Native build log actual compile/link success, exit0, GCC 13.3.0. ELF 666960 B SHA 5daf6ba52ac1d9b77892359361e52ba76a94d27c0f8a074a2857f268524a8201.

Actual ELF64 AArch64 entry 0x1000 unchanged. Independent raw PT_LOAD extraction: RX 0x1000 flags5 61440 file/memory B SHA 81974d1c6d5e52399ad023b22ba65de867cc4aedbd5a7e89353651032d442614; RW 0x10000 flags6 13595 file B, 126976 memory B SHA c7ba02ef535065fa195c5d274cf22b00c3b23cfa7c62553fdee5fd35264e4fc0, byte-identical prior. Actual binding/header/layout identical, descriptor at 0xd320 and 192-byte boot table at 0xd230 each exactly once. Old/new distinct instruction words 10915/10919 independently matched to file-backed ELF; recomputed 3028 address-keyed deltas exactly match archived differences (includes relocation, not 3028 separately intended functional changes). Exact fixed exchange function remains at 0x898c, grows 172->176 words; generic status calls at old 0x8a98 and 0x8b38 gone. New pre-send path at 0x8a90..0x8aa0 constructs 0xff300004, loads OBR and ISR at +12, tests bit16. New loop at 0x8b30..0x8b4c uses direct OBR/ISR loads (0x8b40/0x8b48), tests OBR bit16; pending branch 0x8bf4..0x8c00 checks counter delta vs freq/10 and loops back, timeout still goes to panic. Core0/request/frequency/buffer checks, lock get at 0x8a8c, send call at 0x8ad4, barriers at 0x8ac4/0x8ae8/0x8b8c, response words and lock release at 0x8bc0 retained. Same source response validation and observation policy; no read removed. Static native review, not formal binary equivalence or measured latency. Accept exact BL31 for matched package derivation only.

## Derived package and physical gate

Only `bl31_load0.bin` changes among eight payloads. Independently reproduced exact title and one payload row substitution on accepted Tcl runner. New runner SHA 9d7ae54086519a8358ae0b9f4275235e86dc8ac3e29de6c60cf7f42b15254be9; derived manifest SHA 3073be448634bc8793a5d1f2255d7d3a9d6d6025419a4cd40be42d4473240bd6 (JSON indent2/newline, native owner revision). Actual definitions-only local tclsh PASS, never called m085_run or target operations. Same binding digest 8c188cb3bf3aaad572fcbd43927b59b46df8df369bfab848d15c7255f716a9dd, same seven other payloads/bit/DT, six staged DDR spans 6595204 bytes. New launcher [phase2d_physical](../scripts/m08_application_control_phase2d_physical.py) pins exact native original, independently reviewed ELF/source/instruction delta, derived runner/manifest, prior physical/package and seven guards, 169 historical inputs plus committed new launcher/test. Uses same cold one-shot host UART/PTY, DDR readbacks, capture numerical and timing review; distinct eighth guard keyed to native hash. Five [focused tests](../tests/test_m08_application_control_phase2d_physical.py) cover wrong original, exclusive distinct guard, source extent refusal, single changed payload/refusal of PMU/RW drift, seventh guard missing/changed/immutable prior mapping. Functional revision 5abfde4dec588211ab06be0adb69b5632490ac22; [push real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49304564786) and [PR real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49304578077) initially pending. No board access by assistant. No additional native build or separate loader-build step needed: exact deterministic derivation in preflight and session.

Matched baseline Phase 2C mean 245.403337 ms, median 245.387064, P95 245.696607, throughput 4.074892 images/s, inclusive IPI 22.691480 us/exchange, 96 exchanges/LIVE, 109 service LIVE/image, 10715136 service exchanges; pending ~198.220 ms/image, transport ~39.224 ms/image. Require same frozen TRAIN validation pool, counts/predictions, service boundary/instrumentation, no warning; compare inclusive and pending costs, not remote PMU compute alone. No native/physical latency inferred from source or instruction count. Phase 2D.2 unused ISR read elimination and fixed-route message transport study deferred until measured Phase 2D.1. No 49-exchange deployment or general lifetime proof.

## Owner-local commands

Board off; exact new CI green and focused tests pass. Preserve all originals/guards.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2d*.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_m085_startup_physical_session.py --check-xsdb
python3 scripts/m08_application_control_phase2d_physical.py --verify-only
```

Expected eleven tests OK (six earlier plus five new), offline XSDB smoke PASS and NPS1_TRACK_A_FULL1024_PHASE2D_FIXED_ROUTE_EXACT_PACKAGE_OFFLINE_PASS. Stop on any refusal. Only after gates pass, cold JTAG mode with jumper changes while unpowered, exclusive UART, functioning cooling and supervision. Power on for the new one-shot only.

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_phase2d_physical_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d_physical.py --run-phase2d-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2d_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
cat "$OUT/receipt/control_snapshot_review.json"
echo "$OUT"
```

Expected NPS1_TRACK_A_FULL1024_PHASE2D_FIXED_ROUTE_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Power off on completion/fault/hang/cooling issue; no post-release debugger, retry, guard removal or older run. Upload new physical original even on failure, or terminal refusal if no receipt. Next independent numerical/timing review, then select subsequent optimization from measured costs.
