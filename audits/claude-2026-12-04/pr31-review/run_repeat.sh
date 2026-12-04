#!/bin/bash
# Repeats of the 5.25 GiB pentagon with a failure-path recorder. Waits for run_all.sh.
S=${S:?}; M=$S/main5d; P=$S/prod
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_pent500_13_prod.json ]; do sleep 20; done
run pent500_525_prod_r2  $P results/pentagon.geo 500 --budget 5.25 --trace
run pent500_525_stock_r2 $M results/pentagon.geo 500 --budget 5.25 --trace
run pent500_525_prod_r3  $P results/pentagon.geo 500 --budget 5.25 --trace
echo finished
