# M08.5 Test4 native full-inference build/preflight (offline)

Test3 accepted as documented in [physical acceptance](M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md). Full adapter source revision a38b9b5a749725f75f1a4d903a237b47fadc2d27 actual PR RTL job 144002025365 ran 892 tests OK skipped=1; all three full profile tests pass (actual C 231 write failures and actual Icarus trace/512 oracle). No native Linux or physical Test4 evidence yet.

New single board-off builder scripts/m08_m085_test4_full_native_pack.py binds accepted physical Test3 (46405658 B SHA79e27f76e03f71098d98861047694bef6ce41016fa820239434c7a6f3b2d560a), 113 ledger, 79 source inputs, actual capture and all staged readbacks, nested original corrected native pack. Reuse exact original bit, PMU, FSBL, BL31, BL33. Preserve existing Linux vendor workspace; clone locally at pinned 31626ef92ff11f9d3dee01926720572666fcc65a and build fresh with accepted console config bytes 41031 SHA723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595 (from original console receipt). No new vendor download required if old workspace available. Verify vendor pins and actual native compile/link, archive effective driver package, input-only 65536B, full owner object/readelf/disassembly, vmlinux and Image, actual objcopy command/replay. No changed config, no runtime arbitrary control. Rebuild output-only PID1, deterministic initramfs, update exactly initrd-end property bytes of accepted DTB if needed; compare full parsed DT and header, verify realized RAM, reserves, unchanged BL33 entry. Linux Image padded to actual ARM64 header runtime image_size; other two payload sizes computed, no assumed staging count. Derive runner from accepted one, only three Linux payload file identities and 71936 frame/1124 rows/counter gates, preserve existing 240s staging and 90s UART and 3s diagnostic drain. No post-release debugger access. Full reviewer independently requires exact startup/active/75 commands/25 captures/order, 512 comparisons plus final pool and 63744 sentinels. Fault records remain failure. Expected 12800 read/6400 write are RTL-derived, not measured. Full physical launch only after exact independent receipt acceptance, same branch PR95 draft, no extra cooling prompt or separate approval.

Board off, from v1:
```bash
python3 -m unittest discover -s tests -p 'test_m08_m085_test4_full_native_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test4_full_native_pack_XXXXXXXX")"
python3 scripts/m08_m085_test4_full_native_pack.py --evidence-root "$BASE" --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
```
Expected OFFLINE_TEST4_FULL_NATIVE_PACK_PASS. Upload original_test4_full_native_pack.tar.gz even on failure. If actual build succeeds but later acceptance fails, preserve exact native outputs and repair/recover offline without repeating build. No board access, no synthesis, no new PMU/BL31/FSBL or warm reuse. M08.5 active.
