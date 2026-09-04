set speed 9999
set throttle off
array set ::lo {0 0 1 1 2 2 3 3 4 4 5 5}
array set ::hi {0 0 1 0 2 0 3 0 4 0 5 0}
array set ::cur {0 0 1 1 2 2 3 3 4 4 5 5}
array set ::readbank {}
array set ::readcount {}
array set ::rwp {}
set ::events {}
for {set w 0} {$w < 6} {incr w} {
  set ::readbank($w) 1
  set ::readcount($w) 1
  lappend ::events [list 0 $w $w [expr {$w*0x2000}]]
}
proc tickval {} { return [expr {[peek 0xD3FA] + 256*[peek 0xD3FB]}] }
proc arm_read {w} {
  if {[info exists ::rwp($w)] && $::rwp($w) ne ""} { catch {debug remove_watchpoint $::rwp($w)} }
  set ::rwp($w) ""
  set b $::cur($w)
  if {[info exists ::readbank($b)]} { return }
  set a0 [expr {$w * 0x2000}]
  set a1 [expr {$a0 + 0x1fff}]
  set cmd [format {mark_read %d} $w]
  set ::rwp($w) [debug watchpoint create -type read_mem -address [list $a0 $a1] -condition {[watch_in_slot 2 X]} -command $cmd -once true]
}
proc mark_read {w} {
  set b $::cur($w)
  set ::readbank($b) 1
  if {[info exists ::readcount($b)]} { incr ::readcount($b) } else { set ::readcount($b) 1 }
  lappend ::events [list [tickval] $b $w $::wp_last_address]
  set ::rwp($w) ""
}
proc trace_mapper {} {
  set a $::wp_last_address
  set w [expr {(($a >> 11) & 7) - 2}]
  if {$w < 0 || $w > 5} { return }
  set v $::wp_last_value
  if {$a & 1} { set ::hi($w) [expr {$v & 0x3f}] } else { set ::lo($w) $v }
  set ::cur($w) [expr {($::lo($w) + 256*$::hi($w)) % 1024}]
  arm_read $w
}
foreach r {{0x1000 0x3fff} {0x5000 0x7fff} {0x9000 0xbfff} {0xd000 0xffff}} {
  debug watchpoint create -type write_mem -address $r -condition {[watch_in_slot 2 X]} -command {trace_mapper}
}
# arm initial non-boot windows conservatively
for {set w 0} {$w < 6} {incr w} { arm_read $w }
after time 500 {
  set f [open /mnt/data/reachable_reads_v011.csv w]
  puts $f "tick,bank,window,address"
  foreach e $::events { puts $f [join $e ,] }
  close $f
  set g [open /mnt/data/reachable_banks_v011.txt w]
  foreach b [lsort -integer [array names ::readbank]] { puts $g $b }
  close $g
  exit
}
