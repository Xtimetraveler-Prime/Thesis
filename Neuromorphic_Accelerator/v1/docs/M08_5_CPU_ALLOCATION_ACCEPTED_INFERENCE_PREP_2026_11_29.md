# M08.5 — verified CPU-only allocation and integrated inference preparation (2026-11-29)

> **Native diagnostic update:** the v1 workflow below failed before synthesis at parameter readback. Preserve it and use [the v2 fixed-literal correction](M08_5_FIXED_INTEGRATED_V2_CORRECTION_2026_11_29.md) for all new native route work. CPU allocation and inference source results remain accepted at their documented scopes.

## Actual owner evidence (accepted scope, do not repeat)

Original uploaded v2 native build archive SHA-256 8f31e79ba5c7f413efb329c5b56f0c8970e8cbaf72c5594e8c04690f26c0e395; 14/14 original ledger records, ledger SHA 121e746a3b9ebb73a515a6938805b9aed1ccc5ee124ba584f0827b069752b28c. Original v2 run archive SHA-256 3ad87e6d21b576202231957c8875cc77bb86d1c76aa65cfa376d7eeece685b94; 30/30 ledger records, ledger SHA 0c28d870cccccc55c938bbf071142195dc297631d30dcbb05a7b97a8de15404e. Both archives independently opened with safe unique normalized members, full ledger/file-set equality, actual AArch64 ELF64 REL module, exact source/kernel input pins, exact script blob comparison at ef2e888952a711b742c1f9474034a411a2d5f12b, actual compile and run reviewers replayed PASS. Independent original v1 failure gate replayed using the newly uploaded v2 pre-load dmesg and original v1 archive, PASS. No native module build or execution by assistant.

Actual module 364888 bytes SHA bacceeacfface52bc3ce9af4977ef6f03770cf93cca393e9856ac3f4c31491e3 in both archives, vermagic 6.8.0-1036-xilinx SMP preempt mod_unload modversions aarch64. Native build directory /home/ubuntu/m085_pool_check_v2_compile_sVX5RS5S. Both 32-bit masks succeeded; prior masks both 0xffffffff, iommu=0, preattached=0, mask_pointer=1, range_map=0, bus_limit=0. Exact direct translation and actual DMA handle 0x7fef0000; attached named m085-ddr-pool@7fef0000; full 65536B and 16384 CPU words pattern/clear verified; all 20 stages rc=0; registration/unload rc=0; final module_present=0, driver_bound=0, same accepted boot 46865bd2-87e5-4bee-b228-2bc961225d2e. Original v1 -EIO preserved, 31-bit mask explanation strongly corroborated but not retrospectively stage-proven.

**CPU-only exact-device allocation proof ACCEPTED.** The address is no longer a guess for this boot/device/API; still not proof of live HP0 AFI/PS route, protected HPM0 control, physical DDR transactions, retained lifetime or permission to program PL. The probe freed only never-exposed memory; future session must independently allocate and verify the exact handle, hold device/mapping/module/pool for the full powered session, no free after exposure. Do not rerun v1/v2, clear logs/latches, reboot, alter the DTB or program the board.

## New source work: enabled integrated route-only diagnostic

Separate scripts/m08_m085_fixed_integrated_bd.tcl, runner and read-only receipt reviewer use the now-observed base (0x7fef0000), ENABLE_RETAINED_SOURCE=1, the previous annotated fixed interface, actual PS HPM0/HP0 and separate SmartConnects, PL0 100MHz, original fan A12, unchanged bounded page engine and neural oracle. Four authority signals and operational reset are independent symbolic external ports, NOT constant-high trust, NOT actual board assignments. Startup retention POR and SmartConnect reset remain separate from symbolic operational reset; no claim of physical recovery or drain. Virtual 100 MHz I/O timing assumption is diagnostic only; unconstrained package pins/physical I/O are intentional blockers, not waived. The original quarantine image and OOC results are unchanged. Reports include synth/routed hierarchy register retention, native DRC/methodology/CDC/clock interaction, utilization, clocks, route status, register setup/hold slacks, realized BD, route-only DCP. Unused output counters can prune, so not final instrumented resource data. No bitstream/XSA creation, no physical programming. Native route might fail (including symbolic I/O placement, Vivado module-reference parameter/hierarchy handling, or timing); preserve original logs and reports, not a false PASS. Successful receipt means diagnostic provenance, not native signoff.

## New source work: inference control and capture path

