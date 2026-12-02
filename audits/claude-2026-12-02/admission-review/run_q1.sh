#!/bin/bash
# MAIN = export of 5fe7469; TIGHT, BIG = mounted scratch volumes (ext4 loop images; see REPORT).  One job at a time, fresh process each.
R=results/q1; mkdir -p $R; G=$R/dense.geo; [ -f $G ] || python geos.py dense 10000 $G
run() { t=$1; shift; [ -f $R/$t.json ] || python sweep.py --root $MAIN --geo $G --freqs 2.0,2.2 --out $R/$t "$@" 2>&1 | tail -1 | cut -c1-400; }
run S_disk   --storage disk --tmp $TIGHT --workers 1
run C_disk   --storage disk --tmp $TIGHT --workers 2
run Ca_disk  --storage disk --tmp $TIGHT --workers auto
run W_disk   --storage disk --tmp $BIG   --workers 2
run S_auto   --storage auto --tmp $TIGHT --workers 1
run C_auto   --storage auto --tmp $TIGHT --workers 2
run W_auto   --storage auto --tmp $BIG   --workers 2
run S_auto_b45 --storage auto --tmp $TIGHT --workers 1 --budget 4.5
run C_auto_b45 --storage auto --tmp $TIGHT --workers 2 --budget 4.5
run C_disk_2 --storage disk --tmp $TIGHT --workers 2
