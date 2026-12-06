#!/bin/bash
# Investigation 3b, added after the sub-block result: does GMRES converge on the retained operator with no inverse at all?
S=${S:?}; M=$S/main41
run() { name=$1; shift; [ -s results/$name.json ] && return; python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until grep -q finished results/tol_done.txt 2>/dev/null; do sleep 20; done
run probe_strip $M results/strip_p30.geo 382 --budget 13 --mode compressed --spy-factor --gmres-probe
run probe_pent  $M results/pentagon.geo 500 --budget 13 --mode compressed --spy-factor --gmres-probe
run probe_chev  $M results/chevron.geo 410 --budget 13 --mode compressed --spy-factor --gmres-probe
echo done > results/probe_done.txt
