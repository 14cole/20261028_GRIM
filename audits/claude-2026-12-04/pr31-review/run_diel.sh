#!/bin/bash
# Added after the plan: the 200 GHz dielectric was refused at entry on both trees, so one smaller size. Waits for run_repeat.sh.
S=${S:?}; M=$S/main5d; P=$S/prod
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_pent500_525_prod_r3.json ]; do sleep 20; done
run diel100_6_stock $M results/diel_auto.geo 100 --budget 6 --trace
run diel100_6_prod  $P results/diel_auto.geo 100 --budget 6 --trace
echo finished
