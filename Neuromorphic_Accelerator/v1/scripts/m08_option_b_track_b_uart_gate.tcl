# NBO1 UART-only gate. Structural capture, not numerical acceptance.
proc nbo1_accept {text} {
    set text [string map [list "\r" ""] $text]
    if {[regexp -nocase {kernel panic|(^|[[:space:]])PANIC([[:space:]:]|$)|\mSError\M|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_OPTION_B_SYSFS_FAILED|M08_OPTION_B_CAPTURE_UNAVAILABLE|NBO1 op=[123] rc=-[0-9]+|NBO1 op=2 rc=0|M08_OPTION_B_OWNER terminal rc=-[0-9]+} $text]} {error "NBO1 terminal fault"}
    set last -1
    foreach marker [list {M085 JTAG STAGING ONLY} {M085 JTAG FINAL DENY HANDOFF} \
        {M085_STARTUP_QUALIFY PASS; ARM disabled} \
        {NBO1 boot payload hashes verified; ARM not yet attempted} \
        {M08_OPTION_B_OWNER terminal rc=0 frames=1 capture=1 retained=1} \
        M08_OPTION_B_INIT M08_OPTION_B_CAPTURE_BEGIN M08_OPTION_B_CAPTURE_END \
        M08_OPTION_B_IDLE_NO_COMMANDS] {
        set at [string first $marker $text]
        if {$at <= $last || $at != [string last $marker $text]} {error "NBO1 missing/repeated/out-of-order marker: $marker"}
        set last $at
    }
    set entries [regexp -all -inline {NBO1 op=[^\n]*} $text]
    if {[llength $entries]!=2 ||
        ![regexp {^NBO1 op=1 rc=0 state=1 seq=([1-9][0-9]*)$} [lindex $entries 0] -> claim] ||
        ![regexp {^NBO1 op=3 rc=0 state=3 seq=([1-9][0-9]*)$} [lindex $entries 1] -> arm] ||
        $arm <= $claim || $arm > 4294967295} {error "NBO1 CLAIM/ARM evidence"}
    set a [string first [lindex $entries 0] $text]
    set b [string first [lindex $entries 1] $text]
    if {$a <= [string first {NBO1 boot payload hashes verified;} $text] ||
        $b <= $a || $b >= [string first {M08_OPTION_B_OWNER terminal} $text]} {error "NBO1 provider order"}
    set lines [split $text "\n"]
    set begin [lsearch -exact $lines M08_OPTION_B_CAPTURE_BEGIN]
    set end [lsearch -exact $lines M08_OPTION_B_CAPTURE_END]
    if {$begin<0 || $end-$begin!=9850} {error "NBO1 capture line count"}
    set count 0
    foreach line [lrange $lines [expr {$begin+1}] [expr {$end-1}]] {
        set want [expr {min(128,1260616-$count)}]
        if {[string length $line]!=$want || ![regexp {^[0-9a-f]+$} $line]} {error "NBO1 capture hex extent"}
        incr count [string length $line]
    }
    if {$count!=1260616} {error "NBO1 capture byte count"}
}
proc nbo1_wait {uart} {
    set end [expr {[clock milliseconds]+240000}]
    while {[clock milliseconds] < $end} {
        set text [m085_uart $uart]
        if {[regexp -nocase {kernel panic|(^|[[:space:]])PANIC([[:space:]:]|$)|\mSError\M|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_OPTION_B_SYSFS_FAILED|M08_OPTION_B_CAPTURE_UNAVAILABLE|NBO1 op=[123] rc=-[0-9]+|NBO1 op=2 rc=0|M08_OPTION_B_OWNER terminal rc=-[0-9]+} $text]} {
            error "NBO1 terminal fault; power off without retry"
        }
        if {[regexp -all {M085 JTAG STAGING ONLY} $text]>1 ||
            [regexp -all {NBO1 boot payload hashes verified;} $text]>1} {error "NBO1 repeated boot"}
        if {[string first M08_OPTION_B_IDLE_NO_COMMANDS $text]>=0} {
            nbo1_accept $text
            m085_log "NBO1 structural capture complete; independent numerical review required"
            return
        }
        after 250
    }
    error "NBO1 UART timeout; power off"
}
