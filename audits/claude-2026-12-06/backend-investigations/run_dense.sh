#!/bin/bash
# Added after the plan: forced Dense on the non-stalling shapes, to compare with Compressed on the same job at these sizes.
S=${S:?}; M=$S/main41
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run dense_chev $M results/chevron.geo 410 --budget 13 --mode dense
run dense_air  $M results/airfoil.geo 15 --budget 13 --units inches --mode dense
run dense_diel $M results/diel_auto.geo 100 --budget 13 --mode dense
echo finished
