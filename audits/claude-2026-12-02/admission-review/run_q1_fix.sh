#!/bin/bash
# FIX = export of 5fe7469 with proposed-fix.patch applied; MAIN, TIGHT as in run_q1.sh.
R=results/q1; G=$R/dense.geo
run() { t=$1; root=$2; shift 2; [ -f $R/$t.json ] || python sweep.py --root $root --geo $G --freqs 2.0,2.2 --out $R/$t "$@" 2>&1 | tail -1 | cut -c1-400; }
run F_disk   $FIX  --storage disk --tmp $TIGHT --workers 2
run F_disk_2 $FIX  --storage disk --tmp $TIGHT --workers auto
run S_auto_b35 $MAIN --storage auto --tmp $TIGHT --workers 1 --budget 3.5
run C_auto_b35 $MAIN --storage auto --tmp $TIGHT --workers 2 --budget 3.5
