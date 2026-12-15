# M08.5 — first-fault diagnostic PMU native build accepted offline (2026-12-01)

## Original owner evidence and source verification

Original owner archive: `~/Thesis_Evidence/M08/m08_m085_test3_first_fault_pmu_native_ri2kN93u/original_test3_first_fault_pmu_native.tar.gz`. Size **17631553 bytes**, SHA256 **f8446829550b2941efa90d79d25166ba2d1a828ea39624cd27a7ce9d1207243b**. Independently read original upload; 99 unique safe regular/directory members, 86 regular files including ledger, 85/85 SHA256 entries match. All 63 archived input Git blobs individually compared against tree 03590836e4dd2aeb8c82c86c36edd11884931c61 at owner revision **9b4c238e5a65ced711e3bd586f51b60c1e405c76**, 63/63 exact. Original nested failed physical archive 16385686B SHA c4c514db25788c7185383f10f484916997a5144d01c3c77981970d6757559cfe matches accepted failure. See [physical first error](M08_5_TEST3_PHYSICAL_FIRST_ERROR_2026_12_01.md). Original accepted Test3 PMU 876036B SHA 8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f matches nested accepted PMU build. Actual compile DB/cache and 1772-byte reviewed config equal prior accepted native receipt byte-for-byte.

Pinned vendor sources xpfw_error_manager.c 4c55fa5a9827369483dab1971d1b3e58243b9142 and xpfw_xpu.c a2c7a92c0f5bcefd094fbcabda61fa10c573aaa1, headers xpfw_error_manager.h 1d7a83dac7351708e66ffd6dd77c5de88ee8c276 and xpfw_events.h 4d969f6e7968e2dcefea837587cf2dc36028c4b2 independently matched actual Git blob identities. Replayed all three patch functions from archived source (matched committed script), 3/3 exact output bytes, added header equals committed input. Compared entire prior and new app hash manifests: exactly three C changes plus one header, no flag/BSP/other source change. Native prior macro record confirms PMU_GLOBAL_ERROR_STATUS_1_XMPU_MASK=0x03000000, XPU_INTR_DEBUG_PRINT_ENABLE_VAL=0; error bank1 DDR ECC bit0, OCM ECC bit1, LPD/FPD temp bits4/5, watchdog bits12/13, supply mask00ff0000, clocks04000000. Bank status is still unknown for the actual failure, not proven XPU.

| Changed native app input | New SHA256 |
| --- | --- |
| src/m085_test3_first_fault.h | 84ef1263a3378ded46375bab45572b00199888ce7d229a5e9f9fbd5023ec09a4 |
| src/xpfw_error_manager.c | 76cf9a0d7e7c7850e17a80e3290c2dd0cc0445fdace63ba28012e44788899cbf |
| src/xpfw_mod_pm.c | d23e0072844173ce4f9bd59b30a5d92bb5952f55c7b772d61d1e4b54e28dc3d9 |
| src/xpfw_xpu.c | 3223756b383fa20b467ce4e2ffaad976415b33c68a226316b581bbf5482d0b25 |

## Native build and executable

Result TEST3_FIRST_FAULT_PMU_NATIVE_BUILD_ONLY_PASS, profile TEST3_FIRST_FAULT_PMU_BUILD_ONLY; workspace_modified=true, pmu_built=true; arm_enabled, physical_release, boot_authorized, board_access all false. Actual Vitis 2025.2 SW build6295257, 3/3 changed object compile lines (xpfw_xpu.c, xpfw_error_manager.c, xpfw_mod_pm.c), actual link, explicit Build Finished successfully, M085_EXISTING_PATCHED_PMU_BUILD_RETURNED and final exit=0. Only serial LTO compilation warning, not an error. Text77960/data19176/bss19888 per log. No board operation.

`receipt/first_fault_pmufw.elf` equals `observed_pmufw.elf`: **882368B SHA a375af1a00b7df200492ff831d7c54db05d347eac39885c6512da1923ef2534e**. MicroBlaze ELF32 little-endian entry ff dc 00 50 (0xffdc0050); three PT_LOADs:
- 0xffdc0000, file0x16e7c, mem0x1ac2c, flags7;
- 0xffddac2c, file0x924, mem0x1924, flags6;
- 0xffddf6e0, file/mem0x400, flags6.
No overlap, all inside PMU RAM. Config at 0xffdd2154 in first file-backed LOAD, exact 1772B/443 words SHA 3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4. Actual native disassembly SHA f2d23e3a2b85f719924e2d01e803304f4f0e5113f2da306b8c90149df2cd8e9d; readelf SHA 6a851149778b2f362504c3a472a6085015ce55e0fd05ec8d49b3411221cd6864. Compared 17607 distinct listed file-backed instruction words to ELF bytes, zero mismatches (not full binary control-flow verification).

Linked diagnostic record M085Test3Fault.lto_priv.0 ffdd6f74 size44; lifetime ffdd6fa0 size16; CommonReady ffdd6fc4 and CommonFailed ffdd6fc8, ErrorLog ffdd6fb4, EmEventHandler ffdc4100, OverTempHandler ffdc5624, CheckFsblCompletion ffdc7ad4. Actual XPfw_CoreDispatchEvent.isra.0 ffdd0940: fault event/open stores ffdd0994/0998, original sticky invalidation ffdd09bc..09c8, original module handler call ffdd0a3c. XPfw_EmProcessError.isra.0 ffdd0568 reads bank1 ffd80530 / bank2 ffd80540, status/valid stores ffdd05e0/05e4 before original W1C ffdd05ec, original custom callback ffdd0654 and close ffdd06a0. XPfw_XpuIntrHandler ffdc28c0 actual nine-instance scan reads ISR ffdc28e4, gates on open/valid/event5/0x03000000, first-base/ISR stores ffdc29a8/ac, reads raw status1/status2 ffdc29b0/b8 and records, XPPU offset ff9cff00 at ffdc29d0/d8, all before branch to original ISR acknowledgment ffdc2958. Actual PmIpiHandler ffdc9738; failed LIVE delivery checks and sequence/page initialization ffdc9ba8..9ca8; original lifecycle state machine remains terminal. LTO inlining expected; absence of standalone hook symbols is not failure. No hardware event reproduced or physical readout verified yet.

CI actual owner revision 18/18 success, real RTL jobs 142851851439 and 142851777268 each 868 tests OK (1 skip); new 4/4 first-fault tests including portable C, patch anchor tests and native gate. Inventory job 142851849954 M08 868 tests OK (8 skipped), full 1754 OK (8 skipped). This acceptance is documentation only, no new code, build or physical authorization.

## Decision and limitations

**Accept the diagnostic PMU executable for the next offline BL31 integration. Do not rebuild it.** The previously failed Test3 pack and attempt guard remain immutable; no physical retry authorized. No evidence proves which ERROR_1 bank source fired. Memory-protection violation is a hypothesis, not a diagnosis. No completed page operation/capture or measured physical DDR count. Safety handlers retained, but native link does not demonstrate physical protection or atomicity with subsequent PL operations. First-fault recorder only captures the first nonzero XPU instance encountered by the original vendor scan; simultaneous errors, reset-before-response or absent/invalid records remain possible. No changes to protection, address or security policy based on event5 alone.

Next implement distinct diagnostic BL31 profile using accepted new PMU, fixed two-page readout and separate terminal-fault acceptance path. See [authoritative new handoff](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md). No new FPGA, PMU, FSBL or Linux build indicated at this boundary.
