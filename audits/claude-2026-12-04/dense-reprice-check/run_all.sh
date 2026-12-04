#!/bin/bash
# Cross-check runs, one at a time. S = scratch dir holding main5d, ov_inner, ov_dense.
S=${S:?}; M=$S/main5d; I=$S/ov_inner; D=$S/ov_dense
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run pent500_6_dense    $D results/pentagon.geo 500 --budget 6
run strip382_6_dense   $D results/strip_p30.geo 382 --budget 6
run strip0_382_6_dense $D results/strip_0.geo 382 --budget 6
run strip0_382_13      $M results/strip_0.geo 382 --budget 13
run chev410_6_dense    $D results/chevron.geo 410 --budget 6
run nested18_13_dense  $D results/nested_auto.geo 18 --budget 13
run coated120_4_dense  $D results/coated_auto.geo 120 --budget 4
run pent500_6_inner_repeat $I results/pentagon.geo 500 --budget 6 --recovery
run pent500_13_dense   $D results/pentagon.geo 500 --budget 13
echo finished
