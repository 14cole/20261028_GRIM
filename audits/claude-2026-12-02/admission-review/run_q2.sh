#!/bin/bash
# MAIN = export of 5fe7469, BASE = export of 63623b7.  One job at a time, fresh process each.
R=results/q2; mkdir -p $R; G=$R/thin.geo; [ -f $G ] || python geos.py thin 6000 $G
run() { t=$1; root=$2; shift 2; [ -f $R/$t.json ] || python sweep.py --root $root --geo $G --freqs 9,9.5,10,10.5 --factorization compressed --basis 1 --budget 11 --no-interactive --out $R/$t "$@" 2>&1 | tail -1 | cut -c1-400; }
run serial_main $MAIN --workers 1
run serial_base $BASE --workers 1
run base_1 $BASE --workers auto
run main_1 $MAIN --workers auto
run main_2 $MAIN --workers auto
run base_2 $BASE --workers auto
# control: a body priced by the hierarchical forecast, where the two versions reserve the same
G=$R/mixed.geo; [ -f $G ] || python geos.py mixed 20 8 8 $G
runc() { t=$1; root=$2; shift 2; [ -f $R/$t.json ] || python sweep.py --root $root --geo $G --freqs 17,18,19,20 --factorization compressed --basis 3 --budget 6 --no-interactive --out $R/$t "$@" 2>&1 | tail -1 | cut -c1-400; }
runc control_serial_main $MAIN --workers 1
runc control_base $BASE --workers auto
runc control_main $MAIN --workers auto
