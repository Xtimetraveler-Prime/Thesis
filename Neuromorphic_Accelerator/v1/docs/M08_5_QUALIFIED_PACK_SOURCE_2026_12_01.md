# M08.5 — qualified offline commissioning source candidate

This increment implements the next source task from the [authoritative handoff](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md). No native build or board operation is requested. Exact accepted route and TF-A originals are pinned to functional revision 21e37d0cd8a3fb8d49a32f6878c110352eac8f5d, separately from the current packaging revision. The historical startup pack and physical launcher are unchanged.

The distinct offline pack script validates exact archive identities and ledgers, all 24 route and 14 TF-A input bytes at the accepted owner revision and current checkout, retained DCP, PS init identities, realized qualification binding, vendor pins, actual ELF/LOAD bytes and the six unchanged prior payloads. Only a verified DCP copy is opened in Vivado 2025.2; the native export checks route 19626/19626, clock, timing, DRC, methodology and fan. New bit identity is measured, not assumed. LOAD0 0x1000/53248 RX; LOAD1 0xe000/77824 RW with 13595 file bytes and zero-fill. Six debugger staging reads total 5423868 bytes, not HP0 traffic.

The original runner is preserved and a new runner derived by exact anchors. Both the new Tcl text gate and independent Python UART reviewer require the ordered secure qualification/write/probe sequence, all six sets of actual PS/XMPU callback reads with exact masks and final deny markers. The Python reviewer additionally checks base boot evidence and retains partial first-cause/gate observations. The second source increment also parses the same immutable archive bytes that were hashed, verifies native ledger counts and tests real ELF program-header materialization, unsafe tar members, complete synthetic pack orchestration and preservation of a bitstream after a simulated packaging failure. These are source tests, not actual native export or board evidence. No host launcher is authorized for this pack until the actual original export archive is returned and reviewed, and new exact launch identities are committed. The existing launcher pins the historical bundle and is not to be used for the qualified pack.

## Owner local source tests (no board)

    cd ~/Git/Thesis
    git status --short
    git fetch origin
    git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
    git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
    cd Neuromorphic_Accelerator/v1
    export PYTHONDONTWRITEBYTECODE=1
    python3 -m unittest discover -s tests -p 'test_m08_m085_qualified_probe_pack.py' -v
    python3 -m unittest discover -s tests -v

## One offline export only, after source review and tests pass

Board off; no XSDB or physical test. Use exact original owner directories already retained. Do not repeat prior builds.

    if [ -f "$HOME/Vivado/2025.2/Vivado/settings64.sh" ]; then
        source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
    else
        source "$HOME/Vivado/2025.2/settings64.sh"
    fi
    BASE="$HOME/Thesis_Evidence/M08"
    PACK_OUT=$(mktemp -d "$BASE/m08_m085_qualified_probe_pack_XXXXXXXX")
    python3 scripts/m08_m085_qualified_probe_pack.py --evidence-root "$BASE" --out "$PACK_OUT"
    cat "$PACK_OUT/receipt/result.json"
    (cd "$PACK_OUT/receipt" && sha256sum -c SHA256SUMS)
    sha256sum "$PACK_OUT/original_qualified_probe_pack.tar.gz"

Return the original archive even on failure. Expected OFFLINE_QUALIFIED_PROBE_PACK_PASS, all authorization flags false. If only packaging fails after export, preserve the DCP copy, bit and original archive; do not rerun export until the exact artifact is reviewed and a recovery decision made. No physical Test2 before independent original review and explicit owner cold approval. Then exact qualified host launcher binding, board-off XSDB smoke, exclusive UART/private PTY, one supervised cold Test2, bounded provider, Test3 actual HP0 and Test4 full original inference. No ARM or physical DDR inference claim at this source increment.

## First owner offline attempt — source parser failure, no export

Original `original_qualified_probe_pack.tar.gz` 118863 bytes, SHA256 `ba43f0d7044dfebb4d11dd6ca6e37060058231e764c7a02a52d36b24afefe822`: 68 unique safe members, 59 files, complete 58/58 SHA ledger and 56/56 committed input Git blob identities independently matched revision `8a34331ce579adb75459082c4196a2e16b2f1b80`. Result `INCOMPLETE`, `bitstream_created=false`, all authorization flags false, error `realized startup binding absent: accel/startup_qualify`. The owner reports board off. No native export logs, bitstream or new hardware evidence. Earlier route and BL31 receipts remain accepted offline. The old preflight searched individual physical lines for both pins, which can reject generated multiline Tcl. Actual realized Tcl is not in this failed archive, so its precise formatting has not been independently re-observed in this chat. New static parser recognizes Tcl continuation and literal pin arguments, requires all five exact disjoint startup/retention nets, rejects comments, partial/wrong/foreign/duplicate connections, and archives the original realized Tcl and native result before parsing. Retains prior original runner and manifest before their own validation and marks failure stage. Synthetic regressions exercise multiline format and failure preservation; exact owner-native format remains to be verified on the next offline attempt. No reroute or firmware build; fresh output directory only; keep board off and return the complete original archive even on failure. Prior failed archive stays immutable.

