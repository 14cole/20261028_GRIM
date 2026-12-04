#!/bin/bash
S=${S:?}; M=$S/main0d; P=$S/p32
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_pent55_base.json ]; do sleep 20; done
run pent13_p32      $P results/pentagon.geo 500 --budget 13 --trace
run pent13_base     $M results/pentagon.geo 500 --budget 13 --trace
run chev6_p32       $P results/chevron.geo 410 --budget 6 --trace
run chev6_base      $M results/chevron.geo 410 --budget 6 --trace
run strip400_p32    $P results/strip_p30.geo 382 --budget 4.00 --trace
echo finished
