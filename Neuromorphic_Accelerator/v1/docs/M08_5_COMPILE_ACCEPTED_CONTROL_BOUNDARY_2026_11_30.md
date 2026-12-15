# M08.5 — accepted kernel compilation and control-boundary refinement (2026-11-30)

## Accepted native compile (do not repeat)
Owner original_commission_compile.tar.gz (85831 bytes), SHA-256 3dfadd9e98fa8ac0229b2a66c5a41f074b463a8e4852e4ecd9e72efa9d980c40; ledger SHA 74c25e1a47624c1628511c13c141eacf2772a1a8d1033f2a48402065de99e95d. Independently checked safe unique file members, exact set and 18/18 SHA entries; 8/8 source Git blob hashes matched exact 18967097311596c063a6bb35441e6176ce9f8e12 (18/18 CI). Owner compile directory /home/ubuntu/m085_commission_compile_V9pJNJed, make exit 0, actual ELF64 little-endian AArch64 REL module 235496 bytes, SHA 8f665330c13b071c8d7fc85d5a274cda4b19319380529c87dc880cb8eac8e0ba, vermagic 6.8.0-1036-xilinx SMP preempt mod_unload modversions aarch64; no module alias. Independently inspected ELF symbol table: local m085_kr, m085_kw, m085_publish, m085_consume, m085_expired, m085_compile_adapter and session helpers retained, init_module present, no allocation/mapping/driver registration symbols. Exact kernel .config SHA d0937ab5ab55818252854b3b91d291148c89011e4e5d9f4e2cc134e4c3d9610f and Module.symvers SHA 860c5609e229079a4836ec694447b89c9aa8ac42c26c0f1f5672d859f8cd1de1 match accepted CPU-only run. GCC 13.3.0 same version, executable-name warning and missing vmlinux BTF warning only. No evidence of load/binding, MMIO, physical DMA or new board inference; build-only module init -EPERM. Preserve accepted binary and original evidence. No changes to kernel adapter in this increment.

## Transaction protection source candidate
Separate m08_m085_protected_axil_control.v and protected managed/top wrappers; original routed v6 immutable. Require exact AxPROT 3'b011 (nonsecure privileged data, bit 0 privileged, bit 1 nonsecure, bit 2 instruction) for CSR/work reads and writes, even CAP/version. This is a proposed policy for Linux A53 nonsecure privileged traffic, not a measurement of the actual HPM0/SmartConnect attributes. Arm AMBA AXI intro and AMD XAPP1353 AXI Permissions describe the bit semantics; actual live propagation not assumed.
- Capture AWPROT only when AW accepted; independent W arrival supported. Capture current external authority on both halves; clear recorded permission upon any sampled loss before commit. Commit requires both retained permissions, current external trust and the captured correct AWPROT. Wrong attributes or revoked pending writes return DECERR, never assert CSR/work write valid; denied reads return DECERR and zero, never assert CSR valid. Responses held until accepted. Existing legal write strobe/address/ABI checks unchanged. Existing conservative write embargo remains even for denied half writes; hostile or malformed traffic may cause availability loss/fault, not a new authorization. No promise of liveness under attack. New policy does not authenticate a kernel driver, and cannot distinguish an authorized kernel from another privileged master presenting the same attributes.
- All three independent authority inputs and initial-drain source remain mandatory, unchanged; no ties to constants, GPIO or unverified software. No postgrant physical seal, no new reset or freeing capability. No new timing result, physical BD or image. New testbench real v6 transport/neural suite, denied attributes all seven alternatives, AW/W arrival order and trust-loss/recovery before commit, denied RUN commands and reads, retained full oracle and fault cases. CI completed: exact latest code revision 3530be735f64ec6a757b8fde12835e6c4e617395 18/18; both actual Icarus jobs 729/729. Reset test corrected from downstream SLVERR to earlier DECERR with unchanged descriptor and bus checks; test-only follow-ups.
- Trusted computing base proposal for first experiment: trusted boot firmware, kernel and administrator, no untrusted modules or privileged memory/FPGA management access. Unprivileged callers excluded by OS and transaction gate; no claim against malicious root/firmware/other privileged bus masters. Confirm actual platform protections before adoption. AXI PROT alone cannot prove provenance. AMD XAPP1353 (https://docs.amd.com/r/en-US/xapp1353-pl-isolation/AXI-Permissions) and Arm AXI intro (https://documentation-service.arm.com/static/6800e9e95b1a8c5a27aa1a59) are reference semantics only.

## Live read-only inventory — accepted

**Owner capture completed; do not repeat.** See [accepted inventory and limitations](M08_5_AUTHORITY_INVENTORY_ACCEPTED_2026_11_30.md) and [current handoff](M08_5_NEXT_CHAT_HANDOFF_2026_11_30.md). 32/32 hashes, exact collector source, review replay PASS, 31 observed/7 unavailable. New boot instance; no driver bound, alternate access/management paths remain. Commands below retained as historical runbook only.
New scripts/m08_m085_platform_authority_inventory.py collects normal-user metadata on exact KV260 kernel: live DT hierarchy/properties and optional FDT, resource range, actual platform device/driver link, pool/no-map/consumer phandle, IOMMU group, relevant config lines/hash, /dev/mem etc mode/owner (never opened), lockdown/modules/kexec settings, FPGA manager state and flags, overlay/UIO/VFIO inventories, kernel boot ID. All observations/permission failures explicitly recorded. No /dev/mem opens, register reads, module/DT changes or allocation. No sudo; optional unreadable data is a blocker, not proof of absence. Reviewer validates new receipt SHA and source, never asserts authority. Tests use synthetic filesystem only and check missing vs zero-length properties and tampered receipt. Raw FDT/cmdline may contain board-specific data; evidence intended for private review, not public PR upload.

Next after real inventory: establish exact live HPM0/HP0 translation and access provenance (actual AFI/XMPU/XPPU policy if relevant, not inferred from DT), exclusive kernel resource and no privileged alternate path in chosen threat model, one-shot lifetime owner with nondevres retained device/mapping/allocation, verified cold recovery rather than fake drain. Real initial quiescence/reset sequencing remains unresolved. Prior CPU allocation proves same-device 32-bit DMA masks and 0x7fef0000 handle, NOT actual PL route; do not repeat accepted CPU experiment. No use of old 31-bit mask. Final physical BD and native timing/DRC still required, no repeat symbolic v6 run. No board programming, module loading, reboot, DT changes, MMIO or physical DMA authorized.

## Owner commands
```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_protected_control.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_platform_authority_inventory.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```
No Vivado, no new compile or board configuration. Normal-user inventory:
```bash
B=$(ssh ubuntu@10.42.0.135 'mktemp -d "$HOME/m085_authority_src_XXXXXXXX"')
scp scripts/m08_m085_platform_authority_inventory.py "ubuntu@10.42.0.135:$B/"
ssh ubuntu@10.42.0.135 "python3 -B '$B/m08_m085_platform_authority_inventory.py'"
```
Use exact M085_AUTHORITY_INVENTORY_DIR:
```bash
read -r -p 'Exact board inventory directory: ' C
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_authority_inventory_XXXXXXXX")
ssh ubuntu@10.42.0.135 "tar -czf - -C '$C' ." > "$A/original_authority_inventory.tar.gz"
sha256sum "$A/original_authority_inventory.tar.gz"
echo "$A/original_authority_inventory.tar.gz"
```
Upload archive privately. No merge.
