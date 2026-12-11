# M08.5 — Physical Test 2: secure CSR read returned sticky fault (2026-11-30 local / 2026-12-01 UTC)

## Original evidence and provenance
The owner supplied three archives at functional revision 8be6ae2e07402a68dbe82b030641023e17a848e8. Independently read as tar files without extracting/executing members; unique safe names, regular files/directories only.

| Original | Bytes | SHA256 | Integrity |
|---|---:|---|---|
| original_tfa_build_receipt.tar.gz | 305970 | 3b2dbced10031909065e450ac1986b812f445d3bd37f66328b03c0f7992d9e4e | 40/40 ledger, 64 members |
| original_csr_probe_pack.tar.gz | 2995823 | 3409566fa4974415697108c2b3d90cb49880d9bf9860155d108c8811274317ef | 27/27 ledger, 35 members |
| m08_m085_physical_csr_probe_RMywQLeW.tar.gz | 1809801 | 683b16a23c0a0c731df6b4451d8cd15a3927632aa8c5e94b33f67f0ee1a3e0c5 | 14 members, 12 files, no own ledger |

All 23 first-party input records (12 TF-A + 11 pack, 20 unique paths) match actual committed Git blob hashes. No extra regular files beyond ledgers in the two prepared receipts. TF-A pin Xilinx/arm-trusted-firmware 894ecd0737173617c91748dfbcfa1deca7971439. Archive includes 12 upstream files; platform_def.h blob bf6ed58bba5115b3e9544bba90314276c7f6034f matches recorded source pin; other 11 hashes match upstream.json. CI exact functional HEAD 18/18 success; actual jobs 142416963772 and 142416936993, Icarus12.0, 800 tests run / OK (skipped=1), 799 pass. No source tests rerun for this documentation-only review.

Native build profile VOLATILE_JTAG_CSR_PROBE, BUILD_ONLY_PASS, native build exit0, arm_enabled/physical_release false. ELF 626328B SHA256 67b9b7fb313f667b5451965c40b1ff5538935182b2325704d6abf2d8ffa717ff identical between both receipts. AArch64 EXEC entry0x1000; independently reconstructed both exact LOADs, including BSS/zero fill: RX [0x1000,0xd000) 49152B; RW [0xd000,0x20000) file13595B/runtime77824B. This confirms extra translation table capacity built and the secure status page actually accessible in this attempt. Native owner TF-A dir ~/Thesis_Evidence/M08/m08_m085_tfa_review_76O0psBR. Pack PHYSICAL_CSR_PROBE_PACK_PASS, all eight manifest hashes and actual bitstream hash independently matched. Parsed both FDTs and checked only /axi/m085@a4000000 status disabled -> okay, reservation table and boot CPU identical.

| Payload | Bytes | SHA256 |
|---|---:|---|
| m085_deny_diagnostic.bit | 7797837 | 74305e6965a49ecfa35b133144290eca570f06ff20d8b5be5a0208f2b22d00d1 |
| pmufw.elf | 867904 | 8956dc3f65799d1a3c43e6cca1dc14e1e6aa704a268b2b50d03d1827d255d697 |
| fsbl.elf | 416696 | 351dc18d8421e053a1ca5672f82d8e8886a4d284a56e4feaf1a03b028124f2ab |
| bl31_load0.bin @0x1000 | 49152 | 56238d00212f7da4708c4cc2cb6fec69fe1fbcd4f09afb6ae6d100d8af6cf91b |
| bl31_load1.bin @0xd000 | 77824 | c988993514133eb074795fd6b36d0061f192a24eee2bec44b2694f99fd4a517a |
| bl33_load0.bin @0x08000000 | 152 | e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb |
| linux_Image.bin @0x02000000 | 5242880 | 35ea781eb9cd2ec673b825e3a230d304b7caaf0ed5ca731eadd04ad8855aa7f3 |
| linux.dtb @0x06000000 | 46472 | 30f10b361fc5c5dba435fdeccad55e62f41cead38ea6ce2ce4c1fbfe97280fc3 |
| initramfs.cpio @0x06200000 | 3292 | e0fa7e34b89279a61083b576284461fb71738372f404ab7d72db27963f92af25 |

