# M08.5 — fixed Linux handoff and exact FSBL/PMU comparison (source increment)

Starting HEAD 94fd7234f7b453860d921a461dfd34777ffdefd6, 18/18 checks successful. Prior native console and old active route receipts remain accepted, not repeated. All release/ARM/boot flags false.

## Actual pinned source review

At embeddedsw 145cea8fcf98268c8b163f732c181f008e887e53, FSBL xfsbl_misc_drivers.c blob 0033e5f1cf4cf65a302dde8453716403d9bac917 uses the 32-bit address of XPm_ConfigObject, initializes IPI/xilpm, invokes XPm_SetConfiguration and rejects a failed response. pm_api_sys.c b0753c72ba77daeaa8f359e202b78337c3aeb9e2 packs the unflagged API ID, pointer, five zero words and waits for the PMU response. This matches the existing first-config guard's unflagged requirement at source level; actual compiled IPI source/target mask and secure-flag configuration still need the generated BSP/compile inputs. pm_master.c 24bdec68e82ef4382af54510bfa80c32fa19bd8a assigns APU mask from IPI_PMU_0_IER_APU_MASK; master lookup tests intersection, not independently verified physical source equality. pm_config.c 95914d84f0139eb5e2f3f2ac44220cf79aafa444 initially permits APU/RPU0 base config, overlay perms zero; the existing patched dispatcher restricts first attempt to APU and latches even failure. Vendor load executes node initialization and forces down unusable nodes, so UART/clock dependencies must be checked. Do not claim old/new object or actual PMU BSP compatibility from these facts.

Vendor FSBL explicitly succeeds when PMU firmware is absent and can omit the call through compile-time branches. The new exact-blob patch candidate makes those paths fail (compile guard for xilpm/IPI; error on absent PMU); it is not applied to the accepted workspace/ELF. Vendor xfsbl_handoff.c c7e35c1de82f1e1896488d4432c89a2bd82a96ec skips PM init on master-only reset; warm reset is not authorized. FSBL failure/recovery path must be reviewed before any deployment. The collector writes the patch only for the exact native source blob.

## Concrete minimal BL33 candidate

Choose a fixed nonsecure EL2 Linux handoff, not general-purpose U-Boot (no command parser, storage, dynamic DT, PM calls or alternate owner). Pinned TF-A bl31_zynqmp_setup.c 65616e59927f6b83d409157a42ac93403be35fab default BL33 SPSR EL2 with exceptions masked; platform_def.h bf6ed58bba5115b3e9544bba90314276c7f6034f default entry 0x08000000. Non-JTAG uses FSBL handover, which remains to integrate; JTAG default is not a release route. New AArch64 assembly/link script emits one RX PT_LOAD at 0x08000000, checks EL2, A53 affinity 0, MMU/data cache off, little-endian, DT/Image magic; masks exceptions, invalidates I-cache, enters Image with x0 DT, x1–3 zero. Invalid entry spins without WFI or reset. No CSR, SMC or PM calls. No claim of timer/GIC/EL3 configuration or loader cache cleaning: those are preconditions, not proven by the shim. No physical execution.

Offline layout derives kernel entry from actual ARM64 Image header at 32 MiB aligned base and uses runtime image_size, not file length. Candidate DT 0x06000000, initrd 0x06200000, BL33 0x08000000, outside low BL31 and exact high DMA carveouts. These are proposed addresses; review full realized DT memory/reserved ranges and all ELF LOADs, loader placement/caches, EL2 system registers and the ARM64 ABI before packaging. The accepted DT is NOT edited: final /chosen linux,initrd-start/end, UART pinctrl dependency, safety paths and full memory validation remain required. No BOOT.BIN, BIF, bootgen, bitstream or board access.

## Owner evidence (no unchanged native builds)

New scripts/m08_m085_boot_integration_review.py finds the four exact accepted archive hashes in evidence root immediate subdirectories, verifies safe archive members and full ledgers, extracts exact old/new generated PM config and unified diff; captures relevant archived BSP/compile inputs and exact native FSBL call-site candidate if still available, plus actual FSBL/PMU readelf and BL33 cross-compile/link/disassembly. Archived BSP subset may be insufficient: next collect specific missing xipipsu driver configuration and PMU compile definitions from exact owner workspace, not a broad inventory. All outputs fresh with SHA ledger, including on failure. Old archives/workspaces unchanged. The runner intentionally does NOT declare PMU compatibility or boot acceptance; it requires subsequent independent review. Local regression tests cover malformed input and archive, exact FSBL patch guard and real cross assembly/link if available. Native GNU build pending owner receipt; exact CI pending.

```bash
cd "$HOME/Git/Thesis/Neuromorphic_Accelerator/v1"
BASE="$HOME/Thesis_Evidence/M08"
OUT=$(mktemp -d "$BASE/m08_m085_boot_integration_XXXXXXXX")
python3 scripts/m08_m085_boot_integration_review.py --evidence-root "$BASE" --out "$OUT"
ls -lh "$OUT/original_boot_integration_review.tar.gz"
```

Upload original archive even on failure. No board action. Next review exact config diff and PMU BSP/source mask; targeted changed firmware builds only; prove fan/thermal/watchdog fault path, safe single-owner full boot integration, real AFI/protection/EL3 provider, then final console-enabled active native timing. M08.5 ACTIVE; PR95 remains draft.
