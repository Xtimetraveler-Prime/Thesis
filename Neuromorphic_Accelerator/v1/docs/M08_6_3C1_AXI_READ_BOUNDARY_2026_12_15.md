# M08.6.3C.1 — source-only AXI read-channel boundary

2026-12-15 | parent `a56fb446e0f0c609e84c8002cf23bea8cda3c543` (burst candidate CI/owner replay pending). This is parallel preparation for native integration, not acceptance of burst or authorization of physical memory. [Read adapter](../rtl/m08/m08_option_b_axi_read.v) and [frame wrapper](../rtl/m08/m08_option_b_axi_frame.v) instantiate the unchanged burst candidate with actual 49-bit AXI4 AR, 128-bit R, six-bit ID0, INCR, size16, 1–16 beats, bounded payload/row/page checks, static page-aligned candidate base0x7fe00000. Default ENABLE=0. Explicit permit is an external assumption, **not** an owner/EL3/PMU proof or real allocation binding. ARVALID/payload retained after fault/revocation; normal matching R beats retire local count even on error, no fresh AR. Wrong ID or early/missing RLAST poisons debt until genuine cold reset. One response skid register, no claims of one beat/cycle. Local rejection returns error beats to retire abstract request only, never fabricated physical completion. Unexpected response faults. No write/CSR/frame DMA path, no actual DDR allocation, no CDC/clock loss/independent observer integration, no physical release. AXI attribute settings are candidate only; native route/security review required. Sources: existing [retained AXI page engine](../rtl/m08/m08_m085_axi128_retained_page_engine.v), [native PSPL top](../rtl/m08/m08_application_native_pspl_top.v), [drain contract](M08_5_AXI_DRAIN_LIFETIME_CONTRACT_2026_11_29.md), Arm IHI0022 bibliography35; no new external code.

[Unit bench](../rtl/m08/tb_m08_option_b_axi_read.sv) default deny and eleven fault cases, three poisoned debt cases; [frame bench](../rtl/m08/tb_m08_option_b_axi_frame.sv) actual AR/R through burst+unchanged neural datapath, three frames same scalar comparison and eight frame faults per geometry. Responder is a simple model, not SmartConnect/PS or full AXI compliance proof; inserts response-start delay counter and offers RVALID independently of RREADY, retaining payload while stalled in the full-frame pump. The directed fault task drives only when RREADY is high. Unit checks upstream response stability and offered AR under fault. [Tests](../tests/test_m08_option_b_axi_read.py) and [frozen replay](../scripts/m08_option_b_axi_replay.py) pending execution. No performance claims.

## One combined owner verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
set -o pipefail
python3 -m unittest discover -s tests -p 'test_m08_option_b_burst.py' -v &&
python3 -m unittest discover -s tests -p 'test_m08_option_b_axi_read.py' -v &&
python3 scripts/m08_option_b_burst_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/burst_review.json"
# Only after all above pass:
python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/axi_review.json"
```

Expected burst and AXI unit markers, paired frame results and status M08_OPTION_B_BURST_REPLAY_ONLY_KEEP_96 / M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96. No board/native. Stop on any failure. Next: decide burst/serial based on measured replay, bind actual kernel-owned/EL3/PMU lifetime and frame/result/trace transport plus retained monitors, then native synth/route and package gate. Retain96 exchanges, thirteen guards, frozen twin and sealed TEST. Physical gate remains blocked.

## Acceptance update

Exact HEAD 7a1a4ccc CI17/17 and owner frozen ordinal0 AXI/burst reports PASS. See [protected HPM source](M08_6_3C2_PROTECTED_FRAME_SOURCE_2026_12_15.md) for measured cycle counts and next gate. Offline only.
