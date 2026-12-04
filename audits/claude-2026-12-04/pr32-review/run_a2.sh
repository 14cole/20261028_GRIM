#!/bin/bash
S=${S:?}; M=$S/main0d; P=$S/p32
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_pent525_p32_r2.json ]; do sleep 20; done
run pent525_p32_r3  $P results/pentagon.geo 500 --budget 5.25 --trace
run pent525_base    $M results/pentagon.geo 500 --budget 5.25 --trace
run pent55_p32      $P results/pentagon.geo 500 --budget 5.5 --trace
run pent55_base     $M results/pentagon.geo 500 --budget 5.5 --trace
echo finished
