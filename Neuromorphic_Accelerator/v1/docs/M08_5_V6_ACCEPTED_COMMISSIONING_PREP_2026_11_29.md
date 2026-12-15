# M08.5 — completed v6 native diagnostic; bounded commissioning software (2026-11-29 local)

## Accepted native diagnostic, not physical release
Owner low-memory v2 directory ~/Thesis_Evidence/M08/m08_m085_v6_lowmem_v2_fzmfu3j9. Archive original_v6_lowmem_v2_route.tar.gz SHA caf36c19242e2e907f404891c587b5f89d1f8c4568d69a46cb1edd197c77c256 (18925745 bytes); exact ledger 6fe3d6c36ce8bb22c63f4b87fe71fe6041d430d4c9e3398a0fd4887bcf2d491e. Safe unique members, exact set and all 54/54 hashes independently verified. Input physopt DCP SHA a126379f6ddc1505329d835fd58b200fd3dd6f0b01f4319504f3691703a7abf8, routed DCP SHA c5a30e9b0b5be9b3d8f495e67f17668195a5d7ca585eeaa237f41f6fc02427bc (10704469 bytes). All 15 archived RTL blobs match original source 00011a06a118e637debe417498d4f1a163a02422; both recovery source blobs match 818df9a266c92563ab336568d6ba3ea1034b9beb, whose CI completed 18/18. Runtime name checkpoint_input_physopt (explains previous strict name failure), part xck26-sfvc784-2LV-c, correct v6 BD reference. Native route_design completed successfully, exit 0, 22142/22142 routable nets, zero routing errors. 4411.729 s wall, 14094952 KiB maximum child RSS, 2 thread cap, one process. This was a distinct checkpoint-resume routing experiment, not an identical full project rerun.

| Metric | V5 | V6 |
|---|---:|---:|
| PL0 WNS ns | -1.588 | -1.347 |
| PL0 TNS ns | -722.151 | -490.870 |
| PL0 failing endpoints | 1030 | 845 |
| PL0 WHS ns | +0.012 | +0.011 |
| Global WNS ns | -5.713 | -7.450 |
| Global TNS ns | -2696.308 | -1892.581 |
| Global failing endpoints | 1372 | 1272 |
| Global WHS ns | 0.000 | +0.011 |
| Hold failing endpoints | 0 | 0 |
| Routed LUTs | 10244 | 10369 |
| Routed FFs | 13587 | 13711 |

Worst 30 internal paths all control_plane/aw_pending_reg/C to retained engine beat enables (6), bridge state (2), bank LUTRAM write enable (22). Worst 11.407 ns data delay, logic 2.374 ns, routing 9.033 ns, 16 logic levels. Symbolic input to PL0 -2.588 ns (1269 failing endpoints), PL0 to symbolic -6.497 ns (1), symbolic to symbolic -7.450 ns (1, resetn to retained_closed). Groups overlap. No missing clocks, unconstrained internal endpoints, combinational loops or hold/pulse-width failures reported. Clock interaction reports inherited partial false path, not independently audited for physical release. DRC critical warnings NSTD-1 and UCIO-1 for ten temporary symbolic ports remain unwaived. No bitstream, physical timing signoff, MMIO or DMA. 

**Decision:** stop repetitive route-only refinements of the symbolic design. Develop actual commissioning software and real protected control boundary first. Still require new implementation of actual PS/PL topology, correct resets and independent physical authority, valid DRC and timing closure before deployment. No frequency reduction chosen; if first functional proof eventually uses a lower common clock, document separately and match experiments before comparing performance. Do not repeat v1–v6 or CPU allocation proof.

## Bounded commissioning increment (source-only)
Separate from full 75-command inference: one cold session, exactly two LOAD/DISPATCH/SAVE triplets (edge slot 6 tick 0, neural slot 0 tick 0), six commands, 24 AXI-Lite writes including descriptor/grant/STOP; 2 AW, 32 W, 2 B, 4 AR, 64 R, 1536 payload bytes expected; six neuron updates / 24 independent comparisons. The second SAVE must change the input page. STOP is not a seal. Entire DMA allocation and mapping retained even on success or fault, no retry/regrant/reset/release. A subsequent full inference requires independently reviewed cold recovery/lifetime, not a warm rerun.

