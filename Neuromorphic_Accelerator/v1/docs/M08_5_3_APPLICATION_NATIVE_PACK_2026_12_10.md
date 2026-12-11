# M08.5.3 — native BL31 acceptance and NPS1 offline package preflight

## Native original reviewed (offline)

Owner original `m08_application_tfa_native_phBaXSLE/original_application_tfa_native.tar.gz`, 17,667,393 B, SHA256 `5bd16538b94783de3f3bf6078b854de1960eeb9329681b241c2a38f713320124`. Independent safe tar review: 160 unique regular-file/directory members, 129/129 exact ledger (SHA f63bba903e4065f425b4a72095ef2c3ec44d08dfa83e6db4d9afe7e43bafc0a8). 60 archived Git source identities (51 byte-identical to previously independently pinned protected original, nine new Git blobs verified at owner revision 5b9a153584b913d4bf9bc84639bc164b2a7ba9c9). Original native result M08_NPS1_BL31_NATIVE_PAYLOAD_REVIEW_ONLY, board/physical/boot/ARM flags false. Actual local Git clone/checkout at AMD 894ecd0737173617c91748dfbcfa1deca7971439; native compilation of new service, XMPU and dispatch/transport sources, real LD/BIN exit 0. Nested protected FSBL SHA aa8989dd23514465f5ad827ce5ec1c4f97acd9d47a29e976ca9676caa9c50377, qualified TF-A original SHA af8809d539a78605904a10aff9555d71f047bc3d7ce3bd225de08d67fad12101. No rerun.

Linked AArch64 ELF 655,192 B SHA a9088f9793e2957c6ed7697b6e02a5f38946b0c7499e3d8b4a63d022c0a6d2cf, entry 0x1000. Independent materialization of two actual PT_LOADs matches payloads including BSS zero-fill: 0x1000+57344 RX (SHA 14653e71745bee9a5281edb4b45488f2af11a6fe1e034d9b59bcff4df7a2cb56), 0xf000+126976 RW (13595 file-backed, SHA d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c). 10584 linked disassembly words individually equal file-backed ELF instruction bytes. Map text 0x1000..0xc000, rodata 0xc000..0xf000, RW 0xf000..0x2e000, 24 translation tables at 0x15000..0x2d000 (96 KiB). Map SHA 7e325a888874d693a57faa204c74ea15ffd9d8ebb006d48a60c68eeb71227652; listing SHA 4f8963053aff25ef25a429c8bf717c695ef16d4f4db961222f2a9818080b552c. Actual app_boot object at 0xc230 (192 B) exactly matches all four staged payload address/length/digests including ABI padding; app_binding at 0xc320 (64 B) exactly matches canonical digest 1722a2a023a62801b472edc26407de80af38951a32fe8746e22108bce8e2ea57, geometry 32/8/trace1/4608 and 0x7fe00000+1 MiB. Linked private PMU exchange symbol present; nps health and SHA functions retained; setup source calls custom mapping before page table initialization and runtime setup before NS. This establishes native bytes/layout, not physical mapping activation or runtime behavior.

Original inventory SHA f27811d2feeb847a2481b8046311606ae0b4a5bfc7913bd8bacf0322ab707cb6. Six DDR staged extents: BL31 RX/RW above; Image 0x02000000+5242880, DT 0x06000000+46310, initrd 0x06200000+3356, BL33 0x08000000+152; total 5,477,018 B, not workload traffic. Full source/overlay and inventory replay against nested original performed by new owner-local runner. Previous functional ad1fe74 18/18 CI as recorded; owner documentation revision 17/18, M08 push [package installation failed](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48633290270/job/149462710434) (iverilog and device-tree-compiler unavailable, exit 100), PR passed. No simulation regression inferred from installation failure.

## New offline loader/package and capture reviewer

[Native package runner](../scripts/m08_application_native_pack.py) pins exact above original, replays previous protected receipt, vendor overlay, actual linked tables, instruction words and complete inventory. Derives from exact previously accepted Test4 **native pack** archive/runner only (not its consumed physical attempt or guard), retains historical filenames as transport aliases with new bytes and exact hashes, one cold staging/release sequence, changes the UART-only tail to NPS1 structural capture. New candidate does not include a physical launch CLI; no target command executed. Old loader archive bytes not available in assistant environment; actual exact transformation, syntax check and native vendor PTY puts/flush/exit smoke are owner-local. Preserve the original loader and derived script for independent review; verify no post-release target accesses before physical authorization. Do not use old Test4 launcher/guard or manually execute Tcl.

UART gate checks ordered unique FSBL staging/final, qualification, application boot-hash, successful CLAIM/ARM sequence, retained owner terminal, init, exact hex capture and idle. Capture is 13,172 B (206 hex lines, 205x64 + 52); 27 commands, reported 329 read bursts/162 write bursts/125696 bytes predicted from six groups and 11 config fragments. [Independent host-only reviewer](../scripts/m08_application_uart_review.py) computes scalar exact full-decay recurrence from original header with explicit parameter eligibility, original selected pixel digest, previous-tick routing, saturation and strict thresholds; checks all 1,092 neuron/tick rows (3,276 fields), final ten counts, first argmax and traffic fields. No expected results staged in the device, and numerical review alone is not physical acceptance, measured bus traffic or global drain. Actual archived workload geometry and reference computation inspected locally; no physical capture yet.

[Focused tests](../tests/test_m08_application_native_pack.py) exercise wrong native archive, actual tclsh UART parsing, exact loader substitutions (synthetic fixture, not the original historical Tcl), independent causal trace and capture mutation checks. Functional revision 48af1ad41bfcb05259c3053da4976353cd62cc43, Actual [PR M08 integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48634918397/job/149468547479) passed all four new methods and 960 tests total (959 PASS, one inherited cross-assembly skip), real Icarus 12.0 and tclsh. Actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48634901981/job/149468491431) also passed 960 tests (959 PASS, one inherited skip). M07 push [job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48634901839/job/149468489532) passed source tests before apt could not locate iverilog/device-tree-compiler (exit 100); remaining workflows pending at last inspection. Actual owner loader derivation/vendor smoke remain pending. No source changes to firmware/RTL/kernel/frozen model. No new physical access, no rebuild.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_native_pack.py' -v
```

Expected four tests OK; stop on failure. Source installed Vivado 2025.2 settings as usual for XSDB, requires tclsh and original Test4 native pack retained under M08.

```bash
BASE="$HOME/Thesis_Evidence/M08"
NATIVE="$BASE/m08_application_tfa_native_phBaXSLE/original_application_tfa_native.tar.gz"
OUT="$(mktemp -d "$BASE/m08_application_native_pack_XXXXXXXX")"
python3 scripts/m08_application_native_pack.py --out "$OUT" --native "$NATIVE"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_native_pack.tar.gz"
cat "$OUT/receipt/result.json"
```

Expected (not observed) M08_NPS1_OFFLINE_PACKAGE_PREFLIGHT_ONLY. Upload original archive even on failure; preserve existing originals. Next independently review actual derived loader, payload staging and smoke, then bind a distinct one-shot physical launcher to exact accepted new package and independent capture reviewer. M08.5.3 remains active until package acceptance; M08.5.4 first physical Track A planned. Board remains off, no automatic retry.
