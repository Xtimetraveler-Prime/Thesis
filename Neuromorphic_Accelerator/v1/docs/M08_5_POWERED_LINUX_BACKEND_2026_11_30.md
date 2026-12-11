# M08.5 — powered-session Linux backend (build only) and platform authority audit

Continuation on existing draft PR #95. Owner independently reports all local commands for d0405c2689d85740d1608d14a537356235889169 PASS; exact prior SHA CI now 18/18 successful, both real source/RTL jobs 731/731. No accepted experiments repeated. No deployment or board action in this increment. All physical authority/release flags false.

## Concrete code increment

New kernel/m08_m085_powered_linux_backend.h implements real Linux acquisition/cleanup and ordered MMIO callbacks for the previously owner-verified portable singleton/commissioning wrapper. kernel/m08_m085_powered_build_only.c is a separate unreachable native compilation target, static private singleton with mutex_trylock, no probe/registration/exports/alias/user entry, module init always returns -EPERM. The accepted CPU-only pool probe and earlier commissioning module are unchanged. Do not install or load either candidate. The new code does not supply a platform lifecycle/secure firmware provider; that private interface has no implementation or caller, and the build-only module cannot enter the acquisition sequence.

| Stage | Actual backend operations |
|---|---|
| Lifecycle | Private claim/live hooks, independently sourced continuity required; no stock-platform provider. |
| Device | Exact machine, available static OF node/new compatible, expected bound driver, registered device; exact single translated resource, sole consumer of exact dedicated pool (including disabled nodes), no-map, not reusable/default, no preattachment or IOMMU, actual noncoherent device, no dma_range_map for selected direct identity mapping, runtime PM disabled; check translation at both ends and bus limit; get_device plus OF node ref. |
| CSR | Nondevres request_mem_region then ioremap; no read or write until owner authorizes. |
| Masks | Separate dma_set_mask and dma_set_coherent_mask, exact 32-bit readback. A partial failure must restore both original masks and verify; uncertain restoration retains. |
| Pool | of_reserved_mem_device_init_by_idx then confirm actual dev->dma_mem. A success without attachment or error with attachment is uncertain; no general allocator fallback. |
| Allocation | Whole 64 KiB dma_alloc_coherent with original handle retained for exact free before exposure only. Validated handle equals 0x7fef0000. |
| Authority | Private arm requires valid actual handle and size. A failure after possible arm is uncertain; retain. No SMC invocation, inferred grant, arbitrary user flag or constant-high authority. |

Real backend has a separate held-resource ledger. Release must be the next reverse stage; it refuses any cleanup if the portable owner or commissioning adapter has ever marked exposure, if ownership is uncertain or continuity fails. Pre-exposure armed cleanup first requires independently confirmed revocation with no publication; if revoke fails, no allocation free. Post-exposure success/fault retains all resources; no retry, no warm reset/regrant. Check actual driver/node/masks/attachment/runtime PM and private lifecycle at subsequent operations. MMIO uses readl/writel, independently restricted to bounded commissioning offsets/values and owner/adapter state; DMA barriers and provisional 5 s deadline. A deadline cannot abort stalled MMIO. The future bound driver must preserve device/domain and backend lifetime and cannot return probe failure after possible exposure. Mutex serialization and C checks do not stop external firmware/driver-core teardown. All callbacks are private trusted code, not a security boundary; no production implementation exists yet.

New genuine host C test compiles the actual backend with explicitly simulated kernel API definitions and injected errors. 43 scenarios cover exact device/resource/pool validation, partial mask failure and rollback, success without attachment, allocation/handle failures, uncertain claim/arm, failed revocation, detach failure, exact reverse cleanup, and no free after exposure even if attachment/mask/authority changes. Also exercise unchanged commissioning pre-exposure CAP failure and enforce independent MMIO allowlist. Python tests check no activation path and compile runner source/shell syntax. Mock APIs are not actual Linux allocation or native compile evidence. CI and owner replay separate.

## Platform authority feasibility (public documentation, not live board proof)

