# M08.5 — owner native receipt and enabled OOC route (2026-11-29)

Owner supplied actual Vivado 2025.2 batch outputs for exact `d0dee8923f8857c949ec668627da7e96e45e0042` (18/18 exact SHA CI). Both native stages completed. Original OOC `~/Thesis_Evidence/M08/m08_m085_retained_ooc_20261129T195844Z_tp0njv2T`: 28/28 receipt files verified, source snapshot match, enabled synthesis only. Original quarantined image `~/Thesis_Evidence/M08/m08_m085_retained_image_20261129T200513Z_1TXtW5RC`: 36/36 verified, source match, 7,797,851-byte unreleased bit SHA256 `40aec40ff257ecd65457e1dee926a307366256c0494f347532f515a406fbdc43`, worst setup +1.261 ns and hold +0.018 ns. Owner provided reviewer outputs, not original reports; assistant did not replay Vivado or access original receipts. Image-specific DRC/methodology/route/unconstrained timing review remains required. No repeat of successful original builds. Quarantine image may have pruned neural logic and is not released.

## Enabled implementation, without bitstream

Reuse exact owner-verified enabled synthesized DCP, copy it and selected prior reports/ledgers to a fresh owner evidence directory. Verify exact original source and receipt identities; no synthesis replay or original modifications. Explicit `read_checkpoint` + `link_design -mode out_of_context`, nominal 10 ns clock, opt/place/route, check four key neural/bank/transport/observer hierarchy names before and after, record routed utilization, DRC, methodology, clock and routing status plus internal same-clock register timing paths. Negative slack is an engineering finding, not a release and not silently waived. No external I/O delays, PS clock insertion or integration; never a complete PS/PL timing claim. No bitstream or hardware actions. OOC relink is a native candidate not yet exercised here; see AMD UG905/UG904/UG835 documentation for OOC link and non-project implementation.

## Physical architecture implications

AMD UG1085 AXI FIFO Interface and AXI Interface Programming (https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/AXI-FIFO-Interface and https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/AXI-Interface-Programming) describe HP0 noncoherent AFI conversion between PL AXI4 and PS AXI3, CDC FIFO counts as relative indicators, and possible DDR-controller early write responses. Thus neither a PL-side B handshake nor four AFI counts alone is sufficient to prove no late DDR effect. The currently used AWCACHE=0011 is bufferable; review nonbufferable attributes, ordering and readback against the platform contract before enabling. Do not fabricate a physical drain signal from local idle or zero counts. Next platform work: inspect actual native realized BD properties and ID widths, establish PS-side access/exclusivity and retained clock/reset under real boot, design exact-device DMA ownership; review whether a dedicated reserved region with no reuse until verified cold recovery can simplify first bounded experiment (not yet chosen or implemented; never guess a physical address). No enabled DT or driver deployment. This route is parallel engineering evidence, not a substitute for those requirements.

## Owner replay

```bash
cd ~/Git/Thesis
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git rev-parse HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_retained_ooc_route.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_retained_ooc_route_pc.sh
```

Return reviewer JSON and the new original route timing/utilization/DRC/methodology/route status reports, as well as the copied previous quarantined image DRC/timing/route/methodology and enabled synth utilization/hierarchy. If native fails, preserve original output and return exit/log errors; no retries or programming. Owner may keep KV260 disconnected. No merge or M08.5 physical acceptance.
