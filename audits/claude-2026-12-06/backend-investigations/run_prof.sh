#!/bin/bash
# Investigation 1: stack sampling and CPU/wall on Compressed jobs. Sampling adds overhead; times here are not compared with other runs.
S=${S:?}; M=$S/main41
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/probe_done.txt ]; do sleep 20; done
run prof_air  $M results/airfoil.geo 15 --budget 13 --units inches --sample
run prof_chev $M results/chevron.geo 410 --budget 6 --sample
run prof_diel $M results/diel_auto.geo 100 --budget 6 --sample
echo finished