- AMD UG1085 [HPM high-performance interfaces](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/High-Performance-PS-to-PL-AXI-Interfaces) identifies CPUs, DMAs, PCIe as possible HPM initiators and PS master ID carried in AxUSER. [Functional description](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/Functional-Description) distinguishes 40-bit PS HPM address and 49-bit HP noncoherent PL-to-PS path. Therefore HPM0 itself is not an APU authentication boundary.
- AMD XAPP1353 [SmartConnect](https://docs.amd.com/r/en-US/xapp1353-pl-isolation/AXI-SmartConnect) and [region master registers](https://docs.amd.com/r/en-US/xapp1353-pl-isolation/Rxx_MASTERS-Region-Masters-Register) explicitly retain full AXI and AxUSER for master attribution. For both the normal control and secure authority ranges, require a full AXI master-ID filter *before* the 128-to-32 AXI-Lite conversion. Selected candidate: an independently reviewed full-AXI filter (XMPU_PL reference or compatible first-party logic); exact master ID/bit mapping, IP license/availability, fail-closed policy initialization and live HPM AxPROT propagation require actual boot/PS configuration evidence. No guessed ID constant. Secure data PROT=001 for separate proposed 0xa4001000 range, nonsecure privileged data PROT=011 for 0xa4000000; neither value alone authenticates Linux owner. Use only trusted APU route, deny other PS masters and aliases; secure firmware must also own arm/lifecycle service.
- TF-A [ZynqMP platform v2.12](https://trustedfirmware-a.readthedocs.io/en/v2.12.0/plat/xilinx-zynqmp.html) documents EL3 and an optional custom SiP service hook, not proof installed KV260 firmware implements one. Choose a fixed-purpose custom service only after exact TF-A/PMUFW/FSBL/boot image review, with no arbitrary address/MMIO proxy, no guessed SMC ID and no generic firmware call from userspace. Service must verify actual boot identity and prevent warm reset/clock/power/reconfig for armed session, including PMU-mediated paths. Current OS inventory cannot establish this.
- AMD PG247 [Resets](https://docs.amd.com/r/en-US/pg247-smartconnect/Resets) requires concurrent reset of devices attached to SmartConnect. Do not reset retained engine/observer or either SmartConnect during armed session. Cold-init reset must be coordinated across actual PS/PL interfaces, synchronized with clocks, and establish no previous transactions. Existing v6 fabric POR is not proof. STOP/fault only admission/poison; no physical release ACK.
- Linux v6.8 [coherent allocation code](https://github.com/torvalds/linux/blob/v6.8/kernel/dma/coherent.c) explains actual per-device coherent allocation and the need to check attachment independently: reserved memory initialization can return zero despite ignored assignment result. [DMA guide](https://docs.kernel.org/6.8/core-api/dma-api-howto.html) distinguishes CPU physical and device bus addresses. Exact Xilinx kernel headers/module symbol table are a separate build gate.

**Next specific platform evidence**: original boot image provenance (FSBL, PMUFW, TF-A, U-Boot, DTB, XSA/PS initialization config from exact build; versions/hashes and full-AXI master-ID wiring plus reset sources). Use private owner PC artifacts first, no need to repeat accepted normal-user inventory or read live accelerator registers. If missing, explicitly record missing; a targeted new read-only collection may follow separate owner approval. Need exact TF-A/PMUFW sources/config and restricted lifecycle image before implementing real firmware gate, bound driver or final top. Current stock boot is not eligible. No more symbolic route attempts.

## Verification on PC

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_powered_linux_backend.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_powered_owner.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
```

## NEW native compile only (normal user; distinct from accepted earlier module)

The new kernel code warrants one actual native compilation. The previously accepted commissioning .ko is unchanged; no need to rebuild it. From project root on the owner PC, with stock board running and its SSH identity already verified:

```bash
B=$(ssh -o StrictHostKeyChecking=yes ubuntu@10.42.0.135 'mktemp -d "$HOME/m085_powered_src_XXXXXXXX"')
scp -o StrictHostKeyChecking=yes kernel/{Kbuild.powered,m08_m085_powered_build_only.c,m08_m085_powered_linux_backend.h,m08_m085_powered_owner.h,m08_m085_powered_commission.h,m08_m085_commission_adapter.h,m08_m085_commission_session.h,m08_m085_inference_session.h,m08_m085_reserved_pool_contract.h,m08_m085_dma_contract.h,compile_m08_m085_powered_board.sh} "ubuntu@10.42.0.135:$B/"
ssh -o StrictHostKeyChecking=yes ubuntu@10.42.0.135 "bash '$B/compile_m08_m085_powered_board.sh'"
```

Record exact M085_POWERED_COMPILE_EVIDENCE_DIR emitted on board. Preserve original failure as well as success. No module load, binding, new allocation, MMIO, reboot, DT edit, FPGA programming or sudo. Transfer original evidence using exact fresh directory only (not source directory), without build scratch:

```bash
read -r -p 'Exact M085_POWERED_COMPILE_EVIDENCE_DIR: ' C
if [[ "$C" =~ ^/home/ubuntu/m085_powered_compile_[A-Za-z0-9]{8}$ ]]; then
  A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_powered_compile_XXXXXXXX")
  if ssh -T -o StrictHostKeyChecking=yes ubuntu@10.42.0.135 "tar --exclude='./build' -czf - -C '$C' ." > "$A/original_powered_compile.tar.gz"; then
    sha256sum "$A/original_powered_compile.tar.gz"
    echo "$A/original_powered_compile.tar.gz"
  else
    echo "Archive capture failed; preserve partial file in $A" >&2
  fi
else
  echo 'Unexpected evidence path; no transfer performed' >&2
fi
```

Upload original archive privately for independent exact-member/hash/source/ELF audit. No acceptance implied by compile alone. No release, no merge. Physical bounded commissioning remains six work commands/24 independent numerical comparisons after all separate gates.