## Second owner attempt — native bitstream exported, false-negative host marker

Original `m08_m085_qualified_probe_pack_oE4txwoz/original_qualified_probe_pack.tar.gz` 642944 bytes SHA256 `72ab786d2ad047422c94077baf4706b136af16d179eb8e53e5958e170ee8b01e`; 86 safe unique members, 77 files, 76/76 ledger and 56/56 Git input blobs at `9bcac3f29119815caddab4d3f5c6fc43039b6258`. Original native Tcl now present and all five exact startup/reset nets pass. Native Vivado 2025.2 export exit=0; bitgen successful; 19626/19626 fully routed, 0 errors; DRC/methodology 0; 10 ns, setup +0.643 ns, hold +0.010 ns; GND OBUF A12 LVCMOS33; original and copied DCP unchanged before/after. Exact bit 7797837 bytes SHA256 `53c3a274f24d41c0ea613d7a8afd360fc160bb3c91aad36d05f081156b1c6478`, header xck26-sfvc784-2LV-c, 2026/12/01 08:56:24. Result remains INCOMPLETE/OFFLINE_EXPORT with bitstream_created=true and all authorization flags false. Root cause: marker counted as substring, including Vivado's echoed Tcl `# puts` command as well as standalone output. Fix counts exact standalone marker and unique final exit=0; verifies checkpoint and export source. Explicit `--recover-reviewed-export` mode pins the original archive, exact bit and old source revision, revalidates current native route, prior pack and qualified BL31, compares unchanged source/evidence, copies original export reports and embeds original archive, never invokes Vivado. Regression cases cover echoed command, missing/duplicate marker or exit, altered source/bit/checkpoint/evidence/stage. Owner must run recovery in a fresh output directory with board off, preserving both original attempts; upload resulting complete original archive. No new export or board test; final bundle identity and physical launcher binding are pending.

## Recovered offline pack accepted; physical launcher preflight

Original recovered pack 3769959 bytes SHA256 `425630af5bc3a9c1b8dd3b24e37bcf4f15aac2875b15be3d67478a2320d83dcf`, 99 unique members, 89 regular files, 88/88 ledger, 56/56 input Git blob hashes at `73673cf48e5784e7e046de098d1ba0b2b4c40d2c`. COMPLETE / OFFLINE_QUALIFIED_PROBE_PACK_PASS, embedded exact prior export archive, all export artifacts unchanged; actual ELF PT_LOAD RX 0x1000 53248 and RW 0xe000 13595 file/77824 memory including zero-fill independently match staged files. All eight payloads match accepted identities, six debugger staging ranges total 5423868. Manifest SHA `a317ba811a94b5888e2249c3db3569cecb57d215babf6ea19b41d024d6f27793`, original qualified runner SHA `446336035e9c63b9bfe37d5aac13d6b03b8af2ef85bde370e48084b763e90ac4`, derived with exact stage helper SHA `382256593242cacb91aad5620f2130764190514b21efb90b20a01e22269c1f2b` (14578 bytes), independently definitions-only tclsh PASS. Original runner diff limited to exact artifact substitutions, one LOAD address, failure/qualified gate; single release and no target writes after release retained. Packaging revision CI 18/18 success. New separate qualified host launcher pins these exact identities, validates original safe ledger, current/archived Git source bytes (historical host only three exact dependency-injection substitutions), derives and checks Tcl offline, reuses established exclusive UART and PTY mechanism without relaxing old profile. Physical execution stages payloads only from immutable accepted archive into private session; CLI requires independently reviewed exact owner preflight and explicit cold approval; review SHA initially None (fails before UART/XSDB). Board-off preflight invokes only the proven puts/flush/exit smoke, archives original/derived Tcl, manifest, sources, syntax and smoke logs even on failure. No board connection authorized yet. Owner returns original preflight archive before cold Test2. No new native work.
