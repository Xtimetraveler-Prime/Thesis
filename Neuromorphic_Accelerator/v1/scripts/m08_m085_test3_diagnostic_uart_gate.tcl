# Distinct diagnostic UART gate; no target accesses. Original Test3 success
# acceptance is unchanged. Terminal evidence NEVER returns workload success.
proc m085_diag_terminal {text} {
    set text [string map [list "\r" ""] $text]
    set entries {}
    foreach line [split $text "\n"] {
        if {[regexp -indices {M085_TEST3 |M085_DIAG } $line idx]} {
            set row [string trim [string range $line [lindex $idx 0] end]]
            if {[regexp -all {M085_TEST3 |M085_DIAG } $line] != 1} {error "repeated provider marker on line"}
            lappend entries $row
        }
    }
    set ready {M085_DIAG PROFILE_READY}
    if {[lsearch -all -exact $entries $ready] ne {1} ||
        [lindex $entries 0] ne {M085_TEST3 PROFILE_READY; supervised cold session only}} {
        error "diagnostic profile missing or repeated"
    }
    set failpat {^M085_TEST3 PMU_FAILED seq=([1-9][0-9]*) rc=0 status=00000001 state=2 reason=3 event=([45])$}
    set index -1
    for {set i 2} {$i < [llength $entries]} {incr i} {
        if {[regexp $failpat [lindex $entries $i] -> seq event]} {
            if {$index >= 0} {error "repeated failed LIVE"}
            set index $i
        }
    }
    if {$index < 0 || $seq > 0xffffffff || [llength $entries] != $index+3} {
        error "missing, repeated or nonterminal failure"
    }
    # The expected active workload prefix; earlier failure remains incomplete
    # evidence and is preserved, not promoted to this structural gate.
    set prefix [lrange $entries 2 [expr {$index-1}]]
    set pats [list {^M085_TEST3 PMU_SEAL seq=([1-9][0-9]*) state=1$} \
        {^M085_TEST3 STATUS 00000040 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 OP 1 rc=0 state=1 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 ARM_WRITE a4001000 00000001 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 STATUS 0000004b seq=([1-9][0-9]*)$} \
        {^M085_TEST3 OP 3 rc=0 state=2 seq=([1-9][0-9]*)$}]
    if {[llength $prefix] == 8} {lappend pats {^M085_TEST3 STATUS 0000006b seq=([1-9][0-9]*)$}}
    lappend pats {^M085_TEST3 STATUS 00000073 seq=([1-9][0-9]*)$}
    if {[llength $prefix] != [llength $pats]} {error "unexpected provider prefix"}
    set last 0
    foreach row $prefix pat $pats {
        if {![regexp $pat $row -> n] || $n <= $last || $n >= $seq || ($last==0 && $n!=1)} {
            error "provider sequence mismatch"
        }
        set last $n
    }
    set diag [lindex $entries [expr {$index+1}]]
    set live [lindex $entries [expr {$index+2}]]
    if {$live ne "M085_TEST3 LIVE_FAILED state=5 seq=$seq"} {error "missing terminal LIVE failure"}
    set kind UNAVAILABLE
    if {$diag ne "M085_DIAG UNAVAILABLE seq=$seq event=$event"} {
        set pat {^M085_DIAG COMPLETE seq=([1-9][0-9]*) event=([45]) bank=([12]) status=([0-9a-f]{8}) base=([0-9a-f]{8}) isr=([0-9a-f]{8}) raw1=([0-9a-f]{8}) raw2=([0-9a-f]{8}) xppu_offset=([0-9a-f]{8})$}
        if {![regexp $pat $diag -> ds de bank status base isr raw1 raw2 offset] ||
            $ds ne $seq || $de ne $event || $bank != 6-$event} {error "malformed diagnostic record"}
        foreach name {status base isr raw1 raw2 offset} {scan [set $name] %x $name}
        if {$base != 0} {
            if {$event != 5 || !($status & 0x03000000) || !$isr ||
                !(($base>=0xfd000000 && $base<=0xfd050000 && !($base&0xffff)) ||
                   $base==0xfd5d0000 || $base==0xffa70000 || $base==0xff980000)} {
                error "inconsistent diagnostic XPU"
            }
        } elseif {$isr || $raw1 || $raw2 || $offset} {error "raw XPU without instance"}
        if {$base!=0xff980000 && $offset} {error "unexpected XPPU offset"}
        set kind COMPLETE
    }
    if {[regexp {M085_CAPTURE_(BEGIN|END)} $text]} {error "capture on fault path"}
    # Reuse original startup/probe policy but omit the failure-only capture
    # marker from the modified Test3 qualified gate's event inventory.
    m085_qualified_accept [string map [list M085_CAPTURE_UNAVAILABLE ""] $text]
    set prev -1
    foreach marker [list {M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled} \
        [lindex $entries 0] $ready {M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled} \
        {*}$prefix [lindex $entries $index] $diag $live \
        {M085 owner terminal rc=-1 state=6 capture_valid=0} \
        M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS] {
        set at [string first $marker $text]
        if {$at <= $prev || $at != [string last $marker $text]} {error "terminal marker order or repetition"}
        set prev $at
    }
    if {[regexp -all {M085 owner terminal} $text]!=1} {error "repeated owner terminal"}
    return $kind
}

