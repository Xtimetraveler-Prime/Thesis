# M08.6.3C.4 — exact owner input and static Linux source

2026-12-15 | parent `1a4c1731f3a9f3111a40c50a9182321cc7cf93b7`. C.2 and C.3 owner-local PASS, exact CI pending at initial inspection. See [native route](M08_6_3C4_NATIVE_ROUTE_2026_12_15.md) for vendor path.

[Input generator](../scripts/m08_option_b_prepare_package.py) admits selected geometry two of the four NWB1 pins and exact 1024 TRAIN-derived pool hash; contiguous ordinal subset only, traced pilot exactly one frame. Writes fresh header plus exact aligned weight image and manifest; no expected outputs/hidden events, no TEST, no deployment authority. Track A weight region26112B, B806656B (includes aligned headers/gaps), rest of 1MiB untouched sentinel. Earlier hypothetical DDR event/result/trace regions no longer used in this MMIO design. Header not committed. [Static owner](../kernel/m08_option_b_static_owner.c) derives from accepted source: same closed-kernel checks, DT identity/exclusive pool, DMA mapping/whole allocation, retained resources, one attempt and no retry/release, new FID/NBC1 runtime. Stage exact weights once before ARM, barrier/readback and compare entire weight extent/tail after execution; no subsequent writes to DDR. Private capture: 17 u32 header words (frame/prediction/10 counts/one command/reads/zero writes/bytes/trace), 6 u32 per neuron if traced. No timing claim. [Disabled DT](../kernel/m08_option_b_review.dtso) and [built-in Kbuild](../kernel/Kbuild.option_b) are separate; not applied to actual Linux. Native Linux compile, exact PMU/TF-A callback/SMC registration, package identity and boot still outstanding. No authority inferred from owner source. Preserve96 exchanges per LIVE and thirteen guards. No new external algorithms or source; reuse existing owner, NWB1 and architecture references.

## Combined owner commands (NO BOARD)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_native*.py' -v
python3 scripts/m08_option_b_prepare_package.py --images "$OUT/nwb1" --pixels "$PIXELS" --hidden 32 --out "$OUT/option_b_a_pilot"
python3 scripts/m08_option_b_prepare_package.py --images "$OUT/nwb1" --pixels "$PIXELS" --hidden 1000 --out "$OUT/option_b_b_pilot"
```

Expected four source tests (top elaboration both geometries), input-only manifests, no golden. Stop on any mismatch. Then Track A native route per [commands](M08_6_3C4_NATIVE_ROUTE_2026_12_15.md). Send both manifests and original route archive, including failure. No bitstream/XSA/board.
