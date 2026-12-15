# Test3 structural UART gate, no target operations. Independent Python
# numerical review of original raw bytes is mandatory after host execution.
proc m085_test3_accept {text} {
    m085_qualified_accept $text
    if {[regexp -nocase {M085_TEST3 .*FAILED|M085_CAPTURE_UNAVAILABLE|M085 capture export failed|BL31: Secure code at} $text]} {
        error "Test3 firmware/owner failure"
    }
    set events {}
    set normalized [string map [list "\r" ""] $text]
    foreach line [split $normalized "\n"] {
        if {[regexp -indices {M085_TEST3} $line idx]} {
            lappend events [string trim [string range $line [lindex $idx 0] end]]
        }
    }
    if {[llength $events] ni {8 9} || [lindex $events 0] ne {M085_TEST3 PROFILE_READY; supervised cold session only}} {
        error "Test3 provider event count or readiness"
    }
    set patterns [list {^M085_TEST3 PMU_SEAL seq=([1-9][0-9]*) state=1$} \
        {^M085_TEST3 STATUS 00000040 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 OP 1 rc=0 state=1 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 ARM_WRITE a4001000 00000001 seq=([1-9][0-9]*)$} \
        {^M085_TEST3 STATUS 0000004b seq=([1-9][0-9]*)$} \
        {^M085_TEST3 OP 3 rc=0 state=2 seq=([1-9][0-9]*)$}]
    if {[llength $events] == 9} {lappend patterns {^M085_TEST3 STATUS 0000006b seq=([1-9][0-9]*)$}}
    lappend patterns {^M085_TEST3 STATUS 00000073 seq=([1-9][0-9]*)$}
    set last 0
    foreach event [lrange $events 1 end] pattern $patterns {
        if {![regexp $pattern $event -> seq] || $seq <= $last || $seq > 0xffffffff || ($last == 0 && $seq != 1)} {
            error "Test3 provider sequence or event mismatch"
        }
        set last $seq
    }
    set owner {M085 owner terminal rc=0 state=5 capture_valid=1}
    if {[regexp -all {M085 owner terminal} $text] != 1 || [string first $owner $text] < 0} {
        error "Test3 retained-success owner absent"
    }
    set lines [split $normalized "\n"]
    set starts [lsearch -all -exact $lines {M085_CAPTURE_BEGIN bytes=66048}]
    set ends [lsearch -all -exact $lines M085_CAPTURE_END]
    if {[regexp -all {M085_CAPTURE_BEGIN} $text] != 1 || [regexp -all {M085_CAPTURE_END} $text] != 1 ||
        [llength $starts] != 1 || [llength $ends] != 1 || [lindex $ends 0]-[lindex $starts 0] != 1033} {
        error "Test3 capture frame incomplete or repeated"
    }
    foreach row [lrange $lines [expr {[lindex $starts 0]+1}] [expr {[lindex $ends 0]-1}]] {
        if {![regexp {^[0-9a-f]{128}$} $row]} {error "Test3 capture row malformed"}
    }
    set prev -1
    foreach marker [list {M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled} \
        [lindex $events 0] {M085_CSR_PROBE LINUX_CLAIM BEGIN; ARM disabled} \
        {M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled} \
        {*}[lrange $events 1 end] $owner M085_RESEARCH_INIT {M085_CAPTURE_BEGIN bytes=66048} \
        M085_CAPTURE_END M085_INIT_IDLE_NO_COMMANDS] {
        set at [string first $marker $text]
        if {$at <= $prev || $at != [string last $marker $text]} {error "Test3 marker order or repetition"}
        set prev $at
    }
}