proc m085_diag_wait {uart} {
    set end [expr {[clock milliseconds]+90000}]
    set fault_end 0
    while {[clock milliseconds] < $end} {
        set text [m085_uart $uart]
        if {[regexp -nocase {(^|[[:space:]])PANIC([[:space:]:]|$)|\mSError\M|unhandled exception|M085_SYSFS_MOUNT_FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|M085_STARTUP_QUALIFY FAILED|PANIC in EL3|Unhandled SError|M085 capture export failed|M085_TEST3 PMU_TRANSPORT_FAILED|BL31: Secure code at} $text]} {
            error "Diagnostic safety/transport fault; power off without retry"
        }
        if {[regexp -all {M085 JTAG STAGING ONLY} $text]>1 ||
            [regexp -all {M085_TEST3 PROFILE_READY} $text]>1} {error "Repeated boot; power off"}
        if {[regexp {M085_TEST3 PMU_FAILED} $text] && !$fault_end} {
            # A completed malformed failure line must not open a drain window.
            if {[regexp {M085_TEST3 PMU_FAILED[^\n]*\n} $text] &&
                ![regexp {M085_TEST3 PMU_FAILED seq=[1-9][0-9]* rc=0 status=00000001 state=2 reason=3 event=[45]\r?\n} $text]} {
                error "Unexpected PMU failure reply; power off without retry"
            }
            set fault_end [expr {[clock milliseconds]+3000}]
            m085_log "Terminal PMU failure observed; bounded UART drain only"
        }
        if {$fault_end} {
            if {[string first M085_INIT_IDLE_NO_COMMANDS $text]>=0} {
                set kind [m085_diag_terminal $text]
                m085_log "DIAGNOSTIC_EVIDENCE_$kind; workload FAILED; no retry"
                error "Test3 diagnostic terminal $kind; workload FAILED"
            }
            if {[clock milliseconds]>=$fault_end} {error "Diagnostic terminal drain timeout; power off"}
        } else {
            if {[regexp {M085_TEST3 .*FAILED|M085_CAPTURE_UNAVAILABLE|M085_DIAG (COMPLETE|UNAVAILABLE)} $text]} {
                error "Unexpected failure; power off without retry"
            }
            if {[string first M085_INIT_IDLE_NO_COMMANDS $text]>=0} {
                if {[regexp -all {M085_DIAG PROFILE_READY} $text]!=1} {error "missing diagnostic profile"}
                m085_test3_accept $text
                m085_log "Diagnostic profile numerical capture observed; independent review required"
                return
            }
        }
        after 250
    }
    error "Diagnostic host timeout; power off"
}
