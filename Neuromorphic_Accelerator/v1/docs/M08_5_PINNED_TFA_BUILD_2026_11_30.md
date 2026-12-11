# M08.5 — concrete pinned TF-A integration, offline build only

Base b268f3fb15319cf73bde2a54c84be3d2b6dd8d88: exact CI 18/18, both real RTL 744/744. No new explicit owner replay. Owner approved and executed exact hashed installed status command: utilities both OK, A/B bootable, requested/last booted A, manufacturing XilinxSom_QspiImage-k26-v2.1-06140636, both K26-BootFW-01.02-06140626. Stock metadata investigation CLOSED; no further stock inventory, raw flash dump, privilege requests or update. Component source/build provenance not established by this status.

## Actual build baseline
Choose AMD 2025.2 family to match owner Vivado. Not the installed stock 1.02 image. Exact source refs verified through upstream GitHub tag/commit API:
- TF-A [xlnx_rebase_v2.12_2025.2](https://github.com/Xilinx/arm-trusted-firmware/tree/894ecd0737173617c91748dfbcfa1deca7971439), signed annotated tag 885fbb933e47147b3b2f97880ca427918d7845c8 (GitHub verification valid), commit 894ecd0737173617c91748dfbcfa1deca7971439.
- FSBL/PMUFW [embeddedsw xilinx_v2025.2](https://github.com/Xilinx/embeddedsw/tree/145cea8fcf98268c8b163f732c181f008e887e53), commit 145cea8fcf98268c8b163f732c181f008e887e53.
- U-Boot [xlnx_rebase_v2025.01_2025.2](https://github.com/Xilinx/u-boot-xlnx/tree/5e0d8abc7e092b62a5de17aa7aadfad7af5f0f59), commit 5e0d8abc7e092b62a5de17aa7aadfad7af5f0f59.
- Candidate Linux [xlnx_rebase_v6.12_LTS_2025.2](https://github.com/Xilinx/linux-xlnx/tree/31626ef92ff11f9d3dee01926720572666fcc65a), commit 31626ef92ff11f9d3dee01926720572666fcc65a; not a selected final kernel/config. Prior accepted Ubuntu 6.8.0-1036-xilinx native module compile remains evidence only for that kernel, not binary compatibility with new one. New built-in owner requires native build on selected target.

## Implemented real source integration
Read pinned platform.mk, custom_svc.h, sip_svc_setup.c, standard dispatcher, plat_psci.c, zynqmp_pm_svc_main.c, pm_defs.h, BL31 setup and AArch64 runtime assembly. The AMD custom hook actually registers SOC_SIP_SVC64_CUSTOM (0xC2002000) via existing SiP runtime descriptor; no guessed FID. AArch64 runtime dispatch is assembly, so do not patch only common/runtime_svc.c (AArch32). The offline runner patches the actual ZynqMP SiP handler and standard PSCI dispatch from exact Git blobs, each anchor exactly once; uses CUSTOM_PKG_PATH make hook. No upstream source vendoring.

New firmware/tfa2025_2:
- custom_pkg.mk, m085_custom_svc.c: actual TF-A ABI signature, private static spinlock and service instance, accepts exact SMC64 FID, NS flags from handler, op 1..5 and reserved x4=0; passes exact x2/x3 to existing portable service. SMC32 rejected, no arbitrary address/MMIO. **All platform callbacks deliberately refuse**: no secure mapping, no cold/route attestation, no ARM; no runtime flag enabling it.
- m085_lifecycle_policy.h and dispatcher patches: immutable from first SMC (no claim/PM race window). PM FIDs deny by default except exact 32/64-bit API version and trustzone version, all IPI proxy calls rejected before forwarding. API version enables callback IRQ in existing TF-A, not a PMU mutation call; audit callback path before boot. PSCI deny except version, affinity info, features of allowed FIDs. CPU_ON/OFF, suspend, reset/reset2, off, unknown and alternate FIDs denied before dispatch. Policy applies even to secure caller PM/PSCI; custom service accepts only NS. Deliberately restrictive single-core research baseline, not bootable stock-Linux or tested U-Boot policy. No post-claim unlocking, no async request already issued through these guarded dispatchers. Not universal lifecycle enforcement: internal TF-A PM setup, secure services outside these two dispatchers, PMU direct IPI, error/reset/watchdog, direct MMIO, clock/reset and physical power remain separate. Do not disable independent thermal/fault safety to make this pass; a fault requires retained/no reuse and verified cold recovery. A policy that boots Linux must be derived from exact static boot configuration, not blanket allow arbitrary management APIs.
- Host C test enumerates 262144 FID encodings and custom dispatch validation, Python deterministic patch checks, build-only guard; CI does not compile TF-A natively. No new kernel/RTL change.

## Remaining actual lifecycle acceptance matrix (no more stock probing)

| Gate | Concrete closure evidence |
| --- | --- |
| Actual BL31 binding | Original offline build receipt from scripts/m08_m085_build_tfa_review.py, exact pinned Git/source blobs, patched dispatcher, tool versions, ELF/map and readelf. Review real compile or failure. Build-only intentionally cannot arm. |
| PMU/FSBL lifecycle | Pinned embeddedsw source, generated PS config/SDT/XSA, PMU configuration object, PMU native compile flags and ELF; exact startup, direct IPI rights, error policy, watchdog and recovery. Inspect xpfw_mod_pm.c (9f6e157498326b215a8549c3ff3f222fcc368435), pm_core.c (381e9f9e199e1f95f1eb908d64679a93cd950dde), xpfw_config.h (e782d54cf3a14d66bf24d7347c14e5aa70066305), xpfw_mod_em.c (4a7c17cfa356eb7a61a4454975ad0bb8e845d121), xpfw_mod_wdt.c (4892b06a67cc469e31611324c9c7e606a23bb935). PmIpiHandler directly receives requests; PMU WFI/wake handlers, reset/MMIO/clock/FPGA APIs, error manager and WDT may bypass BL31. Default SWDT_EM_ACTION can be system reset even with recovery disabled. Compile-time settings alone insufficient; verify actual PS register/reset paths and recovery after genuine power removal. |
| Fixed PS/PL configuration | Existing v6 generated psu_init C/Tcl, PS XCI/BD and realized Tcl collected as reference only, not live proof. Native direct HPM0/HP0 interface metadata/sidebands, physical PL0/reset/AFI, no unverified master enable, pinned new XSA. Separate cold-only retention reset and operational fault; no warm boot/reprogram as cold proof. |
| OS/boot ownership | Dedicated static boot image, explicit BIF/FSBL/PMUFW/BL31/U-Boot/bit/DT/kernel source and hashes, no dynamic overlay, FPGA-manager, raw MMIO, UIO/VFIO, module/kexec/unbind/suspend/reboot paths; trusted kernel/admin policy, independent cold restart plan preserving golden QSPI/recovery. Choose compatible single-core static clock/domain policy and actual built-in driver. Never deploy this restrictive build-only BL31 as-is. |
| Real provider | Replace refusal hooks with reviewed platform lock/live + fixed secure CSR mapping and ordered read/write, genuine cold/quiet preconditions, exact physical attributes and immutable lifecycle protections. Wire Linux private gate to exact custom SMC ABI; test success/fault native and ensure no stale authorization. No test by raw MMIO or blind CAP read. |
| Physical release | New real native BD, positive unwaived timing/DRC/CDC, bitstream/boot provenance, separate approval for bounded commissioning only. No reroute v1–v6, no programming before review. |

**Parallelize preparation**: owner runs one PC-only native TF-A compilation and v6 reference capture. No further board commands required. Next development uses the receipt to implement/review PMU/FSBL and real platform callbacks and build the actual direct PS/PL BD when independent gates are met. Avoid adding more portable state machines; focus on native integration and physical prerequisites. If deadline demands earlier physical data, consider a separately approved dedicated bare-metal single-owner commissioning experiment as an alternative, not equivalent to matched Linux inference; do not silently change research conditions or bypass cold/DDR safety.

## Owner offline build

After pulling exact branch and running new targeted regression, on PC:
```bash
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v aarch64-linux-gnu-gcc
command -v aarch64-linux-gnu-readelf
cd "$HOME/Git/Thesis/Neuromorphic_Accelerator/v1"
OUT=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_tfa_review_XXXXXXXX")
python3 scripts/m08_m085_build_tfa_review.py --out "$OUT" \
  --ps-reference "$HOME/Thesis_Evidence/M08/m08_m085_staged_admission_integrated_v6_20261130T035629Z_z0EuKuit"
```
If compiler absent, use installed AArch64 GNU toolchain via --cross /absolute/prefix/aarch64-linux-gnu- or install PC-only gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu with owner choice. No automatic installs. Runner captures original receipt even on failure, no rerun in same directory, clone exact tag then verify commit and seven source blobs, compare first-party exact Git bytes, snapshot original and patched sources and logs, make -j2 fixed DEBUG=1 PLAT=zynqmp SPD=none ZYNQMP_WDT_RESTART=0, BL31 only; no bootgen or BOOT.BIN. Upload OUT/original_tfa_build_receipt.tar.gz even on error. No compile claimed in agent environment. Existing v6 reference is historical only. New GitHub CI/owner results separate. All physical gates false, M08.5 ACTIVE.
