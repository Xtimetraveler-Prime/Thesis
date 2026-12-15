# M08.5.5 — selected trace native package acceptance and exact cold physical gate

2026-12-15 | PR #95 | native/pack owner revision `010a1d12cb1d5e719a9a303f60ce7b02d82e1b40`. No physical result yet.

## Actual owner originals independently inspected

Native original 157718088 B SHA256 `743fd3f7695d3699fa81f76fe3dfcf970c62b340942860ccb33ecc7dc868e14d`, 253 unique safe members; 219/219 ledger entries exact, ledger SHA `00a199a74a7c7f7c5430f6e79be20281e7a1833aeb10a0e9bb39d44121e60519`. Native owner directory `~/Thesis_Evidence/M08/m08_track_b_selected_trace_tfa_native_rWf9mmiT` verified from actual clone log. Pack original 162298896 B SHA256 `aa744f6e5a19925309a36e00a998432f45e37c46467d6db2027891c034a12ab5`, 184 unique safe members; 172/172 ledger entries exact, ledger SHA `5aa02aedbf466a700815dda20bd3cb86f9b4dbdf29c62ca65e5bbd6f93d42392`. Embedded native byte-identical to separate original; embedded selected Linux 202/202 ledger, nested trace-one and full1024 physical ledgers 161/161 and 194/194. All 146 native source inputs byte-identical in pack; new four archived builder/test Git blob IDs independently match owner revision (8542b1287c9b406c5655d1f83c88c268f02db64e, d54d73595407af12fc1a2b1c6229e0811d20cbc8, 072229ce74c0dd0ba350e151436f86cfdd3d3f27, c85e9e8190b873ab951e06b10f6136237bf30a45).

Native compile exit0 and actual lifetime fixture 96 exchanges/96 fault positions PASS. Independent ELF program-header extraction verified two LOADs, 0x1000/57344 RX and 0xf000/126976 RW, actual bytes match archived load payloads; 10585 listed machine words checked against executable ELF. Unique linked descriptor at offset45856 and four-row boot table at45616. ELF655208 B SHA `e6d036c3094fd1b82afcfe11921dcd56083e9932a7473977eaac17fc13c0008c`, inventory SHA `14e01258d7455789638274466cbaf10a58cadfb24054655ff762a5e4099e7e62`. All eight packed payloads hash/size exact, unchanged trace-on bitstream, PMU/FSBL, second BL31 LOAD, BL33, initrd, bound DT plus exact two transport zeros. Actual loader diff from accepted aligned trace-one physical loader only three lines (header, BL31 RX hash, Linux Image hash). Original runner SHA `9802dc074eca0dfb629e4ee50cf0347f6aaaefa0474afafd88006445deb0ea9b`, selected runner SHA `8980d0daa2cbddc2ad206bda94dd508328b13b7b3f9a876108f43f559326f05e`, manifest SHA `278cbfbddacd58ddeedc91415c09d0e8b51a4ba405bf3ab12e487d3c86034a56`. Actual Tcl syntax PASS and exact terminal smoke log; no board. Clock scope preserved, not full CDC proof. Native Linux, BL31, package accepted offline; do not rebuild.

Owner revision `010a1d12cb1d5e719a9a303f60ce7b02d82e1b40`: exact 18/18 push/PR workflows PASS; actual [push M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49565491297/job/152616432789) and [PR M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49565515709/job/152616520549) logs five new tests PASS, 1281/1284 M08 and 2167/2170 full discovery (three skipped each), inherited M07 40 PASS. Prior revision M05 apt failure superseded by this new exact green revision, no rerun of accepted native build.

## New final physical gate

[Exact selected launcher](../scripts/m08_application_track_b_selected_trace_physical.py) and [host-only reviewer](../scripts/m08_application_track_b_selected_trace_uart_review.py) replay the pinned native/pack and prior aligned loader, preserve 96 exchanges/LIVE, ABI0x10000, 9212588 staged bytes, one cold supervised release and UART-only tail. Replay full historical guard chain and verify the twelfth persistent guard against exact full1024 original, including six staged readbacks. A distinct thirteenth exclusive guard is created only after quiet exclusive UART and before XSDB; no deletion or retry. Reference host metadata is not staged. Compare independent scalar recurrence SHA `87b47fba1ecb9eebf29f22878706731879f1f9c32732ef3cbbf746bc8fe06c86` and all 26260 trace rows/78780 fields, 10 output counts and prediction, 27/6984/3429/2665728 counters, frame1 and trace flag, 5s deadline, exact 315204 B / 4926 hex lines. Physical trace timing is separate from population timing. No claim of reproducing the original FNV scope, no TEST. New six source tests and exact-head CI pending. No physical operation by assistant.

## Owner-local commands

Board off:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_selected_trace_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_application_track_b_selected_trace_physical.py --verify-only
```
Expected six tests OK, M08_TRACK_B_SELECTED_TRACE_EXACT_PACKAGE_OFFLINE_PASS, 12 prior guards, 9212588 staging bytes, attempt_consumed false and board_access false. Requires all existing originals under M08 and actual persistent guards, including the newly accepted exact pack. No separate oracle input; exact original embedded in admitted full1024 original. Only after exact-head CI and offline PASS, use established cold procedure: unpowered JTAG mode setup, cooling operational, exclusive UART and JTAG connected, cold power-on, supervised one attempt.
```bash
PHYS="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_selected_trace_physical_XXXXXXXX")"
python3 scripts/m08_application_track_b_selected_trace_physical.py --run-selected-trace --approve-cold-nps1 --out "$PHYS"
```
Power off immediately on capture completion, fault, timeout or cooling issue; no automatic retry. Expected M08_TRACK_B_SELECTED_TRACE_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Upload the original archive and application_session_result.json, including first failure if any. Independent review of actual physical original required before M08.5.5 closeout. Owner requested merge consideration at closeout; not yet merged. Inspect entire stacked PR ancestry against live main, preserve frozen twin and accepted history; do not assume PR #95 alone targets main. Continue Phase 3 after actual closeout, then Option B.

## Offline verifier receipt-key correction (2026-12-15)

Owner's two `--verify-only` attempts at `0ed6eb280f61d496c1566f60d81a16dcbf7f2ab9` refused with KeyError `accepted_original_application_track_b_selected_trace_tfa_native.tar.gz`, before board access or guard reservation. Reopened the unchanged 162298896-byte original package (SHA `aa744f6e5a19925309a36e00a998432f45e37c46467d6db2027891c034a12ab5`); actual writer member is `accepted_original_track_b_selected_trace_tfa_native.tar.gz`, exactly 157718088 bytes and SHA `743fd3f7695d3699fa81f76fe3dfcf970c62b340942860ccb33ecc7dc868e14d`, matching the separately uploaded native original. Correct only the reader's member lookup; keep all exact hash/size/source/ledger checks, archive writer, manifest, runner, payload, twelve guards and distinct attempt identity unchanged. Seventh focused test uses actual sealed-ledger roundtrip and rejects incorrect alias, absent member, wrong length and wrong digest. No native rebuild, no new package, no physical attempt consumed. Corrected revision CI and owner offline verification remain pending; run seven focused tests (supersedes six above), then board-off verify-only. Do not progress to hardware before corrected exact-head CI and offline PASS.
