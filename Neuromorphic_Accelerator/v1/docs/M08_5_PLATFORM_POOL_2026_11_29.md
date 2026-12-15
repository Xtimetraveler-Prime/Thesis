# M08.5 — 100 MHz internal timing closure and first physical memory ownership plan

Owner archive `m085_timing_refined_reports.tar.gz` from `m08_m085_timing_ooc_20261129T205801Z_oYbszxNM`, source `801e81c78b1eb1617c96ba6750d7c0711ef5f475`, native exit 0. Independently verified 18 included bytes against 41 ledger entries, no mismatches. Ledger itself and 23 omitted files not independently checked. Native OOC WNS +0.450 ns, TNS 0, setup endpoints failing 0/27201; WHS +0.062 ns, hold endpoints failing 0; WPWS +4.238 ns, all 18956 routable nets routed. No LUTLP-1 or TIMING-23. Remaining RTSTAT-10 warning 40 no-routable-load nets and 1000 TIMING-18 missing I/O delays; OOC not full system timing. 11136 LUTs (80 LUTRAM), 13695 FFs, no BRAM/URAM/DSP. Prior 14964 LUT/15551 FF; reductions 25.6%/11.9%. New worst internal path neural_engine expected_page_reg[1] to txn_data_reg[0], 9.551 ns data path, 23 logic levels. Internal timing closure accepted within OOC scope; no repeated original builds. Prior accepted source and native receipts unchanged.

## First physical experiment strategy (proposal, no release)
Choose one dedicated 64 KiB boot-reserved non-reusable shared-dma-pool, no-map, one exact platform device, no default CMA/global pool, no userspace mappings. Allocate entire pool via DMA API; expose only seven 256-byte slots through existing RTL. Keep pool reserved for entire powered session; never grant another generation, free/reassign, unbind, overlay-remove or reprogram after exposure. Review cold power-off/reset recovery independently; this is NOT proof of physical drain. The reservation isolates ordinary Linux page allocator use, not other AXI masters or SMMU/PS protection. No physical or bus address selected until live DT/boot map and actual translation reviewed. AMD UG1085 HP0 is noncoherent, AFI FIFO counts relative and DDRC can return early responses; no local drain ACK. Linux v6.8 kernel/dma/coherent.c supports per-device reserved non-reusable shared-dma-pool and derives device address via phys_to_dma; actual DMA API handle and map must be verified rather than assuming identity. References: https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/AXI-Interface-Programming ; https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/dma/coherent.c .

New v1.2 build-only preflight checks translated MMIO resource exact 0xa4000000/4096, CAP/ABI, one reserved-memory reference, static no-map non-reusable non-default 64KiB pool and independently reviewed expected bus base, actual 31-bit whole-pool DMA handle, rejects explicit coherent/SMMU or mapped device. No enabled node, Kbuild, module loading, descriptor or CSR writes. Cleanup safe ONLY because no PL exposure; never inherit cleanup in live driver. This is Linux API-shaped source, not kernel compiled. Platform exclusivity, reserved pool attachment, translation and actual physical protection still require review.

## Owner next action: actual live map only
New streamed Python probe captures bounded raw selected live DT properties for all nodes (including address/size cells, reg, ranges, dma-ranges, IOMMU, memory-region references), kernel release/page size/header availability, platform resource/driver/group links, /proc/iomem (may be masked unprivileged), FPGA manager state. No remote files, root, MMIO, DMA, loading or reconfiguration. Host SHA receipt and reviewer decode root memory/reserved-memory reg tuples without guessing default cells; no inferred reservation address or physical authorization. Source tests use real host C and synthetic DT data; not actual platform capture.

```bash
cd ~/Git/Thesis
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git rev-parse HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_platform_pool.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
# Owner-authorized read-only SSH to the previously verified KV260 target:
bash scripts/run_m08_m085_platform_map_pc.sh ubuntu@10.42.0.135
```

Return exact new original directory's 03_platform_map.json, 99_evidence_sha256.txt, 02_context.txt, 05_exit.txt and reviewer output (archive all six original files plus ledger if convenient). No passwords in reports. If iomem masked, decide separately whether root read-only capture is necessary. Next: use actual map to choose reviewed reservation and boot/rollback path, compile candidate against exact kernel headers without loading, integrate refined PS/PL with true independent address containment/observation and retained reset; no physical bitstream release until these gates. No repeat of timing builds.
