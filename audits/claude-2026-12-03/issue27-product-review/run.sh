#!/bin/bash
# P=<export of 2540a9e (git archive 2540a9e tools/GHOST)>  bash run.sh
set -u
I=../issue27-retained-tile; W=../../claude-2026-12-02/admission-review/sweep.py
run() { [ -s results/$1.json ] || python $W --root $P --geo $I/results/$2 --freqs $3 --budget $4 --factorization compressed --workers $5 --no-interactive --out results/$1 2>&1 | tail -1; }
run ring_product    ring.geo     3.0,3.06 9 auto
run spiral_product  spiral.geo   9.0,9.18 9 auto
run control_product thin1500.geo 9.0,9.5  3 2
python $I/worker.py --probe --root $P --geo $I/results/ring.geo --freqs 3.0,3.06 --replay 3.0 --out results/ring_w30_product | tail -1
echo finished
