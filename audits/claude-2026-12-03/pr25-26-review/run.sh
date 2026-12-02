#!/bin/bash
# P26 = export of 6d6ad0d, BASE = export of 043e9c8, W = admission-review/sweep.py.  One job at a time, fresh process each.
G=results/spiral.geo; run() { t=$1; root=$2; shift 2; [ -f results/$t.json ] || timeout 2400 python $W --root $root --geo $G --out results/$t "$@" 2>&1 | tail -1 | cut -c1-300; }
run p26_serial2   $P26  --freqs 9,9.2 --factorization automatic --workers 1
run p26_pool2     $P26  --freqs 9,9.2 --factorization automatic --workers auto
run p26_dense     $P26  --freqs 9 --factorization dense --workers 1
run base_auto     $BASE --freqs 9 --factorization automatic --workers 1
run p26_pool2_b9  $P26  --freqs 9,9.2 --factorization automatic --workers auto --budget 9
