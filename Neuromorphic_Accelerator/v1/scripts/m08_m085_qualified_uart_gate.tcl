# Offline text acceptance used by the generated runner at the existing idle gate.
# No target access or new authorization. Independent Python review is still
# required on the original capture, including the base ten boot PS rows.
proc m085_qualified_read {addr mask value} {
    return [list [list exact "M085_CSR_READ_BEGIN $addr"] \
        [list masked "M085_CSR_READ_VALUE $addr " $mask $value]]
}

proc m085_qualified_policy {} {
    # m085_probe_ps and m085_hp0_policy_matches: exact order and masks.
    set rows {}
    foreach {addr mask value} {
        ffd80000 0x00000010 0x00000010
        ff5e0078 0x013f3f07 0x01010a00
        ff5e00ac 0x01003f07 0x01000a02
        ff180090 0x000000fe 0x000000c0
        ff180094 0x000000fe 0x000000c0
        ff5e00c0 0x013f3f07 0x01010a00
        fd1a0100 0x00001f80 0x00000000
        fd615000 0x00000300 0x00000200
        fd380000 0x00000003 0x00000000
        fd380014 0x00000003 0x00000000
        ffd80048 0xffffffff 0
        ffca3010 8 8
        fd030000 0xffffffff 8
        fd03000c 0xffffffff 0x100000
        fd030020 0xffffffff 1
        fd030010 0xffffffff 0
        fd030100 0xffffffff 0x7fe
        fd030104 0xffffffff 0x7fe
        fd030108 0xffffffff 0x03ff0280
        fd03010c 0xffffffff 7
    } {
        lappend rows {*}[m085_qualified_read $addr $mask $value]
    }
    for {set i 1} {$i < 16} {incr i} {
        lappend rows {*}[m085_qualified_read [format %08x [expr {0xfd03010c + 16*$i}]] 1 0]
    }
    return $rows
}

proc m085_qualified_accept {text} {
    if {[regexp -nocase {M085_STARTUP_QUALIFY FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|(^|[[:space:]])PANIC([[:space:]:]|$)|\mSError\M|unhandled exception|M085_CAPTURE_(BEGIN|END)|M085_SYSFS_MOUNT_FAILED} $text]} {
        error "qualified UART fault"
    }
    set expected [list [list exact {M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled}] \
        [list exact {M085_STARTUP_QUALIFY BEGIN; ARM disabled}]]
    lappend expected {*}[m085_qualified_policy] \
        {*}[m085_qualified_read a4001010 0xffffffff 0x40] \
        {*}[m085_qualified_read a40010f0 0xffffffff 0x4d080000] \
        {*}[m085_qualified_read a40010e0 0xffffffff 0x4d090001] \
        [list exact {M085_STARTUP_QUALIFY WRITE a40010e0 4d085101}] \
        {*}[m085_qualified_read a40010e0 0xffffffff 0x4d090003] \
        {*}[m085_qualified_policy] [list exact {M085_STARTUP_QUALIFY PASS; ARM disabled}]
    foreach phase {EL3_BOOT LINUX_CLAIM} {
        lappend expected [list exact "M085_CSR_PROBE $phase BEGIN; ARM disabled"] \
            {*}[m085_qualified_policy] \
            {*}[m085_qualified_read a4001010 0xffffffff 0x40] \
            {*}[m085_qualified_read a40010f0 0xffffffff 0x4d08c000] \
            {*}[m085_qualified_policy] \
            {*}[m085_qualified_read a40010e0 0xffffffff 0x4d090003] \
            [list exact "M085_CSR_PROBE $phase PASS status=00000040; ARM disabled"]
    }
    foreach marker {M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS} {
        lappend expected [list exact $marker]
    }
    set actual {}
    foreach line [split $text "\n"] {
        if {[regexp -indices {M085_(CSR_|STARTUP_QUALIFY)} $line idx]} {
            lappend actual [string trim [string range $line [lindex $idx 0] end]]
        } else {
            foreach marker {{M08.5 BL31 BUILD ONLY: lifecycle dispatch restricted; ARM disabled} M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS} {
                if {[string first $marker $line] >= 0} {
                    if {[string first $marker $line] != [string last $marker $line]} {error "repeated boot marker"}
                    lappend actual $marker
                }
            }
        }
    }
    if {[llength $actual] != [llength $expected]} {error "qualified UART event count mismatch"}
    set i 0
    foreach observed $actual spec $expected {
        lassign $spec kind prefix mask value
        if {$kind eq "exact"} {
            if {$observed ne $prefix} {error "qualified UART event $i mismatch: $prefix"}
        } else {
            set word [string range $observed [string length $prefix] end]
            if {[string first $prefix $observed] != 0 || ![regexp {^[0-9a-f]{8}$} $word]} {
                error "qualified UART event $i malformed: $prefix"
            }
            scan $word %x read
            if {($read & $mask) != $value} {error "qualified UART event $i value mismatch: $prefix"}
        }
        incr i
    }
}
