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
