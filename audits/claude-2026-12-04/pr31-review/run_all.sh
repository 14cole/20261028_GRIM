#!/bin/bash
# PR 31 review runs, one at a time. S = scratch dir holding main5d (5d39208) and prod (1f64447) exports.
S=${S:?}; M=$S/main5d; P=$S/prod
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run pent500_525_prod   $P results/pentagon.geo 500 --budget 5.25
run pent500_525_stock  $M results/pentagon.geo 500 --budget 5.25
run diel200_6_stock    $M results/diel_auto.geo 200 --budget 6
run diel200_6_prod     $P results/diel_auto.geo 200 --budget 6
run strip2f_6_prod     $P results/strip_p30.geo 382 --budget 6 --extra-freq 383
run chev410_6_prod     $P results/chevron.geo 410 --budget 6
run nested18_13_prod   $P results/nested_auto.geo 18 --budget 13
run pent500_13_prod    $P results/pentagon.geo 500 --budget 13
echo finished