Portable kernel-compatible C header kernel/m08_m085_inference_session.h implements one-shot ABI v1.2 sequencing without a production MMIO adapter. Exact CPU-observed handle/full pool, generation 1, CAP/ABI and fresh state/drain checks, input-only preparation, irreversibly ever_shared before the first descriptor write, exactly 25 LOAD/DISPATCH/SAVE triplets (edge bootstrap then 6 pages x 4 ticks), exact command count/status polling, bounded failure/no retry, capture after verified SAVE, STOP to embargo further work but no release or seal claim. Dispatch tick=0 matches original accepted source; page epoch taken from header. A future driver must provide protected exact-device read/write, actual DMA barriers, monotonic timeouts, staged capture and retain the real module/device/mapping allocation before invoking this core. No user-space device mapping, actual MMIO, or loadable driver added.

PC-only scripts/m08_m085_inference_capture.py creates 64KiB input pack (7 x 256B original M6NF/M6EG input slots plus zero tail; NO golden values). Independent reviewer compares 25 saved pages (6400B) against original M02/M03 oracle with exact header/immutable parameters/edge page and 512 numerical comparisons, including accumulated recurrent spike history; numerical match alone cannot prove physical provenance. Tests compile and execute real host C sequencing/fault cases and compare all 231 CSR writes (5 grant/descriptor, 225 work, 1 STOP) to actual fixed RTL accepted writes and capture real simulated DDR pages for independent review. Code-bearing commit `f97cda96ff694a5c4930046e8b170397b999c01a` independently verified 18/18 exact-SHA checks SUCCESS; actual branch source-and-real-RTL run 46322429849/job 141533411221 and PR integration run 46322434577/job 141533426550 (temporary merge checkout e612169) both 691 M08 tests PASS with real Icarus 12.0 and DTC 1.7.0. All 7 new tests PASS, including compiled C failure/lifetime cases and real RTL 231-write trace plus 25 saved-page/512-oracle replay. The C callbacks in the C test are synthetic; this is write-sequence cross-verification, not live co-simulation of a Linux driver or physical AXI reads. Tcl preflight is real Tcl with a deliberately stopped create_project stub, NOT native Vivado execution. No physical inference or native Vivado outcome claimed.

## Owner verification commands

Run on workstation (not board):
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_inference_session.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_fixed_integrated.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
```

Then run one new **offline enabled route diagnostic** (no board, no bitstream), after source tests pass:
```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_fixed_integrated_pc.sh
```
Expected fresh directory M085_FIXED_INTEGRATED_EVIDENCE_DIR=... and, on completed route, M085_FIXED_INTEGRATED_ROUTE_DIAGNOSTIC_NO_BITSTREAM_NO_BOARD and receipt-ready marker. Route status or slack may still fail signoff; report actual results. Capture original even if tool fails. Do not run previous accepted native builds.

```bash
read -r -p 'Exact M085_FIXED_INTEGRATED_EVIDENCE_DIR: ' D
[[ "$D" =~ ^$HOME/Thesis_Evidence/M08/m08_m085_fixed_integrated_[A-Za-z0-9_]+$ ]] || exit 2
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B scripts/m08_m085_fixed_integrated_review.py "$D"
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_fixed_integrated_archive_XXXXXXXX")
tar -czf "$A/original_fixed_integrated_route.tar.gz" --exclude='./project' -C "$D" .
sha256sum "$A/original_fixed_integrated_route.tar.gz"
printf 'Upload %s\n' "$A/original_fixed_integrated_route.tar.gz"
```

DCP may be large; if upload limit intervenes, supply original ledger and report/source snapshot/log subset without modifying original evidence. Preserve complete original DCP locally; state explicitly if subset.

## Next physical-release work

Use actual native timing and route evidence to refine the real integrated path, not accepted OOC reruns. In parallel implement the actual protected admission and retained owner adapter (kernel-only exclusive mapping and lifecycle, real PS/AFI control and aperture verification, post-SmartConnect monitoring and cold-empty/retained clock/reset proof). Symbolic authority cannot be connected to GPIO, VIO or arbitrary software registers for physical release. Check first powered-session lifetime under fault, retain mapping/device/module and block any teardown/reprogram; never rely on STOP/AXI B or local readback for freeing memory. Actual HP0 physical evidence requires independently reviewed release and first bounded known-pattern test before full inference. Then run original workload and compare each saved page, actual transaction evidence and timing. M08.5 ACTIVE; M08.4 accepted; M08.6–7/M09 remain planned.
