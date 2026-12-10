# M08.5.4 — four-frame native package accepted, distinct physical pilot (2026-12-10)

## Actual native package review

Owner original `m08_application_track_a_batch_native_b7h0o41l/original_application_track_a_batch_native.tar.gz`, 27,292,579 B SHA256 `e4ecd743024aa55bef062a948cfa3d14cc3bfd76f0c1c0a97476cb6aa68260eb`, owner revision b0e32e073f5fccea98bf72e7e6f5ee2dc7fa56ce. 192 unique safe tar members, 160/160 file ledger (SHA 18bfdc1a9d6f32c348a81ab72b2b3ee697368e2e5822596e07c401b0a9f76f12). 80 source identities: 67 byte-identical to accepted physical pilot; 11 other sources previously verified at the owner revision in batch/Linux inputs; two new batch-native runner/test Git blobs independently matched at b0e32e0 (ae4ce40200a4d18d3d06c376859f683939ebd9fe, 898f2c5d6e12a3258446be90009b0a5d4717d3ee). Nested accepted Linux, batch and prior native BL31 originals byte-identical to previously inspected files; qualified TF-A archive exact prior SHA. All upstream bytes equal prior native TF-A, and only effective generated binding header differs. Actual native CC/LD/BIN exit 0. Status NPS1_TRACK_A_FOUR_FRAME_NATIVE_PACKAGE_REVIEW_ONLY; no board, rebuild of other firmware, or physical authorization.

New BL31 ELF 655208 B SHA 19f5c757aef1ab133c2752a6c0aa52a4b3cab88e5bf7d6c1c99b2cae14f4b14d; actual two PT_LOADs 0x1000+57344 RX SHA 35bfeddad26e27ee2a0e76c4b48aaca2660be0fd8e8c774447150d304f0e7bd6 and 0xf000+126976 RW SHA d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c, materialized including zero-fill, exact transport. RW segment identical to physically accepted pilot. All 10584 listed machine words match actual file-backed instructions and previous pilot disassembly at identical addresses. 101 changed RX bytes: 97 inside actual app_boot/app_binding objects, four in build timestamp; no other loaded bytes changed. Actual app_boot 192 B at 0xc230 and app_binding 64 B at 0xc320 exactly match independently calculated new binding 0c4d24bd018ee360de0bf9e33dba9a051d022b16b9428c53d9860b62f4d9d405. Same code, not a claim of new runtime behavior.

Actual eight payloads and bit checked against manifest; only new BL31 RX, padded Linux Image and initramfs differ from actual accepted pilot physical transport; bit/PMU/FSBL/RW/BL33 and final DT unchanged. All six DDR staged ranges aligned and nonoverlapping, 5,542,556 B; measured DT prefix unchanged 46310 B plus transport two zero bytes. Kernel footprint 5308416 B. Actual inventory SHA 03a3c25b52e8d400595c420a3da8da3a91b38a971859f7e70994483105f0fa19; manifest SHA ffdef04e66d28933b868713e3c09d4e4cb552aa7f42ca7e3764a645e9b2cb20e. Original Tcl byte-identical to accepted physically used aligned runner. Actual new runner SHA d29971b880ca3890336da38723170a77e8fce0798464bf3a4cee980e40a28536; diff only title, frame count, capture extent (824 lines /105376 hex characters), three changed payload hash/size entries. Exact original JTAG boot-mode checks before writes, single release, UART-only tail, 90s observation timeout unchanged. Independently reran actual definitions-only Tcl, exit 0, sole M085_QUALIFIED_TCL_SYNTAX_PASS, stderr empty. Native XSDB terminal smoke log exact prior 104B SHA 8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272. Package accepted offline; no physical execution yet.

## Distinct cold physical launcher

[Launcher](../scripts/m08_application_track_a_batch_physical.py) pins exact package, native receipt sources, manifest, linked objects/LOADs, transport and original workload; private bundle, exact syntax check, same exclusive verified /dev/ttyUSB1 carrier and two-window isolated-NUL preflight as successful pilot. New atomic fsynced one-use package guard only after UART quiet and before XSDB invocation. Preserves all earlier originals and guards. Uses the same PTY/capture primitives and host loop with new manifest identities, no manual Tcl invocation or post-release target access. After successful XSDB exit, independently verify six DDR readbacks and three exact M08W snapshots, strict ordered UART/CLAIM/ARM/owner/capture/idle markers, exact 52688-byte hex decode, consecutive frame epochs and all 13104 trace fields. Expected predictions [1,2,1,7], 108 commands, reported 1316/648/502784 transfer counters; expected only. No golden output staged. Physical acceptance remains false until independent original review. No allocation release/global drain, latency, population accuracy or energy claim.

Functional revision 02dcf828a735a51470cd9e2c31cfda5967bfe421; four focused no-board tests wrong archive, UART structure/faults, distinct guard and prelaunch refusal; Actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48648559670/job/149517362508) passed all four new methods and 983 tests total (982 PASS, one inherited skip), real Icarus 12.0. PR integration and remaining workflows pending at inspection. No native rebuild or target operation by assistant.

## Owner commands

Board off during pull and tests. Confirm J20/JTAG mode and cooling while unpowered, close other serial/debug sessions. Stop if tests fail.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_batch_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
ls -l /dev/ttyUSB1 /dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0
```

After four focused tests pass, cold power on and verify cooling. One explicit launch:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_batch_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_batch_physical.py --run-four-frame --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```

Expected NPS1_TRACK_A_FOUR_FRAME_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Power off promptly after either result; if cooling fails power off immediately. No automatic retry even if refusal before reservation. Collect:
```bash
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_batch_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
echo "$OUT"
```
Upload original even on failure (or terminal refusal if no archive). Preserve all prior originals/guards. M08.5.4 remains active; next independently accept actual four-frame capture before full population/timing work.
