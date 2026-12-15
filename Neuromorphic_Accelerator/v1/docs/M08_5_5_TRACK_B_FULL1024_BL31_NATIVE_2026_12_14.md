# M08.5.5 — full1024 Linux accepted, BL31 and offline package gates

2026-12-14 | PR #95 | owner Linux revision `c3ba6ccb4285119ac4181874673e59e347bb984b`. No physical authority.

## Actual full1024 native Linux original

`~/Thesis_Evidence/M08/m08_track_b_full1024_linux_0DI7dQPe/original_application_track_b_full1024_linux.tar.gz`, 68299241 B SHA `137aaddeb87ba7992bbfc962dd71f8ecd9cbf4d4760bbdfc8aae22b5c6799695`. Actual archive opened safely: 221 unique members, 193/193 ledger entries exact, ledger SHA `4569a7665daa6f9521dfa89fadce83ba935ed28cf39955238832f9a29038cdaa`. Nested three-image physical and original Linux byte-identical to separate uploads, ledgers 182/182 and 110/110. 133/133 overlapping physical source inputs byte-identical; new two exact Git blob IDs at owner revision (builder 59f69e99a93666f2dc2274f9722f0979a59d0909, tests 2dbe6d836830352bf06eed3be62c237b46d44bec). Effective overlay only workload header changed; exact APP_FRAMES 3->1024 and original full pixel array, all other source/weights/records identical. Actual 802816 pixels SHA `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`, prefix first2352 exact; header SHA `097a369541c1c5f4f865173fa2977f1c9f3212af703c4c02eddf6817c5d6dd44`. Original scalar oracle SHA owner-validated, not supplied here. No golden outputs in header. Resolved config exact prior `05b88afaf7acb772b533967d354da16bf932981539b98bcf7ff1c56198dd2032`. Twelve actual native command logs exit0. Actual AArch64 owner object symbol extents capture86016, input weights3136000, output40000, records32320, pixels802816, all four file-backed arrays independently byte-compared to generated header; cond_resched relocation. PID1 AArch64 static, RW LOAD memsz0x15000 (86016). Independent LLVM objcopy replay Image and BL33 exact, actual owner.o 4035744 B SHA `5aa5a64fc8b2109ab63fea94f42c7b776927a42471639bd5bdff5855b9385b11`, vmlinux9407416 B SHA `32b6f6aa9f5b5c85a0f8d2224783a9a9548653388aa2ef581f36103f2a66a997`. Image8581128 B SHA `c8ddc03632199440a2b55883e4254e886e80c5fef4218a4240979085394dd1c6`, padded9240576 B SHA `f3ddf58e5d8174007912a70e232013d2899ee4fbac594a3d02807df09bc4c723`. DT46310 B SHA `ace39c90b15717bb0879a66a39b28be38151cee0f3a342bde6e4e70df55192cb`: only offset35743 changes 0x14->0x04, initrd end from 102763796 to 102763780. initrd3332 B SHA `1686e672541ff37d6872ede8e4e6db0386b2b51293f5030a922b66d6b033e229`, BL33 unchanged152 B. Runtime kernel [33554432,42795008), DT [100663296,100709606), initrd [102760448,102763780), BL33 [134217728,134221824), DMA [2145386496,2146435072); all owner-validated nonoverlapping. Actual bit/FSBL/PMU bytes match previous pack. Independently recomputed canonical binding `38f4f05b005bea1607a7e105c58d790e7cefea5e639402cb2744db3043021099`. Exact previous CI 18/18, [actual M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49407706260/job/152074269072) 1258 tests, 1255 pass/3 skipped, all four new tests PASS.

## New native and pack gates

[Full1024 BL31 builder](../scripts/m08_application_track_b_full1024_tfa_native.py) pins exact Linux original, replays three-image admission, full header/pixel/config and effective-source identity, actual native receipt and DT one-byte change, regenerates binding; reuses prior firmware and scoped clock evidence. Same reviewed general ABI 0x10000 and 96 exchanges/LIVE. Actual linked table/instruction words and two LOAD ranges verified. No FPGA/Vitis/Linux/PMU rebuild. [Full1024 pack builder](../scripts/m08_application_track_b_full1024_native_pack.py) runs after successful native in same revision: validates owner digest, source and native ledger, effective TF-A, linked tables, inventory and scope. Loader derived from pinned original Test4; same cold staging, six aligned readbacks, DT two transport pad bytes, structural UART gate now frame count1024 and 1344 lines/172032 hex digits, one CLAIM/ARM and retained owner. UART timeout5400000ms allows worst 1024*5s service budget plus 280s overhead; host backstop6000s planned for next exact launcher; no deadline relaxation per image. Offline syntax and XSDB smoke only. New tests six native, three pack. No board. Actual full-population execution and final trace separately pending; subsequent physical gate must pin both new originals and eleven prior guards, use comparison-only original scalar oracle and no device golden outputs.

## Owner-local commands (board off)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_full1024_tfa_native.py' -v
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_full1024_native_pack.py' -v
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump tclsh
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
```

After nine tests and exact CI PASS:

```bash
FULL_B="$HOME/Thesis_Evidence/M08/m08_track_b_full1024_linux_0DI7dQPe"
TFA_FULL="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_full1024_tfa_native_XXXXXXXX")"
python3 scripts/m08_application_track_b_full1024_tfa_native.py --linux "$FULL_B/original_application_track_b_full1024_linux.tar.gz" --out "$TFA_FULL"
cat "$TFA_FULL/receipt/result.json"
cat "$TFA_FULL/receipt/lifetime_test.txt"
cat "$TFA_FULL/receipt/linked_binding.json"
```

Only after successful M08_TRACK_B_FULL1024_BL31_NATIVE_PAYLOAD_REVIEW_ONLY:

```bash
NATIVE_FULL="$TFA_FULL/original_application_track_b_full1024_tfa_native.tar.gz"
NATIVE_SHA="$(sha256sum "$NATIVE_FULL" | cut -d ' ' -f 1)"
PACK_FULL="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_full1024_native_pack_XXXXXXXX")"
python3 scripts/m08_application_track_b_full1024_native_pack.py --native "$NATIVE_FULL" --native-sha256 "$NATIVE_SHA" --out "$PACK_FULL"
cat "$PACK_FULL/receipt/result.json"
cat "$PACK_FULL/receipt/manifest.json"
cat "$PACK_FULL/receipt/xsdb_smoke.log"
sha256sum "$NATIVE_FULL" "$PACK_FULL/original_application_track_b_full1024_native_pack.tar.gz"
```

Expected M08_TRACK_B_FULL1024_OFFLINE_PACKAGE_PREFLIGHT_ONLY; both original archives and output required. No direct Tcl, no repeat successful build, no physical launch at this increment. Preserve first failure.

## Owner pre-build refusal correction

The initial full1024 BL31 launcher stopped before compiling (`not accepted full1024 owner.o`) because its owner-object SHA256 pin was transcribed incorrectly (omitted `bd5`). The original archive SHA, all 193 ledger entries, all six native file SHA/size pairs, Image zero padding, DT one-byte delta and twelve command exit records were independently rechecked from the unchanged uploaded original. Corrected only the pin and its documentation; no admission check is removed. Preserve the first failed receipt `m08_track_b_full1024_tfa_native_PA0TlMgk`. No BL31 build occurred in that attempt. Reuse the accepted Linux original; new exact CI and owner-only admission/native build required. No board access.
