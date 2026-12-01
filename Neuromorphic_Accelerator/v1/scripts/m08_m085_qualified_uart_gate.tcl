# Offline text acceptance used by the generated runner at the existing idle gate.
# No target access or new authorization. Full callback values independently
# reviewed by m08_m085_qualified_uart_review.py after the original is captured.
proc m085_qualified_accept {text} {
    if {[regexp -nocase {M085_STARTUP_QUALIFY FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|PANIC|SError|unhandled exception|M085_CAPTURE_(BEGIN|END)|M085_SYSFS_MOUNT_FAILED} $text]} {
        error "qualified UART fault"
    }
    set expected [list {M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled} \
        {M085_STARTUP_QUALIFY BEGIN; ARM disabled} \
        {M085_CSR_READ_BEGIN a4001010} {M085_CSR_READ_VALUE a4001010 00000040} \
        {M085_CSR_READ_BEGIN a40010f0} {M085_CSR_READ_VALUE a40010f0 4d080000} \
        {M085_CSR_READ_BEGIN a40010e0} {M085_CSR_READ_VALUE a40010e0 4d090001} \
        {M085_STARTUP_QUALIFY WRITE a40010e0 4d085101} \
        {M085_CSR_READ_BEGIN a40010e0} {M085_CSR_READ_VALUE a40010e0 4d090003} \
        {M085_STARTUP_QUALIFY PASS; ARM disabled}]
    foreach phase {EL3_BOOT LINUX_CLAIM} {
        lappend expected "M085_CSR_PROBE $phase BEGIN; ARM disabled" \
            {M085_CSR_READ_BEGIN a4001010} {M085_CSR_READ_VALUE a4001010 00000040} \
            {M085_CSR_READ_BEGIN a40010f0} {M085_CSR_READ_VALUE a40010f0 4d08c000} \
            {M085_CSR_READ_BEGIN a40010e0} {M085_CSR_READ_VALUE a40010e0 4d090003} \
            "M085_CSR_PROBE $phase PASS status=00000040; ARM disabled"
    }
    lappend expected M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS
    set actual {}
    foreach line [split $text "\n"] {
        if {[regexp -indices {M085_(CSR_READ_|CSR_PROBE |STARTUP_QUALIFY )} $line idx]} {
            set event [string trim [string range $line [lindex $idx 0] end]]
            if {[string match M085_CSR_READ_* $event]} {
                if {![regexp {^M085_CSR_READ_(BEGIN|VALUE) ([0-9a-f]{8})( ([0-9a-f]{8}))?$} $event -> kind addr rest value] ||
                    ($kind eq "BEGIN" && $rest ne "") || ($kind eq "VALUE" && $rest eq "")} {
                    error "malformed CSR callback"
                }
                # The accepted firmware logs PS/XMPU checks as callbacks too.
                # Keep secure page events, reject arbitrary callback addresses.
                if {![string match a4001* $addr]} {
                    if {$addr ni {ffd80000 ff5e0078 ff5e00ac ff180090 ff180094 ff5e00c0 fd1a0100 fd615000 fd380000 fd380014 ffd80048 ffca3010 fd030000 fd03000c fd030020 fd030010 fd030100 fd030104 fd030108 fd03010c fd03011c fd03012c fd03013c fd03014c fd03015c fd03016c fd03017c fd03018c fd03019c fd0301ac fd0301bc fd0301cc fd0301dc fd0301ec fd0301fc}} {
                        error "foreign CSR callback address"
                    }
                    continue
                }
            }
            lappend actual $event
        } else {
            foreach marker {{M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled} M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS} {
                if {[string first $marker $line] >= 0} {
                    if {[string first $marker $line] != [string last $marker $line]} {error "repeated boot marker"}
                    lappend actual $marker
                }
            }
        }
    }
    if {$actual ne $expected} {error "qualified UART phase/order/value mismatch"}
}