New `kernel/m08_m085_commission_session.h` reuses the existing ABI v1.2 helpers, exact initial state and immutable fixed handle, marks ever_shared before descriptor. `m08_m085_commission_adapter.h` validates exact CSR start/size, fixed whole pool and exact disjoint input/output buffers, whitelists full-width offsets/values, copies only source fixture before exposure, uses publish/consume callbacks, checks deadline around each operation, does not mutate shared pages after first descriptor (tick zero already present), captures both saved pages and entire final pool after STOP. Partial output never valid. The kernel backend `m08_m085_commission_build_only.c` uses readl/writel, dma_wmb/dma_rmb, ktime and bounded sleep; no allocation, mapping, device registration, exported entry or user API, module init returns -EPERM. It is deliberately unreachable; build against real 6.8.0-1036-xilinx only, never install/load. A software deadline cannot abort a blocked MMIO access. Pointer disjoint checks assume flat host/kernel addresses; external lifetime owner must independently exclude physical aliases and retain mapping. No actual platform binding or physical authority implemented. Five-second wall cap is a provisional commissioning guard, not a latency claim.

`scripts/m08_m085_commission_capture.py` produces original 7 pages plus address-dependent sentinel tail. Review two 256B captures followed by final 65536B pool (66048B total), edge unchanged, neural page changed and equals final, untouched 5 pages and all 63744 sentinel bytes unchanged; original M02/M03 independent 24-value comparison, immutable headers/config. No golden answer in input. C host tests with synthetic I/O exercise real adapter, 12 scenarios incl 11 negative; v6 actual RTL compares all 24 accepted writes against C trace and independent oracle; captures real simulated 7 slots. Testbench does not model sentinel tail beyond seven slots; offline review tests append fixture tail and mutate it, not physical containment proof. Existing 75-command regression remains unchanged. Native board kernel build pending.

## Actual platform boundary still required
Do not connect symbolic trust signals to constants, GPIO/VIO or unverified software flags. Establish exact realized HPM0 translated resource 0xa4000000/0x1000, HP0/AFI route and actual bus address 0x7fef0000, same-device mapping and isolation; validate boot firmware/DT and privileged-only access (kernel resource reservation alone is not a firewall, root/devmem/FPGA manager and other bus initiators need an explicit threat model and controls). Resolve source of protected live trust, local operational reset vs retained POR/SmartConnect reset, independent drain witness or a single-use pinned powered session with no unbind/overlay/reconfiguration/free and reviewed cold recovery. No fake drain, no fabricated authorization. Decide actual reset/authority implementation from evidence before generating a physical BD. Require actual final timing/DRC/CDC and bounded transfer provenance. Compile-only adapter is not a driver and cannot perform physical inference.

## Local commands (no Vivado)
```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_commission*.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```
Optional compile-only actual target, normal user, no sudo:
```bash
B=$(ssh ubuntu@10.42.0.135 'mktemp -d "$HOME/m085_commission_src_XXXXXXXX"')
scp kernel/{Kbuild.commission,m08_m085_commission_build_only.c,m08_m085_commission_adapter.h,m08_m085_commission_session.h,m08_m085_inference_session.h,m08_m085_reserved_pool_contract.h,m08_m085_dma_contract.h,compile_m08_m085_commission_board.sh} "ubuntu@10.42.0.135:$B/"
ssh ubuntu@10.42.0.135 "bash '$B/compile_m08_m085_commission_board.sh'"
```
Record exact M085_COMMISSION_COMPILE_EVIDENCE_DIR on board. Package there with tar excluding build; transfer via scp, upload. Never insmod, modprobe or install. No board programming, reboot, DT edit, or live MMIO/DMA.
