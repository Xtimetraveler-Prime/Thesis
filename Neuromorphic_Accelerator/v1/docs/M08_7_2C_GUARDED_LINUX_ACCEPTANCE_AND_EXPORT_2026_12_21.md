# M08.7.2C — guarded compact Linux accepted; exact offline export

2026-12-21 America/Denver. Owner-local four guarded Linux tests passed without skips (0.295s), original route binding marker. Original Linux build archive 7670341 B SHA256 f4b3c288e525674d6cef42b601d6c0e5f95f9ec20c3fc7fbf0d00b24259e7a53; 151 safe unique members, 125 files, 124/124 ledger verified. Owner revision db231592cef23daea6af5c2f4f15ed16b4a16213. Independently computed all55 input Git blob IDs and compared ordered path/blob aggregate FNV64 70f72595829f926d against exact tree. Prior functional 31c9c1e1 CI16/17 successful, M08 PR run 50802153980 still running at inspection; no failure observed. No transfer of CI to new revision.

Actual kernel owner CC and vmlinux LD observed. Independently parsed little-endian AArch64 ELF symbol tables and file-backed section bytes: exact 26112B weights SHA702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781 and 802816B TRAIN pixels SHA739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e in owner.o and vmlinux, each capture352256B, no trace_rows. PID1 AArch64, no interpreter, capture352256B, new guarded path/markers; cpio actual init member byte-identical. Config only CONFIG_CC_VERSION_TEXT changed 24.04.1 to 24.04.2 (no binary equivalence). Independently reconstructed Image from allocated ELF sections and PT_LOAD LMAs, exact 5435400B SHA67c8f6194a438177671362bdc10137de9909bf1f8c250da605832f9941edbb3b; exact zero-padded 6356992B SHAfc3f79d9abda780cc95f0859cc9d05d772493df71b910e72c9a5271767126bde. Disabled DT 46070B SHA1251c916246316bd22efed92fe0d00494f41db4db1292d702dfc44662aedaaf1 (owner disabled in archived decompile; identical to accepted earlier disabled DT), initrd3340B SHA9eb93b33cc8d92bd6bfadbcd09e5be137ccd24b202405284c3e1143eb5a70c54, BL33 152B SHAe31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb. Boot spans reported kernel 0x02000000+6356992, DT0x06000000+46070, initrd0x06200000+3340, BL330x08000000+4096, disjoint and below protected pool. Exact embedded accepted guarded route archive SHA19b71337a77e1c01df581880b5ac5aa235ae0f432bcc58801ad45281614b25f5. Its actual reports reconfirm 18546/18546 routable nets, 0 errors, setup+0.973/hold+0.011, pulse width+3.500, zero failing endpoints; observer963. Accept Linux offline only. No owner enabled, no board, no protected boot or target evidence.

New functional revision 48f0b3ad0991620826980caab52780505999af3d: [export](../scripts/m08_option_b_guarded_export.py), [Tcl](../scripts/m08_option_b_guarded_export.tcl), [tests](../tests/test_m08_option_b_guarded_export.py). Derived from prior accepted exact export flow; pins Linux archive and full source set, checks nested route binding and payload hashes, disabled DT and capture extents. Requires original live DCP 9566538B SHA3a77071f8afb7308715c764bb8730df972466915fba29e72a506158667effd05 and project/RTL/BD/HWH/PS init byte identity. Copies project and receipt/rtl_snapshot at same relative path, rejects symlinks and unrelocated Vivado files. Reopens implementation, validates route/DRC/timing/fan; writes bit and fixed XSA only, no synthesis/reroute. Checks XSA embedded bit and exact accepted HWH plus all three PS init files. Preserve original project/archive. New tests and Vivado export not executed by assistant; exact CI pending. Actual DCP/project only owner-local. No physical authority or merge.

Owner-local:
```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-phase3-lifetime
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_LINUX_ARCHIVE="$(find "$BASE" -type f -name original_option_b_guarded_linux_build.tar.gz -exec sha256sum {} + | awk '$1=="f4b3c288e525674d6cef42b601d6c0e5f95f9ec20c3fc7fbf0d00b24259e7a53" {print substr($0,67);exit}')"
test -f "$M08_GUARDED_LINUX_ARCHIVE"
ROUTE_A="$BASE/m08_option_b_guarded_native_route_a_PSmK41is"
test -f "$ROUTE_A/project/nbo1_option_b_route.runs/impl_1/nbo1_option_b_route_wrapper_routed.dcp"
sha256sum "$ROUTE_A/project/nbo1_option_b_route.runs/impl_1/nbo1_option_b_route_wrapper_routed.dcp"
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_export.py' -v
```
Expected five tests OK, no skips locally, M08_OPTION_B_GUARDED_EXPORT_ORIGINALS_PASS. Stop on failure. With source gate and relevant CI accepted, Vivado2025.2 configured:
```bash
command -v vivado
vivado -version
EXPORT_A=$(mktemp -d "$BASE/m08_option_b_guarded_export_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_export.py --route-dir "$ROUTE_A" --linux-archive "$M08_GUARDED_LINUX_ARCHIVE" --out "$EXPORT_A"
cat "$EXPORT_A/receipt/result.json"
echo "$EXPORT_A/original_option_b_guarded_export.tar.gz"
```
Expected M08_OPTION_B_GUARDED_OFFLINE_EXPORT_REVIEW_ONLY, all authority/board/reroute flags false. Return original archive on success/failure. Next inspect bit/XSA and new PS metadata, offline console DT/BSP, protected FSBL/PMU reuse only if exact compatible, new TF-A binding; no old package release or board. Retain all18 guards, frozen twin, TRAIN/TEST seal, full96 LIVE, no warm rearm/free. Track B separate.
