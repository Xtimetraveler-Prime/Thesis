# M08.5.3 — protected FSBL / PMU / binding accepted; native application BL31

## Original protected FSBL receipt acceptance (offline only)

Owner supplied `m08_application_protected_fsbl_p8KTAg3c/original_application_protected_fsbl.tar.gz`, 13,903,356 bytes, SHA256 `aa8989dd23514465f5ad827ce5ec1c4f97acd9d47a29e976ca9676caa9c50377`. Independent tar review: 90 safe unique regular-file/directory members, 79/79 exact ledger, ledger SHA256 `05059342dcf77ea086f60455a6ed8a41333af00364cd3297fc9627197fcd35f7`; 51/51 archived input blob identities match actual Git at owner revision `ebf5447bc4710c43b19ca3e214ed448e98d8c9db`. Both previous functional 7137e7a and owner revision ebf5447 have final 18/18 CI success. Native original status M08_NPS1_PROTECTED_FSBL_BINDING_REVIEW_ONLY, all release/board/boot/ARM flags false. Actual Vitis 2025.2 four-step Ninja run, both changed source compile commands and real ELF link, return marker and exit 0. No PMU rebuild.

Nested original baseline (77 ledger, SHA 8ababa16fc72af5734e4284fbbe4c20e5d4ead88e585ecf3940b85d90e69053d) and original accepted PMU repair (35 ledger, SHA 7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec) validated directly from original bytes. Actual archived before sources equal baseline sources; reproduced misc patch and harden+volatile handoff patch from verified archived code, exact effective bytes; both effective headers equal archived inputs. Protected/observed ELF copies identical, 416,976 B SHA `8a10584728cda8438194e93894fb5a4ca44fc723e272002b8c24af01f70fab21`, AArch64 EXEC entry 0xfffc0000. Actual PT_LOAD materialization (including zero-fill): 0xfffc0000+100928 RWE, 0xfffd8a40+3528 RW, 0xfffe9e00+136 RW, 0xffff0040+64512 RW; vendor FSBL RWE exception only. Native readelf reports ATFHandoffParams 136 B at 0xfffe9e00. Independently extracted config from linked FSBL at 0xfffcbe40; exact 1772 B/443 words SHA 3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4. Same bytes actually in retained PMU file-backed LOAD at 0xffdd1ca0. Retained 876,036 B MicroBlaze ELF SHA 8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f equals nested PMU native and observed copies; macros include EM/overtemp/secure/scheduler and DDR reserve 0x7ff00000. This is the accepted private SEAL/LIVE PMU repair candidate, not the later diagnostic PMU; no diagnostic proxy or generic PM service needed by NPS1. Offline compatibility only, not a new live protection/thermal/lifetime observation.

All original baseline Linux, DT, initrd, BL33, workload and layout bytes unchanged. Actual BL33 RX LOAD equals 152-byte raw at 0x08000000. Reproduced exact generated binding header and JSON from actual payload bytes, canonical SHA `1722a2a023a62801b472edc26407de80af38951a32fe8746e22108bce8e2ea57`. Actual one-image Track A, 32 hidden / 10 output, 8 lanes, trace, 4608 B window; 1 MiB reservation unchanged. Workload header 77,955 B SHA d4f41de3a9373402b45402c338ed91a5ad75eadd3de4194cdbe45cc8462a8467. Boot payloads padded Image 5,242,880 B SHA 46641891f76d1aada19c65ffd2fd8b9cd27b5e4c22fe9cf1ef3b57a5ec4954e8, DT 46,310 B SHA 2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e, initrd 3356 B SHA 6362fa885b6fa07199e924a69c25b38c9e3ed7b92191d45fb38363cc8b940054, BL33 152 B SHA e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb, bit 7,797,842 B SHA 239382e5213b6709fe6116fda4b8b574c6f3309ad261b91e38381b7b83fdfc34. No BL31 self-hash or PL attestation. Accepted original protected firmware/binding only, no board release.

## Implemented native BL31 and offline payload inventory candidate

[scripts/m08_application_tfa_native.py](../scripts/m08_application_tfa_native.py) admits only the exact above archive; replays FSBL recovery, patch, config and binding, verifies source identities against owner revision and unchanged current sources. Reuses previous accepted TF-A source only as a local Git clone at AMD 2025.2 revision 894ecd0737173617c91748dfbcfa1deca7971439. Fresh clean checkout, 22 vendor source pins (11 baseline + 10 IPI + platform), application overlay in distinct nps1_application package, exact new FID 0xc2002001, fixed volatile handoff and restricted standard/SiP dispatch, fixed seven-word PMU SEAL/LIVE without masked response, corrected XMPU header, expected binding, expanded translation capacity and fixed page-rounded mappings. Uses same closed make configuration as prior native builds. Preserve actual vendor pins, effective source, dispatcher diff, compiler, compile/link log, map, ELF, readelf and disassembly. Requires compile observations for both custom sources and four dispatcher/transport sources, actual link, two RX/RW BL31 LOADs bounded within low 2 MiB, byte-checked linked instruction listing, application marker strings and binding digest present in actual LOAD. Avoid previous LTO false negative from requiring un-inlined function names. Native review must still inspect actual linked service/mapping/ownership path; marker presence alone is not execution evidence.

Offline payload inventory materializes actual BL31 LOAD memory including zero-fill, verifies actual BL33 ELF/raw equality and FSBL LOAD bounds, copies exact firmware/bit and four bound boot bytes, records six nonoverlapping staged extents and all artifact hashes. This inventory is not a launchable package or loader script; loader_validated/physical/boot/ARM flags false. No board connection, XSDB, Vivado, Linux or PMU/FSBL build. Preserve any linked ELF on post-link review failure; no automatic repeat. Actual native compiler/linker execution owner-local.

Four focused [tests](../tests/test_m08_application_tfa_native.py) cover exact archive rejection, required native compile/link observations, regenerated binding mutation rejection and actual synthetic ELF LOAD inventory/range/BL33 negatives. Functional source+test revision `ad1fe74508d8f512dc1d2deffc31f1daa2198648`; Actual [push integration job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48632509990/job/149459940216) and [PR integration job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48632526483/job/149459999431) passed all four new tests and each ran 956 M08 tests (955 PASS, one inherited AArch64 cross-assembly skip), real Icarus 12.0. 17/18 workflows successful at last inspection, one running. No native BL31 run by assistant.

## Owner-local verification

Board off. From existing branch:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_tfa_native.py' -v
```

Expected four tests OK; stop on failure. Requires local previously accepted qualified TF-A receipt/workspace and AArch64 GNU gcc/readelf/objdump, git, make. No new vendor download expected.

```bash
BASE="$HOME/Thesis_Evidence/M08"
PROTECTED="$BASE/m08_application_protected_fsbl_p8KTAg3c/original_application_protected_fsbl.tar.gz"
OUT="$(mktemp -d "$BASE/m08_application_tfa_native_XXXXXXXX")"
python3 scripts/m08_application_tfa_native.py --out "$OUT" --protected "$PROTECTED"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_tfa_native.tar.gz"
cat "$OUT/receipt/result.json"
```

Expected (not observed) M08_NPS1_BL31_NATIVE_PAYLOAD_REVIEW_ONLY. Upload original native archive even on failure; preserve exact new workspace and linked ELF. Next independently review native map/disassembly/LOAD and exact payload inventory, then implement application-specific one-shot loader and offline package gate; no physical run until that distinct package is accepted. M08.5.3 remains active.