Physical session runner SHA256 309376e9a7c4051ba7db48e73a8d91ca36f6cb1aedf371491ccf5e117b25d7aa identical to pack. All six actual DDR readback files byte-identical to corresponding pack payloads, **5,419,772 bytes** this time (not prior Test 1's 5,403,392). Both 136-byte stage records identical SHA256 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242, exact M08W header, count1, BL33 0x08000000, flags0x10 and zero rest. This validates debugger staging only. Physical transcript 22:17:42 manifest check, 22:17:44 JTAG USER/POR0, 22:17:47 staging/FPGA program, 22:17:51 configured, 22:17:52 PCAP a0002fde, 22:18:09 readbacks complete/release once, 22:19:39 host timeout. No recorded target writes after release; no independent cooling or global isolation evidence. Do not rerun accepted Test 1 or repeat unchanged failed Test 2.

## Physical result (partial progress, not full Test 2 PASS)
Raw UART shows FSBL staging/final handoff, BL31 console/runtime, all ten PS readbacks match, GGS6 zero, PL_DONE asserted, XMPU3 ctrl8 poison00100000 lock1 ISR0, region0 start=end0x7fe, MID03ff0280, cfg7; all 15 remaining region configs8 (enable clear). These are the **pre-read** checks. Actual secure status read completes:
```
NOTICE: M085_CSR_PROBE EL3_BOOT BEGIN; ARM disabled
NOTICE: M085_CSR_READ_BEGIN a4001010
NOTICE: M085_CSR_READ_VALUE a4001010 00000046
ERROR: M085_CSR_PROBE EL3_BOOT FAILED status=00000046
PANIC in EL3.
```
Backtrace probe_once, EL3 0x3c30,0x4d08,0x502c,0x110c. This is deliberate software panic on unexpected word, not a timeout or observed external abort. Linux never starts in this session; no LINUX_CLAIM, ARM, descriptor, normal CSR, capture or PL DDR traffic demonstrated. UART reviewer INCOMPLETE_OR_FAILED; XSDB timed out waiting for Linux idle despite error text; review and improve prompt fault recognition (including actual UART CR/LF and log buffering) in next changed runner. Do not conflate host timeout with AXI timeout. In m085_csr_probe.h the return expression short circuits post-status checks on mismatch; post-read policy verification **not reached**. Neither XMPU ISR0 nor debugger memory verify proves HP0 transport or hidden drain. Valid nonzero capability word strongly supports an accepted HPM0 secure read and matching filter/shape, not independently sampled exact AxUSER/PROT values or all control attributes.

## Exact status interpretation and investigation
From m08_m085_secure_authority.v status concatenation: bit6 exposure-status capability=1, bit5 publication_seen=0, bit4 generation_seen=0, bit3 initial_ack=0, bit2 fault=1, bit1 consumed=1, bit0 authority_live=0. Expected 0x40, observed 0x46. This is fail-closed retained history. Do NOT accept 0x46 as idle, clear the fault, relax the check, pulse retention reset, reprogram/retry within powered session, or force ARM.
- Source unsafe_now is source_fault OR downstream_fault OR unexpected_generation OR (operational_seen && !operational_resetn) OR (!generation_seen && active_generation==0 && !zero_cuts); zero_cuts requires both quiet and both 160-bit counts zero. On any unsafe_now, latch consumed/fault, clear armed. Fault status alone cannot distinguish source.
- Leading hypothesis (not proven): actual FSBL/PL configuration and final isolation/reset release order makes PS pl_resetn0 temporarily fall after the PL observer sees it high; fabric POR releases after 256 PL-clock edges, observer independently synchronizes and records sticky fault after first high. Another plausible cause: early orphan B/R valid, stalled/illegal transaction or nonzero counts at the observed HP0 boundary, generation or source fault. No physical witness of exact cause in uploaded archive. Do not rewrite reset semantics based solely on this hypothesis.
- Read actual m08_m085_ps_reset_observe.v, rtl/m08_d3c_fabric_por.v, m08_m085_hpm_control_candidate.v (HP observer local_reset=authority_consumed && !resetn), m08_m085_protected_managed_candidate.v (source reset gated by session_seen/active_generation), m08_m085_axi_retained_observer.v, m08_m085_axi128_local_capture_engine.v and native active wrapper. Existing test_actual_native_route_top_apu_class_inference drives operational_ok directly, not complete native POR+observer+FSBL startup ordering. Audit actual generated PS init and exact patched FSBL handoff/PL_DONE/PCAP/isolation/reset timeline; reproduce relevant waveform(s) in real Icarus. If needed add narrow nonmutating sticky first-cause status or ILA observation with strict same secure master filter, no command/authority path. Prefer concrete fix plus targeted instrumentation when cause established; avoid extra native route/boot just to ask broad inventory. Any RTL change requires new exact active native timing/DRC/CDC/bitstream provenance and reviewed fresh cold diagnostic. Keep original bitstream/receipts immutable. No changes to status expectation or gate closure merely to get Linux boot.
- Correct next test acceptance: boot probe 0x40 and all pre/post checks, Linux owner CLAIM actually reached (identity passes before SMC) and second 0x40, refusal and no capture/idle, no unauthorized exposure. Only then develop reviewed bounded provider and physical HP0 commissioning. If user chooses controlled lab JTAG threat model distinguish functionality from production isolation; no unapproved relaxation. 

See [authoritative handoff](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md). M08.5 remains ACTIVE; no merge, functional changes or new powered operation in this review.
