# M08.5.4 — trace-off native route and Linux acceptance, exact export candidate (2026-12-10)

Originals reviewed at owner revision eec8b765be6bed37d1fe9c37e8a2f6ae97b19b01:
- `m08_application_track_a_trace_off_route_OcKCnY5X/original_track_a_trace_off_route.tar.gz`: 903114 B, SHA256 991e54a50d2eb219dc976b5653d6899d7179a14fd0756b3ce914bf0b9c7f2897, 167 safe unique members, 121/121 ledger.
- `m08_application_track_a_trace_off_linux_X6lZ77o6/original_track_a_trace_off_linux.tar.gz`: 7151176 B, SHA256 aab7e205c6d961bb615c6e1bfe2578c06ecaa6692e2ff71dfcd8448b5ae7bfcb, 102 safe unique members, 73/73 ledger.
- All 37 distinct archived input Git blobs match exact owner tree; Linux 25 source inputs are identical to route subset. Four candidate files byte-identical across both, exact trace-only RTL/Tcl delta and reversed header/owner digests match accepted 887de8b0... and 7a625348...; eight upstream source Git blob IDs match pinned vendor inputs. CI 18/18, both [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48670525847/job/149595051528) and [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48670540355/job/149595098274) RTL jobs 1020 PASS + one inherited skip, all four new tests and native-top marker observed. Separate owner-local test transcript not supplied; native results independently reviewed.

## Actual offline native route ACCEPTED

Vivado 2025.2 build 6299465, same part and 100 MHz PL0. Implementation wait_rc=0, route_design Complete!, progress 100%, actual route log success. 13070/13070 nets routed, zero errors; zero DRC/methodology checks; 12 check_timing categories zero; setup/hold/pulse failing endpoints 0/0/0; TNS/THS/TPWS zero; pulse slack +3.500 ns. No inter-clock timed paths. Actual routed A12 LVCMOS33 fan OBUF input GND; secure, mover, scheduler and reset hierarchy active.

| Resource | Trace-on accepted | Trace-off actual |
| --- | ---: | ---: |
| LUTs | 12957 | 10963 |
| Logic LUTs | 12117 | 10795 |
| LUTRAM | 840 | 168 |
| FF | 9626 | 9044 |
| Scheduler LUTs | 5136 | 3316 |
| Scheduler FF | 957 | 757 |
| Mover LUTs | 6566 | 6480 |
| Mover FF | 4526 | 4337 |
| Setup/hold slack (ns) | +1.219/+0.015 | +1.597/+0.018 |
| RAMB36/RAMB18/URAM/DSP | 0/0/0/0 | 0/0/0/0 |

Whole-design LUT reduction 15.39%, scheduler LUT reduction 35.44%, LUTRAM reduction 80%; no inference timing/energy improvement inferred. Fixed 27 commands and 125696 device-reported bytes/frame expected unchanged. DCP receipt 8074170 B SHA 8f4cdcd7f70e28b924cf5cc558d46b6d112c35d846f187d6fb3b19547da3e3a7; actual DCP not archived, must verify original owner workspace before export. All three PS init SHA256 equal old accepted boot input pins, new HWH SHA ec16ca44b7f243979bd4bbfd63055c1bb7d59f72b5e74db97069cfd33a12dbdb differs; old HWH bytes not supplied this turn. Complete XML comparison except root timestamp and indentation required on owner's exact old route archive; no unconditional FSBL reuse.

## Actual kernel-only build ACCEPTED

Exact closed config SHA 723516fa...; native compile/link/config/objcopy exits 0, no kernel warning. Independent ELF64 little-endian AArch64 symbol extraction from owner.o AND vmlinux: pixels 802816 B SHA 739006f0..., input weights 100352 B SHA 95ef0800..., output weights 1280 B SHA 3644b9a5..., records 1344 B SHA 183d26f0... all match prior accepted original. Actual BL instructions at ffff800080229358 and ffff800080229738 target ktime_get_raw ffff800080094bbc, ffff8000802297c8 targets __cond_resched ffff800080267b40. ELF allocated file-backed sections excluding .note/.note.gnu.build-id/.comment reconstruct exact Image 5500936 B SHA 7b9e4c33a57d4dfb11c649bc812182e243497c1b32eb0beb38b4ca3e2810faec; padded 6160384 B SHA 2e2c5b18f89a53c2ba8ef580ca5330563dcc215aa80562c6a049150512d5dc3e. Boot spans unchanged; disabled DT, initrd, BL33 retained, no DT enable. Header SHA 50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98, capture 86016 B, hardware_trace false. No physical inference claim.

## Next increment

[Exact export runner](../scripts/m08_application_track_a_trace_off_export.py) pins both reviewed originals, owner revision, DCP and actual snapshot (not original trace-on input). Compares complete HWH semantic tree and exact PS init pins from old route before export; copies project, reopens only accepted routed DCP, checks 13070 nets and +1.597/+0.018 timing, fan, exports bit/XSA, verifies exact embedded bit/HWH/init. Prepares new canonical secure binding inputs with trace=0, new header, Image and bit hashes; only these four fields may differ from exact old native binding. No BL31 build, loader, target access or physical authority. New five synthetic source tests; no vendor export performed by assistant. If HWH compatibility differs, stop for review, no reroute/rebuild. If export succeeds but binding fails preserve original new bit/XSA for offline review, no automatic repeat.

Board off, from v1 after exact-head CI:
```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off_export.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_trace_off_export_XXXXXXXX")"
python3 scripts/m08_application_track_a_trace_off_export.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_track_a_trace_off_export.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```
Expected five tests OK and M08_TRACK_A_TRACE_OFF_EXPORT_BINDING_INPUTS_REVIEW_ONLY (not yet observed). Share original export even if failed; preserve workspace. Next exact export/binding review then BL31-only native build, inventory and distinct cold one-shot package. M08.5.4 remains active.
