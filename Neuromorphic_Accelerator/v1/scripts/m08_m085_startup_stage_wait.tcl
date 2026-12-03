# Read-only diagnostics before the unchanged exact M08W gate.
# No programming or release here. The caller retains its 60s deadline.
proc m085_wait_stage {s uart launch budget_ms} {
    set previous {}
    set observed 0
    set pointer unread
    set count 0
    set bytes 0
    while {[clock milliseconds]-$launch < $budget_ms} {
        if {[catch {m085_word 0xffd80048} ptr]} {
            set pointer read_error
        } else {
            set pointer [format %08x $ptr]
        }
        set text [m085_uart $uart]
        set bytes [string length $text]
        set count [regexp -all {M085 JTAG STAGING ONLY} $text]
        set key [list $pointer $count]
        if {$key ne $previous} {
            m085_log "STAGE_OBS pointer=$pointer uart_bytes=$bytes marker_count=$count"
            set previous $key
        }
        # Capture a forensic snapshot even when UART is completely missing.
        # This is NOT the validated stage_before.bin and cannot permit release.
        if {$pointer eq "fffe9e00" && !$observed} {
            set observed 1
            if {[catch {
                set words [m085_words 0xfffe9e00 34]
                set f [open [file join $s stage_observed.bin] {WRONLY CREAT EXCL}]
                fconfigure $f -translation binary -encoding binary
                try {puts -nonewline $f [binary format i* $words]} finally {close $f}
            } why]} {
                m085_log "STAGE_SNAPSHOT_FAILED: $why"
            } else {
                m085_log "STAGE_SNAPSHOT_OBSERVED (not release evidence)"
            }
        }
        if {$count > 1} {error "Repeated FSBL staging UART marker; no release"}
        if {$pointer eq "fffe9e00" && $count == 1} {
            m085_stage [file join $s stage_before.bin]
            m085_log "STAGE_VALIDATED pointer=$pointer uart_bytes=$bytes marker_count=$count"
            return
        }
        after 250
    }
    m085_log "STAGE_TIMEOUT pointer=$pointer uart_bytes=$bytes marker_count=$count"
    error "FSBL staging marker/record absent; no release"
}
