#!/bin/bash
S=${S:?}; M=$S/main0d; P=$S/p32
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run strip495_base   $M results/strip_p30.geo 382 --budget 4.95 --trace
run strip495_p32    $P results/strip_p30.geo 382 --budget 4.95 --trace
run strip495_p32_r2 $P results/strip_p30.geo 382 --budget 4.95 --trace
run pent525_p32     $P results/pentagon.geo 500 --budget 5.25 --trace
run pent525_p32_r2  $P results/pentagon.geo 500 --budget 5.25 --trace
echo finished
