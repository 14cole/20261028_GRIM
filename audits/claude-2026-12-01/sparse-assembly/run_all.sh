#!/bin/bash
# GRIM_ROOT=<export of main 394f782> bash run_all.sh     one job at a time; skips finished jobs.  Best candidate setting: G_ANC=256, DELTA=0.05.
export NESTED_G_ANC=256 NESTED_DELTA=0.05; R=results
run() { t=$1; shift; [ -f $R/$t.json ] || python tree.py $R/$t.tree.json python "$@" $R/$t 2>&1 | grep -v "^ *$" | cut -c1-700; }
for i in 1 2 3; do for m in shipping nested; do run time_mixed24_${m}_$i job.py $m mixed 24 40 fixed 4; done; done

for m in shipping nested; do [ -f $R/xx_plain_$m.json ] || python job.py $m plain 120 40 fixed 4 $R/xx_plain_$m exhaustive | cut -c1-700; done
for i in 1 2 3; do for m in shipping nested; do run time_plain_${m}_$i job.py $m plain 120 40 fixed 4; done; done
for m in shipping nested; do [ -f $R/xx_shells_$m.json ] || python job.py $m inputs/two_shells.geo 10 0 fixed 4 $R/xx_shells_$m exhaustive | cut -c1-700; done
for i in 1 2 3; do for m in shipping nested; do run time_shells_${m}_$i job.py $m inputs/two_shells.geo 10 0 fixed 4; done; done
for i in 1 2 3; do for m in shipping nested; do run time_mixed12_${m}_$i job.py $m mixed 12 40 fixed 4; done; done
for s in 10 100 1000 10000; do for r in 1 all; do [ -f $R/fault_${r}_$s.json ] || NESTED_FAULT=30:$r:$s python job.py nested mixed 12 40 fixed 4 $R/fault_${r}_$s | cut -c1-500; done; done
run ref_p3_8 ref.py p3 mixed 24 8 12
run ref_p3_5 ref.py p3 mixed 24 5 8
run ref_ny ref.py nystrom mixed 24 8 10
for m in shipping nested; do run auto_mixed24_$m job.py $m mixed 24 40 auto 4; done
